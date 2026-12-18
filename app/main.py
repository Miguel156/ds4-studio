"""Ponto de entrada do DS4 Studio: python -m app.main [--port 8765] [--open-window]."""
from __future__ import annotations

import argparse
import logging
import sys
import threading
from pathlib import Path

from aiohttp import web

from . import __version__, paths
from .browser import DEFAULT_PORT, HOST, app_url, health, open_window, show_message, wait_health
from .server import create_app


def _setup_logging(data_dir: Path) -> Path:
    log_dir = data_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "ds4studio.log"
    handlers: list[logging.Handler] = [
        logging.FileHandler(log_path, encoding="utf-8"),
    ]
    if sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
    )
    return log_path


def _parse_args(argv: list[str] | None, open_window_default: bool) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="DS4 Studio")
    parser.add_argument("--host", default=HOST)
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    parser.add_argument("--data-dir", default=None)
    parser.add_argument(
        "--open-window", action=argparse.BooleanOptionalAction, default=open_window_default,
        help="Abre a janela do app em modo aplicativo (padrao no executavel).",
    )
    return parser.parse_args(argv)


def _open_when_ready(host: str, port: int) -> None:
    def worker() -> None:
        if wait_health(port, 20.0) is not None:
            if not open_window(app_url(port)):
                show_message(
                    "O DS4 Studio esta em execucao, mas nao foi possivel abrir a janela do navegador.\n"
                    f"Abra manualmente: http://{host}:{port}/"
                )
        else:
            show_message(
                "O servidor local do DS4 Studio nao respondeu. Veja os logs em "
                f"{paths.default_data_dir() / 'logs'} e tente novamente.",
                error=True,
            )

    threading.Thread(target=worker, name="ds4-open-window", daemon=True).start()


def main(argv: list[str] | None = None, *, open_window_default: bool = False) -> int:
    args = _parse_args(argv, open_window_default)
    if args.open_window and health(args.port, 0.7) is not None:
        # Ja existe uma instancia saudavel: apenas abre outra janela.
        if not open_window(app_url(args.port)):
            show_message(f"Nao foi possivel abrir a janela. Acesse manualmente: http://{args.host}:{args.port}/")
        return 0
    data_dir = Path(args.data_dir).expanduser() if args.data_dir else paths.default_data_dir()
    _setup_logging(data_dir)
    logging.getLogger(__name__).info(
        "DS4 Studio %s iniciando em http://%s:%s (dados: %s, empacotado=%s)",
        __version__, args.host, args.port, data_dir, paths.is_frozen(),
    )
    app = create_app(data_dir)
    if args.open_window:
        async def schedule_window(app: web.Application) -> None:
            _open_when_ready(args.host, args.port)
        app.on_startup.append(schedule_window)
    web.run_app(app, host=args.host, port=args.port, print=None, access_log=None)
    return 0


def frozen_main(argv: list[str] | None = None) -> int:
    """Entrada do executavel PyInstaller: janela por padrao e erros visiveis."""
    raw = list(sys.argv[1:] if argv is None else argv)
    if not any(item == "--open-window" or item == "--no-open-window" for item in raw):
        raw.append("--open-window")
    try:
        return main(raw, open_window_default=True)
    except SystemExit:
        raise
    except Exception as exc:  # pragma: no cover - protecao do executavel
        logging.getLogger(__name__).exception("Falha fatal no DS4 Studio")
        log_dir = paths.default_data_dir() / "logs"
        show_message(
            f"O DS4 Studio nao conseguiu iniciar:\n{exc}\n\n"
            f"Verifique o log em: {log_dir / 'ds4studio.log'}",
            error=True,
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
