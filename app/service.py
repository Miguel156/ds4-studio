"""Servico de dispositivo: leitura HID em tempo real, comandos e controle virtual."""
from __future__ import annotations

import concurrent.futures
import copy
import logging
import queue
import threading
import time
from collections import deque
from typing import Any, Callable

from . import ds4
from .dependencies import DependencyManager
from .processing import STICKS, process_stick
from .virtual_pad import VirtualXboxPad

log = logging.getLogger(__name__)

OBSERVED_SPAN_FOR_RANGE = 60
MIN_RANGE_SECONDS = 3.0


def _empty_observed() -> dict[str, dict[str, dict[str, int]]]:
    return {s: {"min": {"x": 255, "y": 255}, "max": {"x": 0, "y": 0}} for s in STICKS}


def _normalize_nvs(status: dict[str, Any] | None) -> dict[str, Any]:
    status = status or {}
    mode = status.get("mode", "unknown")
    labels = {
        "temporary": "Temporário",
        "permanent": "Permanente",
        "unknown": "Desconhecido",
    }
    return {"mode": mode, "code": status.get("code"), "label": labels.get(mode, labels["unknown"])}


class DeviceService:
    def __init__(self, config_store, backup_store,
                 device_factory: Callable[[], Any] | None = None,
                 virtual_factory: Callable[[], Any] | None = None,
                 reconnect_delay: float = 0.8,
                 dependencies: DependencyManager | None = None):
        self.config_store = config_store
        self.backup_store = backup_store
        self._device_factory = device_factory or ds4.open_first_device
        self._virtual_factory = virtual_factory or VirtualXboxPad
        self._reconnect_delay = reconnect_delay
        self._deps = dependencies or DependencyManager()
        self._lock = threading.RLock()
        self._commands: queue.Queue = queue.Queue()
        self._stop_event = threading.Event()
        self._thread = threading.Thread(target=self._run, name="ds4-device-service", daemon=True)
        self._started = False

        self._dev = None
        self._connected = False
        self._status = "starting"
        self._error: str | None = None
        self._model: str | None = None
        self._vendor_id: str | None = None
        self._product_id: str | None = None
        self._info: dict[str, Any] | None = None
        self._nvs = _normalize_nvs(None)
        self._input: dict[str, Any] | None = None
        self._sticks: dict[str, Any] | None = None
        self._raw_windows = {s: {"x": deque(maxlen=32), "y": deque(maxlen=32)} for s in STICKS}
        self._observed = _empty_observed()
        self._latest_raw: dict[str, dict[str, int]] | None = None
        self._last_report_at = 0.0
        self._center_active = False
        self._center_samples = 0
        self._range_active = False
        self._range_started_at = 0.0
        self._hw_modified = False

        self._virtual = None
        self._virtual_enabled = False
        self._virtual_error: str | None = None

    # ------------------------------------------------------------------ ciclo de vida
    def start(self) -> None:
        if not self._started:
            self._started = True
            self._thread.start()

    def stop(self) -> None:
        self._stop_event.set()
        if self._started:
            self._thread.join(timeout=2.0)
        with self._lock:
            dev, self._dev = self._dev, None
        if dev is not None:
            try:
                dev.close()
            except Exception:
                pass
        self._disable_virtual_internal()

    def request_command(self, name: str, payload: dict[str, Any] | None = None) -> concurrent.futures.Future:
        future: concurrent.futures.Future = concurrent.futures.Future()
        if not self._started:
            raise RuntimeError("Servico de dispositivo nao iniciado.")
        self._commands.put((name, payload or {}, future))
        return future

    # ------------------------------------------------------------------ thread do dispositivo
    def _run(self) -> None:
        while not self._stop_event.is_set():
            if self._dev is None:
                self._try_connect()
                self._drain_commands()
                if self._dev is None:
                    self._stop_event.wait(self._reconnect_delay)
                    continue
            self._drain_commands()
            if self._dev is None:
                continue
            dev = self._dev
            try:
                data = dev.read_input(timeout_ms=25)
                if data:
                    self._last_report_at = time.monotonic()
                    self._handle_input(data)
                elif self._last_report_at and time.monotonic() - self._last_report_at > 3.0:
                    raise ds4.DS4Error("O controle parou de enviar dados.")
            except Exception as exc:
                log.warning("Falha no controle: %s", exc)
                self._drop_device(error=str(exc))
                continue
            self._drain_commands()

    def _try_connect(self) -> None:
        capability = self._deps.snapshot()["capabilities"]
        if not capability.get("live_feedback"):
            self._set_offline(
                "disconnected",
                "HIDAPI ausente: a leitura do controle e a calibração estão bloqueadas. "
                "Use o painel Dependências para ver como resolver.",
            )
            return
        try:
            dev = self._device_factory()
            info = dev.identify()
            nvs_raw = None
            try:
                nvs_raw = dev.query_nvs_status()
            except Exception as exc:
                log.warning("Nao foi possivel consultar o status NVS: %s", exc)
        except ds4.DS4NotFound:
            self._set_offline("disconnected", None)
            return
        except Exception as exc:
            self._set_offline("disconnected", str(exc))
            return
        with self._lock:
            self._dev = dev
            self._connected = True
            self._status = "connected"
            self._error = None
            self._model = getattr(dev, "model_name", None) or info.get("model") or "DualShock 4"
            self._vendor_id = info.get("vendor_id", "054c")
            self._product_id = info.get("product_id", f"{getattr(dev, 'product_id', 0x09cc):04x}")
            self._info = info
            self._nvs = _normalize_nvs(nvs_raw)
            self._last_report_at = time.monotonic()
            self._input = None
            self._sticks = None
            self._center_active = False
            self._center_samples = 0
            self._range_active = False
            self._range_started_at = 0.0
            self._hw_modified = False
            self._latest_raw = None
            self._observed = _empty_observed()
            for s in STICKS:
                self._raw_windows[s]["x"].clear()
                self._raw_windows[s]["y"].clear()
        log.info("Controle conectado: %s (%s:%s)", self._model, self._vendor_id, self._product_id)

    def _set_offline(self, status: str, error: str | None) -> None:
        with self._lock:
            self._connected = False
            self._status = status
            self._error = error
            self._info = None
            self._model = None
            self._vendor_id = None
            self._product_id = None
            self._nvs = _normalize_nvs(None)
            self._input = None
            self._sticks = None
            self._latest_raw = None
            self._observed = _empty_observed()
            self._center_active = False
            self._range_active = False
            self._hw_modified = False
            for s in STICKS:
                self._raw_windows[s]["x"].clear()
                self._raw_windows[s]["y"].clear()

    def _drop_device(self, error: str | None = None) -> None:
        with self._lock:
            dev, self._dev = self._dev, None
        if dev is not None:
            try:
                dev.close()
            except Exception:
                pass
        self._disable_virtual_internal()
        self._set_offline("disconnected", error)

    # ------------------------------------------------------------------ entrada em tempo real
    def _handle_input(self, data: bytes) -> None:
        parsed = ds4.parse_input_report(data)
        if parsed is None:
            return
        cfg = self.config_store.config
        with self._lock:
            raw = parsed["raw"]
            self._latest_raw = copy.deepcopy(raw)
            self._input = {
                "raw": raw,
                "triggers": parsed["triggers"],
                "buttons": parsed["buttons"],
                "dpad": parsed["dpad"],
            }
            sticks: dict[str, Any] = {}
            for stick in STICKS:
                rx, ry = raw[stick]["x"], raw[stick]["y"]
                self._raw_windows[stick]["x"].append(rx)
                self._raw_windows[stick]["y"].append(ry)
                obs = self._observed[stick]
                obs["min"]["x"] = min(obs["min"]["x"], rx)
                obs["min"]["y"] = min(obs["min"]["y"], ry)
                obs["max"]["x"] = max(obs["max"]["x"], rx)
                obs["max"]["y"] = max(obs["max"]["y"], ry)
                result = process_stick(rx, ry, cfg[stick])
                win_x, win_y = self._raw_windows[stick]["x"], self._raw_windows[stick]["y"]
                sticks[stick] = {
                    "raw": {"x": rx, "y": ry},
                    "raw_avg": {
                        "x": round(sum(win_x) / len(win_x), 2),
                        "y": round(sum(win_y) / len(win_y), 2),
                    },
                    "calibrated": result["calibrated"],
                    "processed": result["processed"],
                    "inside_deadzone": result["inside_deadzone"],
                    "observed": {
                        "min": dict(obs["min"]),
                        "max": dict(obs["max"]),
                        "span": {"x": obs["max"]["x"] - obs["min"]["x"], "y": obs["max"]["y"] - obs["min"]["y"]},
                    },
                }
            self._sticks = sticks
        if self._virtual_enabled and self._virtual is not None and self._connected:
            try:
                self._virtual.update(
                    left=sticks["left"]["processed"],
                    right=sticks["right"]["processed"],
                    triggers=parsed["triggers"],
                    buttons=parsed["buttons"],
                    dpad=parsed["dpad"],
                )
            except Exception as exc:
                log.warning("Falha ao atualizar controle virtual: %s", exc)
                with self._lock:
                    self._virtual_error = f"Falha no controle virtual: {exc}"
                    self._virtual_enabled = False
                    pad, self._virtual = self._virtual, None
                if pad is not None:
                    try:
                        pad.close()
                    except Exception:
                        pass

    # ------------------------------------------------------------------ comandos
    def _drain_commands(self) -> None:
        while True:
            try:
                name, payload, future = self._commands.get_nowait()
            except queue.Empty:
                return
            try:
                result = self._execute(name, payload)
            except Exception as exc:
                log.exception("Erro no comando %s", name)
                result = {"ok": False, "error": str(exc)}
            if not future.cancelled():
                future.set_result(result)

    def _execute(self, name: str, payload: dict[str, Any]) -> dict[str, Any]:
        if name == "capture_center":
            return self._cmd_capture_center(payload)
        if name == "reset_stats":
            with self._lock:
                self._observed = _empty_observed()
            return {"ok": True, "message": "Estatisticas de movimento reiniciadas."}
        if name == "enable_virtual":
            return self._cmd_enable_virtual()
        if name == "disable_virtual":
            self._disable_virtual_internal()
            return {"ok": True, "message": "Controle virtual desativado."}
        if name == "query_nvs":
            try:
                dev = self._require_device()
                nvs = _normalize_nvs(dev.query_nvs_status())
            except Exception as exc:
                return {"ok": False, "error": str(exc)}
            with self._lock:
                self._nvs = nvs
            return {"ok": True, "nvs": nvs, "message": "Status da memoria atualizado."}
        if name == "backup_flash":
            return self._cmd_backup_flash(note=payload.get("note", "backup manual"))
        if name == "save_permanent":
            return self._cmd_save_permanent()
        if name == "reset_device":
            return self._cmd_reset_device()
        if name == "calibration":
            return self._cmd_calibration(payload)
        if name == "install_dependency":
            return self._deps.install(str(payload.get("dependency", "vigem")))
        if name == "recheck_dependencies":
            self._deps.invalidate()
            snap = self._deps.snapshot(force=True)
            return {
                "ok": True,
                "message": "Dependências verificadas." if not snap["alert"] else snap["alert"],
            }
        return {"ok": False, "error": f"Comando desconhecido: {name}"}

    def _require_device(self):
        if not self._deps.snapshot()["capabilities"].get("live_feedback"):
            raise ds4.DS4Error(
                "HIDAPI ausente: leitura, ajustes e calibração no controle estão bloqueados. "
                "Veja o painel Dependências."
            )
        with self._lock:
            if not self._connected or self._dev is None:
                raise ds4.DS4Error("Controle desconectado. Conecte o DualShock 4 por USB.")
            return self._dev

    def _require_original(self):
        dev = self._require_device()
        info = self._info or {}
        if info.get("device_type") == "clone":
            raise ds4.DS4Error(
                "O controle foi identificado como clone; a calibracao de firmware fica desabilitada, "
                "como no site oficial. Os ajustes de zona morta em software continuam funcionando."
            )
        return dev

    def _cmd_capture_center(self, payload: dict[str, Any]) -> dict[str, Any]:
        target = payload.get("stick", "left")
        if target not in ("left", "right", "both"):
            return {"ok": False, "error": "Analogico invalido. Use left, right ou both."}
        targets = STICKS if target == "both" else (target,)
        with self._lock:
            if self._latest_raw is None:
                return {"ok": False, "error": "Sem leitura do controle. Verifique a conexao USB."}
            cfg = self.config_store.config
            captured: dict[str, dict[str, float]] = {}
            for stick in targets:
                win_x, win_y = self._raw_windows[stick]["x"], self._raw_windows[stick]["y"]
                if not win_x or not win_y:
                    return {"ok": False, "error": "Ainda nao ha amostras do controle."}
                ax = sum(win_x) / len(win_x)
                ay = sum(win_y) / len(win_y)
                cfg[stick]["center_x"] = round(ax, 2)
                cfg[stick]["center_y"] = round(ay, 2)
                captured[stick] = {"x": round(ax, 2), "y": round(ay, 2)}
        try:
            new_cfg = self.config_store.update(cfg)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "config": new_cfg, "captured": captured,
                "message": "Centro em software atualizado com a media recente."}

    def _cmd_enable_virtual(self) -> dict[str, Any]:
        deps = self._deps.snapshot(force=True)["dependencies"]
        blocked = self._virtual_dependency_error(deps)
        if blocked:
            return {"ok": False, "error": blocked}
        with self._lock:
            if not self._connected:
                return {"ok": False, "error": "Conecte o controle por USB antes de ativar o controle virtual."}
            if self._virtual is not None:
                self._virtual_enabled = True
                return {"ok": True, "message": "Controle virtual ja esta ativo."}
        try:
            pad = self._virtual_factory()
        except Exception as exc:
            with self._lock:
                self._virtual_error = str(exc)
                self._virtual_enabled = False
            return {"ok": False, "error": str(exc)}
        with self._lock:
            self._virtual = pad
            self._virtual_enabled = True
            self._virtual_error = None
        return {"ok": True, "message": "Controle virtual Xbox 360 ativado. Zona morta e curva ja valem nos jogos."}

    def _disable_virtual_internal(self) -> None:
        with self._lock:
            pad, self._virtual = self._virtual, None
            self._virtual_enabled = False
            self._virtual_error = None
        if pad is not None:
            try:
                pad.close()
            except Exception:
                pass

    def _virtual_dependency_error(self, deps: dict[str, Any]) -> str | None:
        if not deps.get("hidapi", {}).get("ok"):
            return (
                "Controle virtual indisponível: a dependência HIDAPI está ausente. "
                + (deps.get("hidapi", {}).get("hint") or "")
            ).strip()
        if not deps.get("vgamepad", {}).get("ok"):
            return (
                "Controle virtual indisponível: a biblioteca vgamepad não está instalada. "
                + (deps.get("vgamepad", {}).get("hint") or "")
            ).strip()
        vigem = deps.get("vigem", {})
        if not vigem.get("running"):
            if vigem.get("installed"):
                return (
                    "Controle virtual indisponível: o driver ViGEmBus está instalado, mas o serviço "
                    "não está em execução. Use Instalar/Reparar ViGEmBus em Dependências ou reinicie o PC."
                )
            return (
                "Controle virtual indisponível: o driver ViGEmBus não está instalado. "
                "Use o botão Instalar ViGEmBus no painel Dependências (o instalador oficial está incluído)."
            )
        return None

    def _backup_device_info(self) -> dict[str, Any]:
        info = self._info or {}
        return {
            "model": self._model, "vendor_id": self._vendor_id, "product_id": self._product_id,
            "hw_version": info.get("hw_version"), "sw_version": info.get("sw_version"),
            "board_model": info.get("board_model"), "device_type": info.get("device_type"),
            "build_date": info.get("build_date"), "build_time": info.get("build_time"),
        }

    def _cmd_backup_flash(self, note: str = "backup manual") -> dict[str, Any]:
        try:
            dev = self._require_original()
            data = dev.dump_flash_mirror()
            summary = self.backup_store.save_flash(data, self._backup_device_info(), note)
        except Exception as exc:
            return {"ok": False, "error": f"Falha no backup da memoria: {exc}"}
        return {"ok": True, "backup": summary, "bytes": len(data),
                "message": f"Backup de {len(data)} bytes salvo com sucesso."}

    def _cmd_save_permanent(self) -> dict[str, Any]:
        if not self._hw_modified:
            return {"ok": False, "error": "Nenhuma calibracao nova foi armazenada nesta sessao. Faca centro ou faixa primeiro."}
        try:
            dev = self._require_original()
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        log_lines: list[str] = []
        try:
            data = dev.dump_flash_mirror()
            summary = self.backup_store.save_flash(
                data, self._backup_device_info(), "automatico antes de salvar permanentemente")
            log_lines.append(
                f"Backup automatico salvo: {summary['file']} ({summary['size']} bytes, SHA-256 {summary['sha256'][:16]}...).")
            dev.commit_permanent()
            log_lines.append("Comandos de liberacao/permanencia enviados ao controle.")
            nvs = _normalize_nvs(dev.query_nvs_status())
            with self._lock:
                self._nvs = nvs
                self._hw_modified = False
                self._center_active = False
                self._range_active = False
            log_lines.append("Status da memoria consultado novamente apos a gravacao.")
            return {"ok": True, "backup": summary, "nvs": nvs, "log": log_lines,
                    "message": "Calibracao gravada permanentemente no controle. Teste os analogicos antes de desconectar."}
        except Exception as exc:
            log_lines.append(f"Falha: {exc}")
            return {"ok": False, "error": f"Falha ao salvar permanentemente: {exc}", "log": log_lines}

    def _cmd_reset_device(self) -> dict[str, Any]:
        try:
            dev = self._require_device()
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        try:
            dev.reset()
        except Exception:
            pass
        self._drop_device(error=None)
        return {"ok": True, "message": "Controle reiniciado. Alteracoes temporarias nao salvas foram descartadas; aguardando reconexao USB."}

    def _range_motion_ok_locked(self) -> bool:
        for stick in STICKS:
            for axis in ("x", "y"):
                if self._observed[stick]["max"][axis] - self._observed[stick]["min"][axis] < OBSERVED_SPAN_FOR_RANGE:
                    return False
        return True

    def _cmd_calibration(self, payload: dict[str, Any]) -> dict[str, Any]:
        action = payload.get("action")
        try:
            dev = self._require_original()
        except Exception as exc:
            return {"ok": False, "error": str(exc)}
        if action == "center_begin":
            try:
                dev.center_begin()
            except Exception as exc:
                return {"ok": False, "error": f"Falha ao iniciar a coleta de centro: {exc}"}
            with self._lock:
                self._center_active = True
                self._center_samples = 0
            return {"ok": True, "message": "Coleta de centro iniciada. Solte os dois analogicos e capture (S) quando estiverem no repouso desejado."}
        if action == "center_sample":
            if not self._center_active:
                return {"ok": False, "error": "Inicie a coleta de centro primeiro."}
            try:
                dev.center_sample()
            except Exception as exc:
                return {"ok": False, "error": f"Falha ao capturar amostra: {exc}"}
            with self._lock:
                self._center_samples += 1
                samples = self._center_samples
            return {"ok": True, "samples": samples, "message": f"Amostra {samples} capturada pelo controle."}
        if action == "center_store":
            if not self._center_active:
                return {"ok": False, "error": "Inicie a coleta de centro primeiro."}
            if self._center_samples < 1:
                return {"ok": False, "error": "Capture ao menos uma amostra (S) antes de gravar o centro (W)."}
            try:
                dev.center_store()
            except Exception as exc:
                return {"ok": False, "error": f"Falha ao armazenar o centro: {exc}"}
            with self._lock:
                self._center_active = False
                self._hw_modified = True
            return {"ok": True, "message": "Centro armazenado no controle (temporario). Teste os analogicos e depois salve permanentemente se estiver bom."}
        if action == "range_begin":
            try:
                dev.range_begin()
            except Exception as exc:
                return {"ok": False, "error": f"Falha ao iniciar a coleta de faixa: {exc}"}
            with self._lock:
                self._range_active = True
                self._range_started_at = time.monotonic()
                self._center_active = False
                self._observed = _empty_observed()
            return {"ok": True, "message": "Coleta de faixa iniciada. Gire os dois analogicos lentamente por todo o curso; aguarde o progresso antes de gravar."}
        if action == "range_store":
            with self._lock:
                active = self._range_active
                elapsed = time.monotonic() - self._range_started_at if active else 0.0
                motion_ok = self._range_motion_ok_locked()
            if not active:
                return {"ok": False, "error": "Inicie a coleta de faixa primeiro."}
            if elapsed < MIN_RANGE_SECONDS or not motion_ok:
                missing = "gire mais os dois analogicos" if not motion_ok else "aguarde alguns segundos"
                return {"ok": False, "error": f"Gravacao bloqueada por seguranca: {missing}. Movimento minimo ainda nao alcancado em todos os eixos.",
                        "elapsed": round(elapsed, 2), "motion_ok": motion_ok}
            try:
                dev.range_store()
            except Exception as exc:
                return {"ok": False, "error": f"Falha ao armazenar a faixa: {exc}"}
            with self._lock:
                self._range_active = False
                self._hw_modified = True
            return {"ok": True, "message": "Faixa armazenada no controle (temporario). Teste os analogicos e depois salve permanentemente se estiver bom."}
        return {"ok": False, "error": f"Acao de calibracao desconhecida: {action}"}

    # ------------------------------------------------------------------ snapshot
    def get_snapshot(self) -> dict[str, Any]:
        dep_snapshot = self._deps.snapshot()
        dependencies = copy.deepcopy(dep_snapshot["dependencies"])
        capabilities = dict(dep_snapshot["capabilities"])
        installer = copy.deepcopy(dep_snapshot["installer"])
        dependency_alert = dep_snapshot["alert"]
        with self._lock:
            center_samples = self._center_samples
            range_active = self._range_active
            elapsed = round(time.monotonic() - self._range_started_at, 2) if range_active else 0.0
            motion_ok = self._range_motion_ok_locked() if range_active else False
            virtual_error = self._virtual_error or self._virtual_dependency_error(dependencies)
            return {
                "ts": time.time(),
                "device": {
                    "connected": self._connected, "status": self._status, "error": self._error,
                    "model": self._model, "vendor_id": self._vendor_id, "product_id": self._product_id,
                    "info": copy.deepcopy(self._info), "nvs": copy.deepcopy(self._nvs),
                },
                "input": copy.deepcopy(self._input),
                "sticks": copy.deepcopy(self._sticks),
                "virtual": {
                    "enabled": self._virtual_enabled,
                    "available": bool(capabilities.get("virtual_pad")),
                    "error": virtual_error, "name": "Xbox 360 (ViGEmBus)",
                },
                "dependencies": dependencies,
                "capabilities": capabilities,
                "installer": installer,
                "dependencies_alert": dependency_alert,
                "calibration": {
                    "center_active": self._center_active, "center_samples": center_samples,
                    "range_active": range_active, "range_elapsed": elapsed,
                    "range_ready": bool(range_active and elapsed >= MIN_RANGE_SECONDS and motion_ok),
                    "range_motion_ok": motion_ok, "modified": self._hw_modified,
                },
            }
