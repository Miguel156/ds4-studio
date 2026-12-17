"""Camada HID do DualShock 4 (hidapi, driver HID padrao do Windows, sem Zadig)."""
from __future__ import annotations

import time
from typing import Any, Callable, Iterable

try:
    import hid
except Exception:  # pragma: no cover
    hid = None  # type: ignore[assignment]

SONY_VID = 0x054C
DS4_MODELS = {0x05C4: "DualShock 4 v1", 0x09CC: "DualShock 4 v2"}


class DS4Error(RuntimeError):
    pass


class DS4NotFound(DS4Error):
    pass


def find_ds4_interfaces() -> list[dict[str, Any]]:
    if hid is None:
        raise DS4NotFound("O pacote hidapi nao esta instalado.")
    found: list[dict[str, Any]] = []
    for pid, model in DS4_MODELS.items():
        try:
            rows = hid.enumerate(SONY_VID, pid)
        except Exception:
            continue
        for row in rows:
            if row.get("interface_number") == 3 or (
                row.get("interface_number", 0) < 0
                and row.get("usage_page") == 1
                and row.get("usage") == 5
            ):
                item = dict(row)
                item["model"] = model
                found.append(item)
    unique: dict[bytes, dict[str, Any]] = {}
    for item in found:
        unique[bytes(item.get("path", b""))] = item
    return list(unique.values())


def parse_input_report(data: bytes | Iterable[int]) -> dict[str, Any] | None:
    """Relatorio USB de entrada do DS4: 64 bytes com report id 0x01."""
    raw = bytes(data)
    if len(raw) < 10 or raw[0] != 0x01:
        return None
    b1, b2, b3 = raw[5], raw[6], raw[7]
    dpad_nibble = b1 & 0x0F
    dpad_table = {
        0: "up", 1: "upright", 2: "right", 3: "downright",
        4: "down", 5: "downleft", 6: "left", 7: "upleft",
    }
    buttons = {
        "square": bool(b1 & 0x10), "cross": bool(b1 & 0x20),
        "circle": bool(b1 & 0x40), "triangle": bool(b1 & 0x80),
        "l1": bool(b2 & 0x01), "r1": bool(b2 & 0x02),
        "l2": bool(b2 & 0x04), "r2": bool(b2 & 0x08),
        "share": bool(b2 & 0x10), "options": bool(b2 & 0x20),
        "l3": bool(b2 & 0x40), "r3": bool(b2 & 0x80),
        "ps": bool(b3 & 0x01), "touchpad": bool(b3 & 0x02),
    }
    return {
        "raw": {
            "left": {"x": raw[1], "y": raw[2]},
            "right": {"x": raw[3], "y": raw[4]},
        },
        "triggers": {"l2": raw[8], "r2": raw[9]},
        "buttons": buttons,
        "dpad": dpad_table.get(dpad_nibble),
        "sequence": (b3 >> 4) & 0x0F,
    }


def _ascii_field(raw: bytes) -> str:
    return raw.split(b"\x00", 1)[0].decode("ascii", errors="replace").strip()


def board_model_from_hw_minor(hw_minor: int) -> str:
    family = (hw_minor >> 8) & 0xFF
    if family == 0x31:
        return "JDM-001"
    if family == 0x43:
        return "JDM-011"
    if family == 0x54:
        return "JDM-030"
    if 0x64 <= family <= 0x74:
        return "JDM-040"
    if family in (0xA4, 0x90, 0xA0):
        return "JDM-050"
    if family == 0xB0:
        return "JDM-055 (Scuf?)"
    if family == 0xB4:
        return "JDM-055"
    return "Desconhecida"


class DS4Device:
    def __init__(self, interface: dict[str, Any]):
        if hid is None:
            raise DS4NotFound("O pacote hidapi nao esta instalado.")
        self.model_name: str = interface.get("model") or "DualShock 4"
        self.product_id: int = int(interface.get("product_id", 0x09CC))
        self.vendor_id: int = SONY_VID
        self._interface = interface
        self._dev = None
        try:
            self._dev = hid.device()
            self._dev.open_path(interface["path"])
        except Exception as exc:
            self._dev = None
            raise DS4Error(f"Nao foi possivel abrir o DualShock 4: {exc}") from exc

    def close(self) -> None:
        if self._dev is not None:
            try:
                self._dev.close()
            except Exception:
                pass
            self._dev = None

    def _require(self):
        if self._dev is None:
            raise DS4Error("Controle fechado.")
        return self._dev

    def read_input(self, timeout_ms: int = 25) -> bytes | None:
        dev = self._require()
        try:
            data = dev.read(64, int(timeout_ms))
        except Exception as exc:
            raise DS4Error(f"Falha na leitura do controle: {exc}") from exc
        return bytes(data) if data else None

    def get_feature(self, report_id: int, length: int = 64) -> bytes:
        dev = self._require()
        try:
            data = dev.get_feature_report(int(report_id), int(length))
        except Exception as exc:
            raise DS4Error(f"Falha ao ler relatorio 0x{report_id:02x}: {exc}") from exc
        if not data:
            raise DS4Error(f"Relatorio vazio 0x{report_id:02x}.")
        return bytes(data)

    def set_feature(self, report_id: int, payload: bytes = b"", total_length: int = 64) -> None:
        dev = self._require()
        data = bytes([report_id]) + bytes(payload)
        if len(data) > total_length:
            raise DS4Error("Relatorio maior que o esperado.")
        data = data + bytes(total_length - len(data))
        try:
            dev.send_feature_report(data)
        except Exception as exc:
            raise DS4Error(f"Falha ao enviar relatorio 0x{report_id:02x}: {exc}") from exc

    @staticmethod
    def _body(report_id: int, raw: bytes) -> bytes:
        return raw[1:] if raw and raw[0] == report_id else raw

    def identify(self) -> dict[str, Any]:
        raw = self.get_feature(0xA3, 64)
        data = self._body(0xA3, raw)
        if len(data) < 48:
            raise DS4Error("Resposta de identificacao invalida.")
        build_date = _ascii_field(data[0:16])
        build_time = _ascii_field(data[16:32])
        hw_major = int.from_bytes(data[32:34], "little")
        hw_minor = int.from_bytes(data[34:36], "little")
        sw_major = int.from_bytes(data[36:40], "little")
        sw_minor = int.from_bytes(data[40:42], "little")
        device_type = "unknown"
        try:
            mac = self.get_feature(0x81, 64)
            if len(mac) >= 2:
                device_type = "original"
        except DS4Error:
            device_type = "clone"
        return {
            "build_date": build_date,
            "build_time": build_time,
            "hw_version": f"{hw_major:04x}:{hw_minor:04x}",
            "sw_version": f"{sw_major:08x}.{sw_minor:04x}",
            "board_model": board_model_from_hw_minor(hw_minor),
            "device_type": device_type,
            "model": self.model_name,
            "vendor_id": f"{SONY_VID:04x}",
            "product_id": f"{self.product_id:04x}",
        }

    # --- Memoria / NVS (comandos de fabrica do ds4-tools) -----------------
    def query_nvs_status(self) -> dict[str, Any]:
        self.set_feature(0x08, bytes([0xFF, 0x00, 0x0C]))
        raw = self.get_feature(0x11, 64)
        if len(raw) < 2:
            raise DS4Error("Resposta invalida ao consultar a memoria.")
        code = raw[1]
        return {"mode": {1: "temporary", 0: "permanent"}.get(code, "unknown"), "code": code}

    def dump_flash_mirror(self, progress: Callable[[int], None] | None = None) -> bytes:
        """Le os 0x800 bytes do flash mirror; somente leitura."""
        out = bytearray()
        for index, offset in enumerate(range(0, 0x800, 2)):
            self.set_feature(0x08, bytes([0xFF, (offset >> 8) & 0xFF, offset & 0xFF]))
            raw = self.get_feature(0x11, 64)
            if len(raw) < 3:
                raise DS4Error(f"Resposta curta ao ler a memoria no offset 0x{offset:03x}.")
            out.extend(raw[1:3])
            if progress is not None and index % 64 == 0:
                progress(index)
        return bytes(out)

    def nvs_unlock(self) -> None:
        self.set_feature(0xA0, bytes([10, 2, 0x3E, 0x71, 0x7F, 0x89]))
        time.sleep(0.2)

    def nvs_lock(self) -> None:
        self.set_feature(0xA0, bytes([10, 1, 0]))
        time.sleep(0.2)

    def commit_permanent(self) -> None:
        self.nvs_unlock()
        self.nvs_lock()

    def reset(self) -> None:
        try:
            self.set_feature(0xA0, bytes([4, 1, 0]))
        except DS4Error:
            pass
        time.sleep(0.2)

    # --- Calibracao de fabrica por amostragem (0x90/0x91/0x92) ------------
    def _expect_calibration(self, expected_91: int, expected_92: int) -> tuple[int, int]:
        r91 = self.get_feature(0x91, 64)
        r92 = self.get_feature(0x92, 64)
        if len(r91) < 4 or len(r92) < 4:
            raise DS4Error("Resposta curta da calibracao.")
        v91 = int.from_bytes(r91[:4], "big")
        v92 = int.from_bytes(r92[:4], "big")
        if v91 != expected_91 or v92 != expected_92:
            raise DS4Error(
                f"O controle recusou o comando de calibracao (0x{v91:08x}, 0x{v92:08x}; "
                f"esperado 0x{expected_91:08x}, 0x{expected_92:08x})."
            )
        return v91, v92

    def _send_calibration(self, payload: bytes, expected_91: int, expected_92: int) -> None:
        self.set_feature(0x90, payload)
        time.sleep(0.2)
        self._expect_calibration(expected_91, expected_92)

    def center_begin(self) -> None:
        self._send_calibration(bytes([1, 1, 1]), 0x91010101, 0x920101FF)

    def center_sample(self) -> None:
        self._send_calibration(bytes([3, 1, 1]), 0x91010101, 0x920101FF)

    def center_store(self) -> None:
        self._send_calibration(bytes([2, 1, 1]), 0x91010102, 0x92010101)

    def range_begin(self) -> None:
        self._send_calibration(bytes([1, 1, 2]), 0x91010201, 0x920102FF)

    def range_store(self) -> None:
        self._send_calibration(bytes([2, 1, 2]), 0x91010202, 0x92010201)


def open_first_device() -> DS4Device:
    interfaces = find_ds4_interfaces()
    if not interfaces:
        raise DS4NotFound("DualShock 4 nao encontrado por USB. Conecte-o com um cabo de dados.")
    last_error: Exception | None = None
    for interface in interfaces:
        try:
            return DS4Device(interface)
        except Exception as exc:
            last_error = exc
    raise DS4Error(f"Nao foi possivel abrir o DualShock 4: {last_error}")
