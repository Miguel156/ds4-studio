import time
from contextlib import contextmanager

import pytest

import app.service as service_module
from app.config_store import BackupStore, ConfigStore
from app.service import DeviceService
from tests.fakes import FakeDS4Device, FakeVirtualPad, dependency_manager, make_report, ready_dependencies


def wait_for(predicate, timeout=3.0):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if predicate():
                return True
        except Exception:
            pass
        time.sleep(0.02)
    return False


@contextmanager
def running_service(tmp_path, device=None, pad=None, dependencies=None):
    dev = device or FakeDS4Device()
    config_store = ConfigStore(tmp_path / "data")
    backup_store = BackupStore(tmp_path / "data")
    virtual = pad if pad is not None else FakeVirtualPad()
    svc = DeviceService(
        config_store, backup_store,
        device_factory=lambda: dev,
        virtual_factory=lambda: virtual,
        reconnect_delay=0.05,
        dependencies=dependencies or ready_dependencies(),
    )
    svc.start()
    try:
        assert wait_for(lambda: svc.get_snapshot()["device"]["connected"], 2.0), "servico nao conectou"
        yield svc, dev, virtual, config_store, backup_store
    finally:
        svc.stop()


def command(svc, name, payload=None):
    return svc.request_command(name, payload or {}).result(timeout=4.0)


def test_connect_input_and_snapshot(tmp_path):
    with running_service(tmp_path) as (svc, dev, pad, config_store, backup_store):
        dev.reports.append(make_report(lx=250, ly=128, rx=128, ry=128, b1=0x24))
        assert wait_for(lambda: svc.get_snapshot()["input"] is not None, 2.0)
        snap = svc.get_snapshot()
        assert snap["device"]["connected"] is True
        assert snap["device"]["nvs"]["mode"] == "temporary"
        assert snap["device"]["nvs"]["label"] == "Temporário"
        assert snap["input"]["raw"]["left"] == {"x": 250, "y": 128}
        assert snap["input"]["dpad"] == "down"
        assert snap["input"]["buttons"]["cross"] is True
        assert snap["sticks"]["left"]["processed"]["magnitude"] == pytest.approx((250 - 128) / 127, abs=1e-3)
        assert set(snap) >= {
            "ts", "device", "input", "sticks", "virtual", "calibration",
            "dependencies", "capabilities", "installer", "dependencies_alert",
        }
        assert snap["dependencies"]["hidapi"]["ok"] is True
        assert snap["capabilities"]["virtual_pad"] is True


def test_capture_center_uses_recent_average(tmp_path):
    with running_service(tmp_path) as (svc, dev, pad, config_store, backup_store):
        dev.reports.append(make_report(lx=130, ly=137, rx=128, ry=128))
        assert wait_for(lambda: (
            svc.get_snapshot()["sticks"] is not None
            and abs(svc.get_snapshot()["sticks"]["left"]["raw_avg"]["x"] - 130.0) < 0.01
            and abs(svc.get_snapshot()["sticks"]["left"]["raw_avg"]["y"] - 137.0) < 0.01
        ), 2.5)
        result = command(svc, "capture_center", {"stick": "left"})
        assert result["ok"] is True
        assert result["captured"]["left"] == {"x": 130.0, "y": 137.0}
        assert result["config"]["left"]["center_x"] == 130.0
        assert result["config"]["left"]["center_y"] == 137.0
        assert config_store.config["left"]["center_y"] == 137.0
        assert wait_for(lambda: (
            abs(svc.get_snapshot()["sticks"]["left"]["calibrated"]["x"]) < 0.01
            and abs(svc.get_snapshot()["sticks"]["left"]["calibrated"]["y"]) < 0.01
        ), 1.0)


def test_virtual_pad_receives_processed_state(tmp_path):
    pad = FakeVirtualPad()
    with running_service(tmp_path, pad=pad) as (svc, dev, virtual, config_store, backup_store):
        dev.reports.append(make_report(lx=250, ly=128, rx=128, ry=128))
        assert wait_for(lambda: svc.get_snapshot()["sticks"] is not None, 2.0)
        result = command(svc, "enable_virtual")
        assert result["ok"] is True
        assert wait_for(lambda: len(pad.updates) > 0, 2.0)
        assert pad.updates[-1]["left"]["x"] == pytest.approx((250 - 128) / 127, abs=1e-3)
        snap = svc.get_snapshot()
        assert snap["virtual"]["enabled"] is True
        assert snap["virtual"]["error"] is None
        assert command(svc, "disable_virtual")["ok"] is True
        assert pad.closed is True
        assert wait_for(lambda: svc.get_snapshot()["virtual"]["enabled"] is False, 1.0)


def test_virtual_pad_error_disables_output(tmp_path):
    pad = FakeVirtualPad(fail=True)
    with running_service(tmp_path, pad=pad) as (svc, dev, virtual, config_store, backup_store):
        dev.reports.append(make_report(lx=250, ly=128, rx=128, ry=128))
        assert wait_for(lambda: svc.get_snapshot()["sticks"] is not None, 2.0)
        assert command(svc, "enable_virtual")["ok"] is True
        assert wait_for(lambda: svc.get_snapshot()["virtual"]["enabled"] is False, 2.0)
        snap = svc.get_snapshot()
        assert snap["virtual"]["error"] and "falha simulada" in snap["virtual"]["error"]
        assert pad.closed is True


def test_center_calibration_and_permanent_save_is_backed_up(tmp_path):
    with running_service(tmp_path) as (svc, dev, pad, config_store, backup_store):
        dev.reports.append(make_report())
        assert wait_for(lambda: svc.get_snapshot()["sticks"] is not None, 2.0)
        assert command(svc, "save_permanent")["ok"] is False
        assert command(svc, "calibration", {"action": "center_sample"})["ok"] is False
        assert command(svc, "calibration", {"action": "center_begin"})["ok"] is True
        assert svc.get_snapshot()["calibration"]["center_active"] is True
        sample = command(svc, "calibration", {"action": "center_sample"})
        assert sample["ok"] is True and sample["samples"] == 1
        assert command(svc, "calibration", {"action": "center_store"})["ok"] is True
        snap = svc.get_snapshot()
        assert snap["calibration"]["modified"] is True
        assert snap["calibration"]["center_active"] is False
        assert "center_store" in dev.actions

        result = command(svc, "save_permanent")
        assert result["ok"] is True
        assert dev.actions[-1] == "commit_permanent"
        assert result["backup"]["size"] == 2048
        assert result["nvs"]["mode"] == "permanent"
        backups = backup_store.list()
        assert len(backups) == 1
        assert "automatico antes de salvar permanentemente" in backups[0]["note"]
        snap = svc.get_snapshot()
        assert snap["calibration"]["modified"] is False
        assert snap["device"]["nvs"]["mode"] == "permanent"


def test_clone_device_blocks_firmware_commands(tmp_path):
    dev = FakeDS4Device(device_type="clone")
    with running_service(tmp_path, device=dev) as (svc, device, pad, config_store, backup_store):
        device.reports.append(make_report())
        assert wait_for(lambda: svc.get_snapshot()["sticks"] is not None, 2.0)
        backup = command(svc, "backup_flash")
        assert backup["ok"] is False and "clone" in backup["error"]
        begin = command(svc, "calibration", {"action": "center_begin"})
        assert begin["ok"] is False and "clone" in begin["error"]
        assert command(svc, "save_permanent")["ok"] is False


def test_range_collection_requires_movement(monkeypatch, tmp_path):
    monkeypatch.setattr(service_module, "MIN_RANGE_SECONDS", 0.0)
    with running_service(tmp_path) as (svc, dev, pad, config_store, backup_store):
        dev.reports.append(make_report(lx=128, ly=128, rx=128, ry=128))
        assert wait_for(lambda: svc.get_snapshot()["sticks"] is not None, 2.0)
        assert command(svc, "calibration", {"action": "range_begin"})["ok"] is True
        blocked = command(svc, "calibration", {"action": "range_store"})
        assert blocked["ok"] is False
        assert blocked["motion_ok"] is False

        dev.reports.extend([
            make_report(lx=0, ly=255, rx=255, ry=0),
            make_report(lx=255, ly=0, rx=0, ry=255),
        ])

        def spans_ok():
            sticks = svc.get_snapshot()["sticks"]
            return bool(sticks) and all(
                sticks[s]["observed"]["span"]["x"] >= 60 and sticks[s]["observed"]["span"]["y"] >= 60
                for s in ("left", "right")
            )

        assert wait_for(spans_ok, 2.0)
        stored = command(svc, "calibration", {"action": "range_store"})
        assert stored["ok"] is True
        assert "range_store" in dev.actions
        snap = svc.get_snapshot()
        assert snap["calibration"]["range_active"] is False
        assert snap["calibration"]["modified"] is True


def test_missing_vigem_blocks_virtual_until_embedded_installer_runs(tmp_path):
    raw = {"hidapi": True, "vgamepad": True, "vigem": {"installed": False, "running": False}}
    installer = tmp_path / "ViGEmBusSetup_test.exe"
    installer.write_bytes(b"MZ fake installer")
    launched = []

    def launcher(path):
        launched.append(path)
        raw["vigem"] = {"installed": True, "running": True}
        return True

    deps = dependency_manager(raw, launcher=launcher, installer_path=installer)
    with running_service(tmp_path, dependencies=deps) as (svc, dev, pad, config_store, backup_store):
        snap = svc.get_snapshot()
        assert snap["capabilities"]["live_feedback"] is True
        assert snap["capabilities"]["virtual_pad"] is False
        assert snap["dependencies"]["vigem"]["can_install"] is True
        assert snap["virtual"]["available"] is False
        assert "ViGEmBus" in snap["virtual"]["error"]
        assert "Controle virtual" in snap["dependencies_alert"]

        blocked = command(svc, "enable_virtual")
        assert blocked["ok"] is False and "ViGEmBus" in blocked["error"]
        assert pad.updates == []

        installed = command(svc, "install_dependency", {"dependency": "vigem"})
        assert installed["ok"] is True
        assert launched == [installer]
        assert "instalador" in installed["message"].lower()
        assert wait_for(lambda: svc.get_snapshot()["capabilities"]["virtual_pad"], 1.0)
        assert svc.get_snapshot()["dependencies_alert"] is None

        enabled = command(svc, "enable_virtual")
        assert enabled["ok"] is True
        assert svc.get_snapshot()["virtual"]["available"] is True
        assert command(svc, "disable_virtual")["ok"] is True


def test_missing_hidapi_blocks_live_feedback_and_calibration(tmp_path):
    raw = {"hidapi": False, "vgamepad": True, "vigem": {"installed": True, "running": True}}
    calls = []

    def factory():
        calls.append("connect")
        raise AssertionError("nao deveria abrir o dispositivo sem HIDAPI")

    deps = dependency_manager(raw, installer_path=tmp_path / "missing-installer.exe")
    svc = DeviceService(
        ConfigStore(tmp_path / "data"), BackupStore(tmp_path / "data"),
        device_factory=factory, virtual_factory=FakeVirtualPad,
        reconnect_delay=0.02, dependencies=deps,
    )
    svc.start()
    try:
        assert wait_for(lambda: svc.get_snapshot()["device"]["status"] == "disconnected", 2.0)
        time.sleep(0.1)
        assert calls == []
        snap = svc.get_snapshot()
        assert snap["capabilities"]["live_feedback"] is False
        assert snap["capabilities"]["firmware_calibration"] is False
        assert snap["capabilities"]["virtual_pad"] is False
        assert snap["dependencies"]["hidapi"]["ok"] is False
        assert "HIDAPI" in snap["dependencies_alert"]
        assert "HIDAPI" in snap["virtual"]["error"]
        assert snap["device"]["connected"] is False
        blocked = [
            command(svc, "capture_center", {"stick": "left"}),
            command(svc, "calibration", {"action": "center_begin"}),
            command(svc, "backup_flash"),
            command(svc, "enable_virtual"),
        ]
        assert all(result["ok"] is False for result in blocked)
        recheck = command(svc, "recheck_dependencies")
        assert recheck["ok"] is True and "HIDAPI" in recheck["message"]
    finally:
        svc.stop()
