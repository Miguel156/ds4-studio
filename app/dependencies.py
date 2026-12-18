"""Diagnostico das dependencias do DS4 Studio e instalador embutido do ViGEmBus."""
from __future__ import annotations

import ctypes
import importlib.util
import logging
import os
import shutil
import subprocess
import threading
import time
from pathlib import Path
from typing import Any, Callable

from . import paths

log = logging.getLogger(__name__)

VIGEM_SERVICE = "ViGEmBus"
INSTALLER_GLOB = "ViGEmBus_*.exe"


def _module_available(names: tuple[str, ...]) -> bool:
    for name in names:
        try:
            if importlib.util.find_spec(name) is not None:
                return True
        except Exception:
            continue
    return False


def _probe_vigem_ctypes() -> dict[str, bool]:
    if os.name != "nt":
        return {"installed": False, "running": False}
    try:
        from ctypes import wintypes

        advapi32 = ctypes.WinDLL("advapi32", use_last_error=True)
        SC_MANAGER_CONNECT = 0x0001
        SERVICE_QUERY_STATUS = 0x0004

        advapi32.OpenSCManagerW.argtypes = [wintypes.LPCWSTR, wintypes.LPCWSTR, wintypes.DWORD]
        advapi32.OpenSCManagerW.restype = wintypes.HANDLE
        advapi32.OpenServiceW.argtypes = [wintypes.HANDLE, wintypes.LPCWSTR, wintypes.DWORD]
        advapi32.OpenServiceW.restype = wintypes.HANDLE
        advapi32.CloseServiceHandle.argtypes = [wintypes.HANDLE]
        advapi32.CloseServiceHandle.restype = wintypes.BOOL
        advapi32.QueryServiceStatusEx.argtypes = [
            wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD)]
        advapi32.QueryServiceStatusEx.restype = wintypes.BOOL

        class SERVICE_STATUS_PROCESS(ctypes.Structure):
            _fields_ = [
                ("dwServiceType", wintypes.DWORD),
                ("dwCurrentState", wintypes.DWORD),
                ("dwControlsAccepted", wintypes.DWORD),
                ("dwWin32ExitCode", wintypes.DWORD),
                ("dwServiceSpecificExitCode", wintypes.DWORD),
                ("dwCheckPoint", wintypes.DWORD),
                ("dwWaitHint", wintypes.DWORD),
                ("dwProcessId", wintypes.DWORD),
                ("dwServiceFlags", wintypes.DWORD),
            ]

        scm = advapi32.OpenSCManagerW(None, None, SC_MANAGER_CONNECT)
        if not scm:
            raise OSError(ctypes.get_last_error())
        try:
            service = advapi32.OpenServiceW(scm, VIGEM_SERVICE, SERVICE_QUERY_STATUS)
            if not service:
                return {"installed": False, "running": False}
            try:
                status = SERVICE_STATUS_PROCESS()
                needed = wintypes.DWORD()
                if not advapi32.QueryServiceStatusEx(
                    service, 0, ctypes.byref(status), ctypes.sizeof(status), ctypes.byref(needed)
                ):
                    raise OSError(ctypes.get_last_error())
                return {"installed": True, "running": int(status.dwCurrentState) == 4}
            finally:
                advapi32.CloseServiceHandle(service)
        finally:
            advapi32.CloseServiceHandle(scm)
    except Exception as exc:
        log.debug("Sonda ctypes do ViGEmBus indisponivel: %s", exc)
        return _probe_vigem_sc()


def _probe_vigem_sc() -> dict[str, bool]:
    sc = shutil.which("sc.exe") or r"C:\Windows\System32\sc.exe"
    try:
        result = subprocess.run(
            [sc, "query", VIGEM_SERVICE], capture_output=True, timeout=4,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except Exception as exc:
        log.debug("sc.exe indisponivel: %s", exc)
        return {"installed": False, "running": False}
    text = (result.stdout or b"").decode(errors="replace").upper()
    if result.returncode != 0:
        return {"installed": False, "running": False}
    return {"installed": True, "running": "RUNNING" in text}


def probe_vigem_service() -> dict[str, bool]:
    return _probe_vigem_ctypes()


def default_probe() -> dict[str, Any]:
    return {
        "hidapi": _module_available(("hid",)),
        "vgamepad": _module_available(("vgamepad",)),
        "vigem": probe_vigem_service(),
    }


def launch_vigem_installer(installer: Path) -> bool:
    """Abre o instalador oficial com elevacao (UAC), de forma interativa."""
    if os.name != "nt":
        raise OSError("O instalador do ViGEmBus requer Windows.")
    from ctypes import wintypes

    shell32 = ctypes.WinDLL("shell32", use_last_error=True)
    shell32.ShellExecuteW.argtypes = [
        wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR,
        wintypes.LPCWSTR, wintypes.LPCWSTR, ctypes.c_int,
    ]
    shell32.ShellExecuteW.restype = ctypes.c_void_p
    result = shell32.ShellExecuteW(None, "runas", str(installer), None, str(installer.parent), 1)
    # ShellExecuteW retorna HINSTANCE; valores <= 32 sao codigos de erro.
    return result is not None and int(result) > 32


class DependencyManager:
    """Detecta HIDAPI, vgamepad e o driver ViGEmBus e gerencia o instalador embutido."""

    def __init__(self, probe: Callable[[], dict[str, Any]] | None = None,
                 launcher: Callable[[Path], bool] | None = None,
                 installer_path: str | os.PathLike[str] | None = None,
                 frozen: bool | None = None, cache_seconds: float = 1.5):
        self._probe = probe or default_probe
        self._launcher = launcher or launch_vigem_installer
        self._explicit_installer = Path(installer_path) if installer_path else None
        self._frozen_override = frozen
        self._cache_seconds = cache_seconds
        self._lock = threading.RLock()
        self._cache: dict[str, Any] | None = None
        self._cache_at = 0.0
        self._install_state: dict[str, Any] = {
            "busy": False, "message": None, "error": None, "launched_at": None,
        }

    def is_frozen(self) -> bool:
        return paths.is_frozen() if self._frozen_override is None else self._frozen_override

    def installer_path(self) -> Path | None:
        if self._explicit_installer is not None:
            return self._explicit_installer if self._explicit_installer.is_file() else None
        folder = paths.vendor_dir() / "vigembus"
        if folder.is_dir():
            for candidate in sorted(folder.glob(INSTALLER_GLOB)):
                if candidate.is_file():
                    return candidate
        return None

    def invalidate(self) -> None:
        with self._lock:
            self._cache_at = 0.0

    def _raw(self, force: bool = False) -> dict[str, Any]:
        with self._lock:
            now = time.monotonic()
            if not force and self._cache is not None and now - self._cache_at < self._cache_seconds:
                return self._cache
            try:
                raw = self._probe() or {}
            except Exception as exc:
                log.warning("Falha na sonda de dependencias: %s", exc)
                raw = {}
            self._cache = raw
            self._cache_at = now
            return raw

    def snapshot(self, force: bool = False) -> dict[str, Any]:
        raw = self._raw(force)
        hid_ok = bool(raw.get("hidapi"))
        vgp_ok = bool(raw.get("vgamepad"))
        vigem_raw = raw.get("vigem") or {}
        vigem_installed = bool(vigem_raw.get("installed"))
        vigem_running = bool(vigem_raw.get("running"))
        installer = self.installer_path()
        frozen = self.is_frozen()
        exe_hint = "Reinstale o DS4 Studio: o componente deveria estar incluído no executável."

        hid_detail = (
            "Incluída no executável. Lê o DS4 pelo driver HID padrão do Windows, sem trocar driver."
            if frozen and hid_ok else
            "Instalada no ambiente. Lê o DS4 pelo driver HID padrão do Windows, sem trocar driver."
            if hid_ok else
            "Ausente. Sem o HIDAPI o controle não é detectado, o feedback não funciona e a calibração fica bloqueada."
        )
        hid_hint = exe_hint if frozen else "No modo código-fonte, instale com: pip install hidapi"
        vgp_detail = (
            "Incluída no executável. Biblioteca que envia os eixos e botões ao controle virtual Xbox 360."
            if frozen and vgp_ok else
            "Instalada no ambiente. Biblioteca que envia os eixos e botões ao controle virtual Xbox 360."
            if vgp_ok else
            "Ausente. O controle virtual Xbox 360 fica bloqueado até instalar a biblioteca."
        )
        vgp_hint = exe_hint if frozen else "No modo código-fonte, instale com: pip install vgamepad"
        if vigem_running:
            vigem_status = "Em execução"
            vigem_detail = "Driver de kernel ativo. O controle virtual Xbox 360 pode ser usado via XInput."
            vigem_hint = None
        elif vigem_installed:
            vigem_status = "Instalado, parado"
            vigem_detail = "Driver instalado, mas o serviço ViGEmBus não está em execução; o controle virtual fica bloqueado."
            vigem_hint = "Reinicie o computador ou use Instalar/Reparar ViGEmBus. O instalador incluído requer permissão de administrador."
        else:
            vigem_status = "Ausente"
            vigem_detail = "Necessário para o controle virtual Xbox 360 (XInput). Não é necessário para ler ou calibrar o controle físico."
            vigem_hint = (
                "Use Instalar ViGEmBus para abrir o instalador oficial incluído neste executável. "
                "A instalação pede permissão de administrador (UAC) e pode exigir reiniciar o computador."
            )

        dependencies: dict[str, Any] = {
            "hidapi": {
                "ok": hid_ok, "required": True, "bundled": frozen, "name": "HIDAPI",
                "title": "Leitura e memória do controle (HIDAPI)",
                "status": "Incluída" if frozen and hid_ok else "Instalada" if hid_ok else "Ausente",
                "detail": hid_detail, "hint": None if hid_ok else hid_hint,
            },
            "vgamepad": {
                "ok": vgp_ok, "required": False, "bundled": frozen, "name": "vgamepad",
                "title": "Biblioteca do controle virtual (vgamepad)",
                "status": "Incluída" if frozen and vgp_ok else "Instalada" if vgp_ok else "Ausente",
                "detail": vgp_detail, "hint": None if vgp_ok else vgp_hint,
            },
            "vigem": {
                "ok": vigem_running, "installed": vigem_installed, "running": vigem_running,
                "required_for": "virtual_pad", "name": "ViGEmBus",
                "title": "Driver ViGEmBus",
                "status": vigem_status, "detail": vigem_detail, "hint": vigem_hint,
                "can_install": bool(installer is not None),
            },
        }
        capabilities = {
            "live_feedback": hid_ok,
            "firmware_calibration": hid_ok,
            "virtual_pad": bool(hid_ok and vgp_ok and vigem_running),
            "dependency_installer": bool(installer is not None),
        }

        alert_parts: list[str] = []
        if not hid_ok:
            alert_parts.append(
                "HIDAPI ausente: o feedback ao vivo, os ajustes e a calibração no controle estão bloqueados. "
                + hid_hint
            )
        if not vgp_ok or not vigem_running:
            reason = "a biblioteca vgamepad não está instalada" if not vgp_ok else "o driver ViGEmBus não está em execução"
            if installer is not None and not vigem_running:
                advice = "Use Instalar ViGEmBus nas Dependências."
            else:
                advice = vgp_hint if not vgp_ok else (vigem_hint or "")
            alert_parts.append(
                f"Controle virtual Xbox 360 bloqueado porque {reason}. {advice.strip()}".strip()
            )
        alert = " ".join(part.strip() for part in alert_parts) or None

        with self._lock:
            install = dict(self._install_state)
            install["available"] = bool(installer is not None)
            install["dependency"] = "vigem"

        return {
            "dependencies": dependencies,
            "capabilities": capabilities,
            "installer": install,
            "alert": alert,
            "missing": [
                key for key, ok in (
                    ("hidapi", hid_ok), ("vgamepad", vgp_ok), ("vigem", vigem_running),
                ) if not ok
            ],
        }

    def install(self, dependency: str = "vigem") -> dict[str, Any]:
        if dependency != "vigem":
            return {"ok": False, "error": f"Dependência sem instalador embutido: {dependency}."}
        snap = self.snapshot(force=True)
        if snap["dependencies"]["vigem"]["running"]:
            return {"ok": True, "message": "O driver ViGEmBus já está instalado e em execução."}
        installer = self.installer_path()
        if installer is None:
            return {
                "ok": False,
                "error": (
                    "O instalador do ViGEmBus não está disponível neste pacote. "
                    "Baixe o driver oficial em https://github.com/nefarius/ViGEmBus/releases."
                ),
            }
        with self._lock:
            self._install_state.update(busy=True, error=None)
        log.info("Abrindo instalador incluido do ViGEmBus: %s", installer)
        try:
            launched = bool(self._launcher(installer))
        except Exception as exc:
            launched = False
            error = str(exc)
        else:
            error = None if launched else "O Windows não iniciou o instalador (permissão negada ou cancelada)."
        message = (
            "Instalador oficial do ViGEmBus aberto. Conclua a instalação com permissão de administrador; "
            "o status será atualizado automaticamente. Se necessário, reinicie o DS4 Studio."
        ) if launched else None
        with self._lock:
            self._install_state.update(
                busy=False, error=error, message=message,
                launched_at=time.time() if launched else self._install_state.get("launched_at"),
            )
            install = dict(self._install_state)
            install["available"] = True
            install["dependency"] = "vigem"
        self.invalidate()
        if not launched:
            return {"ok": False, "error": f"Falha ao abrir o instalador do ViGEmBus: {error}", "installer": install}
        return {"ok": True, "message": message, "installer": install}
