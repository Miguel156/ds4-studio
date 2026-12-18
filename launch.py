"""Launcher do DS4 Studio no modo codigo-fonte: inicia o servidor local e abre a janela."""
from __future__ import annotations

import argparse
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from app.browser import (  # noqa: E402
    DEFAULT_PORT, HOST, app_url, health, open_window, show_message,
)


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
                "Verifique se as dependencias estao instaladas: pip install -r requirements.txt\n"
                "Ou use o executavel portatil em assets\\ (nao precisa de Python)."
            )
            (log_dir / "launcher-error.txt").write_text(message, encoding="utf-8")
            if not args.no_open:
                show_message(message)
            return 1

    url = app_url(port)
    if not args.no_open:
        open_window(url)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
