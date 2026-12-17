"""Persistencia da configuracao e dos backups da memoria do controle."""
from __future__ import annotations

import copy
import hashlib
import json
import os
import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any

from .processing import default_config, validate_config

BACKUP_NAME_RE = re.compile(r"^flash_[0-9_]+\.json$")


class ConfigStore:
    def __init__(self, data_dir: str | os.PathLike[str]):
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.path = self.data_dir / "config.json"
        self._lock = threading.RLock()
        self._config = default_config()
        self._load()

    def _load(self) -> None:
        if not self.path.exists():
            return
        try:
            self._config = validate_config(json.loads(self.path.read_text(encoding="utf-8")))
        except Exception:
            self._config = default_config()

    @property
    def config(self) -> dict[str, dict[str, float]]:
        with self._lock:
            return copy.deepcopy(self._config)

    def update(self, raw: Any) -> dict[str, dict[str, float]]:
        validated = validate_config(raw)
        with self._lock:
            self._config = validated
            self._save()
            return copy.deepcopy(self._config)

    def reset(self) -> dict[str, dict[str, float]]:
        return self.update(default_config())

    def _save(self) -> None:
        tmp = self.path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(self._config, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, self.path)


class BackupStore:
    def __init__(self, data_dir: str | os.PathLike[str]):
        self.data_dir = Path(data_dir)
        self.dir = self.data_dir / "backups"
        self.dir.mkdir(parents=True, exist_ok=True)

    def save_flash(self, data: bytes, device: dict[str, Any], note: str = "") -> dict[str, Any]:
        if not isinstance(data, (bytes, bytearray)) or len(data) == 0:
            raise ValueError("Dump da memoria vazio.")
        now = datetime.now().astimezone()
        name = f"flash_{now:%Y%m%d_%H%M%S}.json"
        suffix = 1
        while (self.dir / name).exists():
            suffix += 1
            name = f"flash_{now:%Y%m%d_%H%M%S}_{suffix}.json"
        raw = bytes(data)
        payload = {
            "format": "ds4-studio-flash-backup-v1",
            "created_at": now.isoformat(),
            "note": note,
            "device": device,
            "size": len(raw),
            "sha256": hashlib.sha256(raw).hexdigest(),
            "data_hex": raw.hex(),
        }
        path = self.dir / name
        tmp = path.with_suffix(".json.tmp")
        tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
        return self.summary(payload, name)

    @staticmethod
    def summary(payload: dict[str, Any], name: str) -> dict[str, Any]:
        return {
            "file": name,
            "created_at": payload.get("created_at"),
            "note": payload.get("note", ""),
            "size": payload.get("size"),
            "sha256": payload.get("sha256"),
            "device": payload.get("device", {}),
            "format": payload.get("format", ""),
        }

    def list(self) -> list[dict[str, Any]]:
        items: list[dict[str, Any]] = []
        for path in sorted(self.dir.glob("flash_*.json"), key=lambda p: p.stat().st_mtime, reverse=True):
            try:
                payload = json.loads(path.read_text(encoding="utf-8"))
                items.append(self.summary(payload, path.name))
            except Exception:
                continue
        return items

    def get(self, name: str) -> dict[str, Any]:
        if not BACKUP_NAME_RE.match(name) or Path(name).name != name:
            raise FileNotFoundError("Backup nao encontrado.")
        path = self.dir / name
        if not path.is_file():
            raise FileNotFoundError("Backup nao encontrado.")
        return json.loads(path.read_text(encoding="utf-8"))
