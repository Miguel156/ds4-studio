"""Dispositivos falsos para testar o servico e o protocolo sem hardware real."""
from __future__ import annotations

import time
from collections import deque
from typing import Any

from app.dependencies import DependencyManager


def dependency_manager(raw=None, launcher=None, installer_path=None):
    """Gerenciador deterministico para testes (sem tocar no driver real)."""
    state = raw if raw is not None else {
        "hidapi": True, "vgamepad": True, "vigem": {"installed": True, "running": True},
    }
    return DependencyManager(
        probe=lambda: state,
        launcher=launcher or (lambda path: True),
        installer_path=installer_path,
        frozen=False,
        cache_seconds=0.0,
    )


def ready_dependencies():
    return dependency_manager()


def make_report(*, lx: int = 128, ly: int = 128, rx: int = 128, ry: int = 128,
                l2: int = 0, r2: int = 0, b1: int = 0x08, b2: int = 0, b3: int = 0,
                report_id: int = 0x01) -> bytes:
    data = bytearray(64)
    data[0] = report_id
    data[1], data[2], data[3], data[4] = lx & 0xFF, ly & 0xFF, rx & 0xFF, ry & 0xFF
    data[5], data[6], data[7] = b1 & 0xFF, b2 & 0xFF, b3 & 0xFF
    data[8], data[9] = l2 & 0xFF, r2 & 0xFF
    return bytes(data)


class FakeDS4Device:
    def __init__(self, device_type: str = "original", model_name: str = "DualShock 4 v2",
                 product_id: int = 0x09CC):
        self.model_name = model_name
        self.product_id = product_id
        self.device_type = device_type
        self.reports: deque[bytes] = deque()
        self.repeat_last = True
        self._last_report: bytes | None = None
        self.actions: list[str] = []
        self.nvs_mode = "temporary"
        self.closed = False
        self.read_error: Exception | None = None

    def identify(self) -> dict[str, Any]:
        return {
            "build_date": "Sep 21 2018", "build_time": "04:50:51",
            "hw_version": "0100:b408", "sw_version": "00000001.a00a",
            "board_model": "JDM-055", "device_type": self.device_type,
            "model": self.model_name, "vendor_id": "054c", "product_id": f"{self.product_id:04x}",
        }

    def query_nvs_status(self) -> dict[str, Any]:
        code = 1 if self.nvs_mode == "temporary" else 0
        return {"mode": self.nvs_mode, "code": code}

    def read_input(self, timeout_ms: int = 25) -> bytes | None:
        if self.read_error is not None:
            raise self.read_error
        if self.reports:
            self._last_report = self.reports.popleft()
            time.sleep(0.001)
            return self._last_report
        if self.repeat_last and self._last_report is not None:
            time.sleep(0.003)
            return self._last_report
        time.sleep(min(timeout_ms, 10) / 1000.0)
        return None

    def close(self) -> None:
        self.closed = True

    # Protocolo de calibracao/NVS (registra chamadas para os testes)
    def center_begin(self) -> None:
        self.actions.append("center_begin")

    def center_sample(self) -> None:
        self.actions.append("center_sample")

    def center_store(self) -> None:
        self.actions.append("center_store")
        self.nvs_mode = "temporary"

    def range_begin(self) -> None:
        self.actions.append("range_begin")

    def range_store(self) -> None:
        self.actions.append("range_store")
        self.nvs_mode = "temporary"

    def dump_flash_mirror(self, progress=None) -> bytes:
        self.actions.append("dump_flash")
        return bytes(range(256)) * 8

    def commit_permanent(self) -> None:
        self.actions.append("commit_permanent")
        self.nvs_mode = "permanent"

    def reset(self) -> None:
        self.actions.append("reset")


class FakeVirtualPad:
    def __init__(self, fail: bool = False):
        self.fail = fail
        self.updates: list[dict[str, Any]] = []
        self.closed = False

    def update(self, left, right, triggers, buttons, dpad=None) -> None:
        if self.fail:
            raise RuntimeError("falha simulada no pad")
        self.updates.append({
            "left": dict(left), "right": dict(right),
            "triggers": dict(triggers), "buttons": dict(buttons), "dpad": dpad,
        })

    def close(self) -> None:
        self.closed = True
