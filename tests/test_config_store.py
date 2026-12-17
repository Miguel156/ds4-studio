import hashlib
import json

import pytest

from app.config_store import BackupStore, ConfigStore
from app.processing import default_config


def test_config_store_roundtrip(tmp_path):
    store = ConfigStore(tmp_path / "data")
    assert store.config == default_config()

    updated = store.config
    updated["left"]["deadzone"] = 12.5
    updated["right"]["center_x"] = 131.0
    saved = store.update(updated)
    assert saved["left"]["deadzone"] == 12.5
    assert (tmp_path / "data" / "config.json").is_file()

    reloaded = ConfigStore(tmp_path / "data")
    assert reloaded.config["left"]["deadzone"] == 12.5
    assert reloaded.config["right"]["center_x"] == 131.0


def test_config_store_rejects_invalid_and_keeps_previous(tmp_path):
    store = ConfigStore(tmp_path / "data")
    bad = store.config
    bad["left"]["deadzone"] = 99.0
    with pytest.raises(ValueError):
        store.update(bad)
    assert store.config == default_config()


def test_config_store_reset_and_corrupt_file(tmp_path):
    data_dir = tmp_path / "data"
    store = ConfigStore(data_dir)
    updated = store.config
    updated["left"]["deadzone"] = 30.0
    store.update(updated)
    assert store.reset()["left"]["deadzone"] == 0.0
    (data_dir / "config.json").write_text("{nao-e-json", encoding="utf-8")
    assert ConfigStore(data_dir).config == default_config()


def test_backup_store_saves_json_and_metadata(tmp_path):
    store = BackupStore(tmp_path / "data")
    payload = bytes(range(256)) * 8
    summary = store.save_flash(payload, {"model": "DualShock 4 v2"}, note="teste")
    assert summary["size"] == 2048
    assert summary["sha256"] == hashlib.sha256(payload).hexdigest()
    assert summary["file"].startswith("flash_") and summary["file"].endswith(".json")
    assert store.list()[0]["file"] == summary["file"]

    full = store.get(summary["file"])
    assert full["format"] == "ds4-studio-flash-backup-v1"
    assert full["note"] == "teste"
    assert full["data_hex"] == payload.hex()
    assert len(full["data_hex"]) == 4096


def test_backup_store_rejects_invalid_names(tmp_path):
    store = BackupStore(tmp_path / "data")
    with pytest.raises(FileNotFoundError):
        store.get("../config.json")
    with pytest.raises(FileNotFoundError):
        store.get("nao_existe.json")
    with pytest.raises(ValueError):
        store.save_flash(b"", {})
