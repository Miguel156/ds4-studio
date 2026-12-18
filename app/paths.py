"""Caminhos do DS4 Studio para execução em código-fonte e no executável PyInstaller."""
from __future__ import annotations

import os
import sys
from pathlib import Path

APP_NAME = "DS4 Studio"


def is_frozen() -> bool:
    return bool(getattr(sys, "frozen", False))


def resource_root() -> Path:
    if is_frozen():
        bundle = getattr(sys, "_MEIPASS", None)
        if bundle:
            return Path(bundle)
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parent.parent


def resource_path(*parts: str) -> Path:
    return resource_root().joinpath(*parts)


def static_dir() -> Path:
    return resource_path("app", "static")


def vendor_dir() -> Path:
    return resource_path("app", "vendor")


def default_data_dir() -> Path:
    env = os.environ.get("DS4STUDIO_DATA_DIR")
    if env:
        return Path(env).expanduser()
    if is_frozen():
        local = os.environ.get("LOCALAPPDATA")
        base = Path(local) if local else Path.home() / "AppData" / "Local"
        return base / APP_NAME / "data"
    return resource_root() / "data"
