"""Descoberta do navegador e abertura da janela em modo aplicativo."""
from __future__ import annotations

import json
import subprocess
import sys
import time
import urllib.request
import webbrowser
from pathlib import Path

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


def wait_health(port: int, timeout: float = 15.0) -> dict | None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        found = health(port, 0.5)
        if found is not None:
            return found
        time.sleep(0.25)
    return None


def app_url(port: int = DEFAULT_PORT) -> str:
    return f"http://{HOST}:{port}/"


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


def show_message(message: str, title: str = "DS4 Studio", error: bool = False) -> None:
    try:
        if sys.stderr is not None:
            print(message, file=sys.stderr)
    except Exception:
        pass
    try:
        import ctypes
        icon = 0x10 if error else 0x40
        ctypes.windll.user32.MessageBoxW(None, message, title, icon)
    except Exception:
        pass
