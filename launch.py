"""Launcher do DS4 Studio: sobe o servidor local (se preciso) e abre uma janela Chrome/Edge."""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

ROOT = Path(__file__).resolve().parent
HOST = "127.0.0.1"
DEFAULT_PORT = 8765


def health(port: int, timeout: float = 1.0) -> dict | None:
    try:
        with urllib.request.urlopen(f"http://{HOST}:{port}/api/health", timeout=timeout) as response:
            data = json.loads(response.read().decode("utf-8"))
        if isinstance(data, dict) and data.get("app") == "DS4 Studio":
            return data
    except Exception:
        pass
    return None


def browser_candidates() -> list[str]:
    candidates = [
        Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe"),
        Path(r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe"),
        Path.home() / r"AppData\Local\Google\Chrome\Application\chrome.exe",
        Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"),
        Path(r"C:\Program Files\Microsoft\Edge\Application\msedge.exe"),
    ]
    existing: list[str] = []
    for candidate in candidates:
        if candidate.is_file() and str(candidate) not in existing:
            existing.append(str(candidate))
    return existing


def find_browser() -> str | None:
    candidates = browser_candidates()
    return candidates[0] if candidates else None


def open_window(url: str) -> bool:
    for browser in browser_candidates():
        try:
            process = subprocess.Popen(
                [browser, f"--app={url}", "--new-window"],
                stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                close_fds=True,
            )
        except Exception:
            continue
        try:
            code = process.wait(timeout=2.0)
        except subprocess.TimeoutExpired:
            return True  # o navegador continua rodando: a janela foi aberta
        if code == 0:
            return True  # a janela foi delegada a uma instancia ja aberta
    try:
        return bool(webbrowser.open(url))
    except Exception:
        return False


def show_error(message: str) -> None:
    try:
        if sys.stdout:
            print(message, file=sys.stderr or sys.stdout)
    except Exception:
        pass
    try:
        import ctypes
        ctypes.windll.user32.MessageBoxW(None, message, "DS4 Studio", 0x10)
    except Exception:
        pass


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Abrir o DS4 Studio")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--no-open", action="store_true")
    args = parser.parse_args(argv)
    port = args.port

    if health(port) is None:
        log_dir = ROOT / "data" / "logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        log_path = log_dir / "launcher.log"
        python_exe = ROOT / ".venv" / "Scripts" / "pythonw.exe"
        if not python_exe.is_file():
            python_exe = ROOT / ".venv" / "Scripts" / "python.exe"
        if not python_exe.is_file():
            python_exe = Path(sys.executable)
        cmd = [str(python_exe), "-m", "app.main", "--host", HOST, "--port", str(port)]
        flags = 0x00000008 | 0x00000200 | 0x08000000
        with open(log_path, "ab") as log_file:
            subprocess.Popen(
                cmd, cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=log_file, stderr=log_file,
                close_fds=True, creationflags=flags,
            )
        deadline = time.time() + 20.0
        while time.time() < deadline:
            if health(port, 0.5) is not None:
                break
            time.sleep(0.25)
        else:
            message = (
                f"O DS4 Studio nao respondeu em http://{HOST}:{port}.\n"
                f"Veja o log: {log_path}\n\n"
                "Verifique se o pacote aiohttp esta instalado no .venv do projeto."
            )
            (log_dir / "launcher-error.txt").write_text(message, encoding="utf-8")
            if not args.no_open:
                show_error(message)
            return 1

    url = f"http://{HOST}:{port}/"
    if not args.no_open:
        open_window(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
