"""Script de entrada do executavel Windows (PyInstaller)."""
from app.main import frozen_main

if __name__ == "__main__":
    raise SystemExit(frozen_main())
