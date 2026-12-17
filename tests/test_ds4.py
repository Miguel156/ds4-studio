import pytest

from app import ds4
from tests.fakes import make_report


class FakeIO:
    def __init__(self, features=None):
        self.features = features or {}
        self.sent: list[bytes] = []
        self.closed = False

    def send_feature_report(self, data) -> int:
        self.sent.append(bytes(data))
        return len(data)

    def get_feature_report(self, rid: int, length: int):
        if rid not in self.features:
            raise RuntimeError(f"sem feature 0x{rid:02x}")
        value = self.features[rid]
        if callable(value):
            value = value(rid, length)
        return list(value)

    def close(self) -> None:
        self.closed = True


def make_device(features=None):
    dev = object.__new__(ds4.DS4Device)
    dev._dev = FakeIO(features)
    dev.model_name = "DualShock 4 v2"
    dev.product_id = 0x09CC
    dev.vendor_id = 0x054C
    dev._interface = {}
    return dev


def test_parse_input_report_fields():
    raw = make_report(lx=10, ly=20, rx=30, ry=40, l2=77, r2=200,
                      b1=0x24, b2=0x09, b3=0x03)
    parsed = ds4.parse_input_report(raw)
    assert parsed is not None
    assert parsed["raw"] == {"left": {"x": 10, "y": 20}, "right": {"x": 30, "y": 40}}
    assert parsed["triggers"] == {"l2": 77, "r2": 200}
    assert parsed["dpad"] == "down"
    assert parsed["buttons"]["cross"] is True
    assert parsed["buttons"]["square"] is False
    assert parsed["buttons"]["l1"] is True
    assert parsed["buttons"]["r2"] is True
    assert parsed["buttons"]["ps"] is True
    assert parsed["buttons"]["touchpad"] is True


@pytest.mark.parametrize("report", [b"", bytes(5), bytes([0x02]) + bytes(63)])
def test_parse_invalid_report(report):
    assert ds4.parse_input_report(report) is None


@pytest.mark.parametrize("hw,model", [(0x3104, "JDM-001"), (0x7404, "JDM-040"),
                                      (0xb408, "JDM-055"), (0xdead, "Desconhecida")])
def test_board_model_mapping(hw, model):
    assert ds4.board_model_from_hw_minor(hw) == model


def test_set_feature_pads_to_64_bytes():
    dev = make_device()
    dev.set_feature(0x90, bytes([1, 2, 3]))
    sent = dev._dev.sent[0]
    assert len(sent) == 64
    assert sent[:4] == bytes([0x90, 1, 2, 3])
    assert sent[4:] == bytes(60)


@pytest.mark.parametrize("code,mode", [(0, "permanent"), (1, "temporary"), (2, "unknown")])
def test_query_nvs_status(code, mode):
    dev = make_device({0x11: bytes([0x11, code, 0])})
    assert dev.query_nvs_status() == {"mode": mode, "code": code}
    sent = dev._dev.sent[0]
    assert len(sent) == 64
    assert sent[:4] == bytes([0x08, 0xFF, 0x00, 0x0C])


def _identity_body() -> bytes:
    body = (
        b"Sep 21 2018".ljust(16, b"\x00")
        + b"04:50:51".ljust(16, b"\x00")
        + (0x0100).to_bytes(2, "little")
        + (0xb408).to_bytes(2, "little")
        + (1).to_bytes(4, "little")
        + (0xa00a).to_bytes(2, "little")
        + bytes(6)
    )
    assert len(body) == 48
    return body


def test_identify_original():
    body = _identity_body()
    dev = make_device({
        0xA3: bytes([0xA3]) + body,
        0x81: bytes([0x81]) + bytes(6),
    })
    info = dev.identify()
    assert info["build_date"] == "Sep 21 2018"
    assert info["build_time"] == "04:50:51"
    assert info["hw_version"] == "0100:b408"
    assert info["sw_version"] == "00000001.a00a"
    assert info["board_model"] == "JDM-055"
    assert info["device_type"] == "original"


def test_identify_clone_when_0x81_is_missing():
    dev = make_device({0xA3: bytes([0xA3]) + _identity_body()})
    info = dev.identify()
    assert info["device_type"] == "clone"


@pytest.mark.parametrize("method,send,exp91,exp92", [
    ("center_begin", [1, 1, 1], 0x91010101, 0x920101FF),
    ("center_sample", [3, 1, 1], 0x91010101, 0x920101FF),
    ("center_store", [2, 1, 1], 0x91010102, 0x92010101),
    ("range_begin", [1, 1, 2], 0x91010201, 0x920102FF),
    ("range_store", [2, 1, 2], 0x91010202, 0x92010201),
])
def test_calibration_protocol(monkeypatch, method, send, exp91, exp92):
    monkeypatch.setattr(ds4.time, "sleep", lambda _s: None)
    dev = make_device({
        0x91: exp91.to_bytes(4, "big"),
        0x92: exp92.to_bytes(4, "big"),
    })
    getattr(dev, method)()
    sent = dev._dev.sent[-1]
    assert len(sent) == 64
    assert sent[0] == 0x90
    assert sent[1:1 + len(send)] == bytes(send)
    assert dev._dev.sent[-1][1:4] == bytes(send)


def test_calibration_rejects_unexpected_response(monkeypatch):
    monkeypatch.setattr(ds4.time, "sleep", lambda _s: None)
    dev = make_device({
        0x91: (0x91010101).to_bytes(4, "big"),
        0x92: (0x92010100).to_bytes(4, "big"),
    })
    with pytest.raises(ds4.DS4Error, match="recusou"):
        dev.center_begin()


def test_commit_permanent_sends_unlock_then_lock(monkeypatch):
    monkeypatch.setattr(ds4.time, "sleep", lambda _s: None)
    dev = make_device()
    dev.commit_permanent()
    assert len(dev._dev.sent) == 2
    assert dev._dev.sent[0][:7] == bytes([0xA0, 0x0A, 0x02, 0x3E, 0x71, 0x7F, 0x89])
    assert dev._dev.sent[1][:4] == bytes([0xA0, 0x0A, 0x01, 0x00])


def test_dump_flash_mirror_reads_2048_bytes(monkeypatch):
    monkeypatch.setattr(ds4.time, "sleep", lambda _s: None)
    dev = make_device({0x11: bytes([0x11, 0xAA, 0xBB])})
    data = dev.dump_flash_mirror()
    assert len(data) == 2048
    assert data[:4] == bytes([0xAA, 0xBB, 0xAA, 0xBB])
    assert dev._dev.sent[0][:4] == bytes([0x08, 0xFF, 0x00, 0x00])
    assert dev._dev.sent[-1][:4] == bytes([0x08, 0xFF, 0x07, 0xFE])
