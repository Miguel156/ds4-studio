import math

import pytest

from app.processing import (
    default_config, normalize_raw, process_stick, validate_config, validate_stick,
)


def test_default_config_is_valid_and_independent():
    cfg = validate_config(default_config())
    assert set(cfg) == {"left", "right"}
    assert cfg["left"]["deadzone"] == 0.0
    assert cfg["left"]["center_x"] == 128.0
    cfg["left"]["deadzone"] = 20.0
    assert default_config()["left"]["deadzone"] == 0.0


def test_validation_rejects_invalid_values():
    with pytest.raises(ValueError, match="zona morta"):
        validate_stick({"deadzone": 51}, "left")
    with pytest.raises(ValueError, match="curva"):
        validate_stick({"curve": 0.2}, "left")
    with pytest.raises(ValueError, match="centro"):
        validate_stick({"center_x": 1.0}, "left")
    with pytest.raises(ValueError, match="entre 0 e 255"):
        validate_stick({"max_y": 300.0}, "right")
    with pytest.raises(ValueError):
        validate_config([])


def test_normalize_defaults_and_y_inversion():
    cfg = default_config()["left"]
    assert normalize_raw(128, 128, cfg) == pytest.approx((0.0, 0.0))
    assert normalize_raw(255, 0, cfg) == pytest.approx((1.0, 1.0))
    assert normalize_raw(0, 255, cfg) == pytest.approx((-1.0, -1.0))
    assert normalize_raw(255, 255, cfg) == pytest.approx((1.0, -1.0))
    assert normalize_raw(300, -20, cfg) == pytest.approx((1.0, 1.0))


def test_normalize_manual_center_and_range():
    cfg = default_config()["left"]
    cfg.update({"center_x": 100.0, "min_x": 20.0, "max_x": 220.0,
                "center_y": 140.0, "min_y": 20.0, "max_y": 240.0})
    assert normalize_raw(100, 140, cfg) == pytest.approx((0.0, 0.0))
    assert normalize_raw(220, 240, cfg) == pytest.approx((1.0, -1.0))
    assert normalize_raw(20, 20, cfg) == pytest.approx((-1.0, 1.0))


def test_radial_deadzone_and_rescale():
    cfg = default_config()["left"]
    cfg["deadzone"] = 20.0
    assert process_stick(128, 128, cfg)["inside_deadzone"] is True
    inside = process_stick(147.05, 128, cfg)  # ~0.15 de curso
    assert inside["inside_deadzone"] is True
    assert inside["processed"] == {"x": 0.0, "y": 0.0, "magnitude": 0.0}
    half = process_stick(128 + 0.6 * 127, 128, cfg)  # 0.6 -> (0.6-0.2)/0.8 = 0.5
    assert half["inside_deadzone"] is False
    assert half["processed"]["magnitude"] == pytest.approx(0.5, abs=1e-6)
    assert half["processed"]["x"] == pytest.approx(0.5, abs=1e-6)
    edge = process_stick(255, 128, cfg)
    assert edge["processed"]["magnitude"] == pytest.approx(1.0, abs=1e-6)
    assert edge["processed"]["x"] == pytest.approx(1.0, abs=1e-6)


def test_curve_and_circular_clamp():
    cfg = default_config()["left"]
    cfg["curve"] = 2.0
    half = process_stick(128 + 0.5 * 127, 128, cfg)
    assert half["processed"]["magnitude"] == pytest.approx(0.25, abs=1e-6)
    # diagonal cru: cada eixo = 1, mas a magnitude radial e limitada a 1
    diagonal = process_stick(255, 0, default_config()["left"])
    assert diagonal["calibrated"]["magnitude"] == pytest.approx(math.sqrt(2), abs=1e-6)
    assert diagonal["processed"]["magnitude"] == pytest.approx(1.0, abs=1e-6)
    assert diagonal["processed"]["x"] == pytest.approx(math.sqrt(0.5), abs=1e-6)
    assert diagonal["processed"]["y"] == pytest.approx(math.sqrt(0.5), abs=1e-6)


def test_zero_curve_clamps_to_unit_circle():
    cfg = default_config()["left"]
    cfg["curve"] = 0.5
    out = process_stick(255, 128, cfg)
    assert out["processed"]["magnitude"] == pytest.approx(1.0, abs=1e-6)
