import pytest

from app.dependencies import DependencyManager
from tests.fakes import dependency_manager


def test_snapshot_lists_all_ready_dependencies_and_bundled_installer(tmp_path):
    installer = tmp_path / "ViGEmBus_test.exe"
    installer.write_bytes(b"MZ")
    manager = DependencyManager(
        probe=lambda: {
            "hidapi": True, "vgamepad": True,
            "vigem": {"installed": True, "running": True},
        },
        installer_path=installer, frozen=True, launcher=lambda path: True,
    )
    snap = manager.snapshot(force=True)
    assert snap["missing"] == []
    assert snap["alert"] is None
    assert snap["capabilities"] == {
        "live_feedback": True, "firmware_calibration": True,
        "virtual_pad": True, "dependency_installer": True,
    }
    assert snap["dependencies"]["hidapi"]["status"] == "Incluída"
    assert snap["dependencies"]["vgamepad"]["status"] == "Incluída"
    assert snap["dependencies"]["vigem"]["status"] == "Em execução"
    assert snap["installer"]["available"] is True
    already = manager.install("vigem")
    assert already["ok"] is True and "já está instalado" in already["message"]


def test_missing_driver_reports_warning_and_installs_through_launcher(tmp_path):
    installer = tmp_path / "ViGEmBus_test.exe"
    installer.write_bytes(b"MZ")
    raw = {"hidapi": True, "vgamepad": True, "vigem": {"installed": False, "running": False}}
    launched = []

    def launcher(path):
        launched.append(path)
        raw["vigem"] = {"installed": True, "running": True}
        return True

    manager = dependency_manager(raw, launcher=launcher, installer_path=installer)
    snap = manager.snapshot(force=True)
    assert snap["missing"] == ["vigem"]
    assert snap["capabilities"]["virtual_pad"] is False
    assert snap["capabilities"]["live_feedback"] is True
    assert "Controle virtual" in snap["alert"] and "ViGEmBus" in snap["alert"]
    assert snap["dependencies"]["vigem"]["running"] is False
    assert snap["dependencies"]["vigem"]["can_install"] is True
    assert "Instalar ViGEmBus" in snap["dependencies"]["vigem"]["hint"]

    result = manager.install("vigem")
    assert result["ok"] is True
    assert launched == [installer]
    assert "instalador" in result["message"].lower()
    after = manager.snapshot(force=True)
    assert after["missing"] == []
    assert after["capabilities"]["virtual_pad"] is True
    assert after["alert"] is None


def test_launcher_failure_is_reported_and_missing_installer_blocks_action(tmp_path):
    raw = {"hidapi": True, "vgamepad": True, "vigem": {"installed": False, "running": False}}
    failing = dependency_manager(raw, launcher=lambda path: False, installer_path=tmp_path / "setup.exe")
    (tmp_path / "setup.exe").write_bytes(b"MZ")
    result = failing.install("vigem")
    assert result["ok"] is False and "permissão" in result["error"].lower()
    snap = failing.snapshot(force=True)
    assert snap["installer"]["error"] and snap["capabilities"]["virtual_pad"] is False

    without = dependency_manager(raw, installer_path=tmp_path / "nao-existe.exe")
    snap = without.snapshot(force=True)
    assert snap["installer"]["available"] is False
    assert snap["dependencies"]["vigem"]["can_install"] is False
    result = without.install("vigem")
    assert result["ok"] is False and "não está disponível" in result["error"]
    unknown = without.install("outra")
    assert unknown["ok"] is False and "sem instalador" in unknown["error"]


def test_stopped_driver_and_missing_libraries_are_reported(tmp_path):
    raw = {
        "hidapi": True, "vgamepad": False,
        "vigem": {"installed": True, "running": False},
    }
    manager = dependency_manager(raw, installer_path=tmp_path / "setup.exe")
    (tmp_path / "setup.exe").write_bytes(b"MZ")
    snap = manager.snapshot(force=True)
    assert snap["dependencies"]["vgamepad"]["ok"] is False
    assert "vgamepad" in snap["dependencies"]["vgamepad"]["hint"]
    assert snap["dependencies"]["vigem"]["status"] == "Instalado, parado"
    assert snap["capabilities"]["virtual_pad"] is False
    assert "vgamepad" in snap["alert"]
    assert snap["missing"] == ["vgamepad", "vigem"]

    blocked_only = dependency_manager(
        {"hidapi": True, "vgamepad": True, "vigem": {"installed": True, "running": False}},
        installer_path=tmp_path / "setup.exe",
    )
    snap = blocked_only.snapshot(force=True)
    assert snap["missing"] == ["vigem"]
    assert "serviço" in snap["dependencies"]["vigem"]["detail"].lower()
    assert snap["dependencies"]["vigem"]["can_install"] is True


def test_probe_failure_is_tolerated_and_marks_everything_missing():
    def broken_probe():
        raise RuntimeError("sonda indisponivel")

    manager = DependencyManager(probe=broken_probe, launcher=lambda path: True, frozen=False)
    snap = manager.snapshot(force=True)
    assert snap["missing"] == ["hidapi", "vgamepad", "vigem"]
    assert snap["dependencies"]["hidapi"]["ok"] is False
    assert snap["capabilities"]["live_feedback"] is False
    assert snap["alert"]


def test_default_probe_never_raises_and_returns_expected_shape():
    from app.dependencies import default_probe

    raw = default_probe()
    assert set(raw) == {"hidapi", "vgamepad", "vigem"}
    assert isinstance(raw["hidapi"], bool) and isinstance(raw["vgamepad"], bool)
    assert isinstance(raw["vigem"]["installed"], bool)
    assert isinstance(raw["vigem"]["running"], bool)
