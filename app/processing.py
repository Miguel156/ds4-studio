"""Processamento dos analogicos: calibracao manual em software + zona morta radial."""
from __future__ import annotations

import math
from typing import Any

STICKS = ("left", "right")
DEFAULT_STICK: dict[str, float] = {
    "deadzone": 0.0, "curve": 1.0,
    "center_x": 128.0, "center_y": 128.0,
    "min_x": 0.0, "max_x": 255.0, "min_y": 0.0, "max_y": 255.0,
}


def default_config() -> dict[str, dict[str, float]]:
    return {s: dict(DEFAULT_STICK) for s in STICKS}


def _num(value: Any, name: str) -> float:
    if isinstance(value, bool):
        raise ValueError(f"{name}: numero esperado")
    try:
        n = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"{name}: numero esperado") from exc
    if not math.isfinite(n):
        raise ValueError(f"{name}: numero invalido")
    return n


def validate_stick(raw: Any, stick: str) -> dict[str, float]:
    if not isinstance(raw, dict):
        raise ValueError(f"{stick}: configuracao invalida")
    out = {k: _num(raw.get(k, v), f"{stick}.{k}") for k, v in DEFAULT_STICK.items()}
    if not 0.0 <= out["deadzone"] <= 50.0:
        raise ValueError(f"{stick}: zona morta deve ficar entre 0 e 50%")
    if not 0.5 <= out["curve"] <= 4.0:
        raise ValueError(f"{stick}: curva deve ficar entre 0,5 e 4,0")
    for ax in ("x", "y"):
        lo, c, hi = out[f"min_{ax}"], out[f"center_{ax}"], out[f"max_{ax}"]
        for name, val in ((f"min_{ax}", lo), (f"center_{ax}", c), (f"max_{ax}", hi)):
            if not 0.0 <= val <= 255.0:
                raise ValueError(f"{stick}.{name} deve ficar entre 0 e 255")
        if not lo + 2.0 <= c <= hi - 2.0:
            raise ValueError(f"{stick}: centro {ax.upper()} precisa ficar dentro da faixa (min+2 <= centro <= max-2)")
    return out


def validate_config(raw: Any) -> dict[str, dict[str, float]]:
    if not isinstance(raw, dict):
        raise ValueError("Configuracao invalida")
    return {s: validate_stick(raw.get(s, {}), s) for s in STICKS}


def normalize_raw(raw_x: float, raw_y: float, cfg: dict[str, float]) -> tuple[float, float]:
    """Converte contagens brutas (0..255) em vetor [-1,1]. Y do HID e invertido (menor = cima)."""
    x = max(0.0, min(255.0, float(raw_x)))
    y = max(0.0, min(255.0, float(raw_y)))
    cx, cy = cfg["center_x"], cfg["center_y"]
    dx = x - cx
    nx = dx / max(1e-9, cfg["max_x"] - cx) if dx >= 0 else dx / max(1e-9, cx - cfg["min_x"])
    dy = cy - y
    ny = dy / max(1e-9, cy - cfg["min_y"]) if dy >= 0 else dy / max(1e-9, cfg["max_y"] - cy)
    return max(-1.0, min(1.0, nx)), max(-1.0, min(1.0, ny))


def process_stick(raw_x: float, raw_y: float, cfg: dict[str, float]) -> dict[str, Any]:
    """Calibra (centro/faixa) e aplica zona morta radial com reescala + curva."""
    cal_x, cal_y = normalize_raw(raw_x, raw_y, cfg)
    magnitude = math.hypot(cal_x, cal_y)
    if magnitude > 1.0 and magnitude > 1e-12:
        unit_x, unit_y, radial = cal_x / magnitude, cal_y / magnitude, 1.0
    elif magnitude > 1e-12:
        unit_x, unit_y, radial = cal_x / magnitude, cal_y / magnitude, magnitude
    else:
        unit_x, unit_y, radial = 0.0, 0.0, 0.0
    dz = cfg["deadzone"] / 100.0
    inside = radial <= dz + 1e-12
    if inside:
        out_x = out_y = out_magnitude = 0.0
    else:
        scaled = max(0.0, min(1.0, (radial - dz) / max(1e-9, 1.0 - dz)))
        exponent = cfg["curve"]
        if abs(exponent - 1.0) > 1e-9:
            scaled = scaled ** exponent
        out_x, out_y, out_magnitude = unit_x * scaled, unit_y * scaled, scaled
    return {
        "calibrated": {"x": cal_x, "y": cal_y, "magnitude": magnitude},
        "processed": {"x": out_x, "y": out_y, "magnitude": out_magnitude},
        "inside_deadzone": inside,
        "deadzone_radius": dz,
    }
