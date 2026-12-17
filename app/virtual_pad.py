"""Controle virtual Xbox 360 (ViGEmBus) para aplicar zona morta e curva aos jogos."""
from __future__ import annotations

import gc
from typing import Any


class VirtualPadError(RuntimeError):
    pass


DPAD_BUTTONS = {
    "up": "XUSB_GAMEPAD_DPAD_UP",
    "down": "XUSB_GAMEPAD_DPAD_DOWN",
    "left": "XUSB_GAMEPAD_DPAD_LEFT",
    "right": "XUSB_GAMEPAD_DPAD_RIGHT",
}

BUTTON_MAP = {
    "cross": "XUSB_GAMEPAD_A",
    "circle": "XUSB_GAMEPAD_B",
    "square": "XUSB_GAMEPAD_X",
    "triangle": "XUSB_GAMEPAD_Y",
    "l1": "XUSB_GAMEPAD_LEFT_SHOULDER",
    "r1": "XUSB_GAMEPAD_RIGHT_SHOULDER",
    "l3": "XUSB_GAMEPAD_LEFT_THUMB",
    "r3": "XUSB_GAMEPAD_RIGHT_THUMB",
    "share": "XUSB_GAMEPAD_BACK",
    "options": "XUSB_GAMEPAD_START",
    "ps": "XUSB_GAMEPAD_GUIDE",
}


class VirtualXboxPad:
    def __init__(self):
        try:
            import vgamepad as vg
        except Exception as exc:  # pragma: no cover
            raise VirtualPadError(
                "O pacote vgamepad nao esta instalado. Rode: pip install vgamepad"
            ) from exc
        self._vg = vg
        try:
            self._pad = vg.VX360Gamepad()
        except Exception as exc:
            raise VirtualPadError(
                "Nao foi possivel criar o controle virtual. Verifique se o driver ViGEmBus "
                "esta instalado e em execucao."
            ) from exc
        self._pressed: set[Any] = set()
        self._closed = False

    def _button(self, name: str):
        return getattr(self._vg.XUSB_BUTTON, name)

    def _set_trigger(self, side: str, value: int) -> None:
        value = max(0, min(255, int(value)))
        method = getattr(self._pad, f"{side}_trigger", None)
        if method is not None:
            method(value=value)
        else:
            getattr(self._pad, f"{side}_trigger_float")(value_float=value / 255.0)

    def neutral(self) -> None:
        if self._closed or self._pad is None:
            return
        try:
            self._pad.left_joystick_float(x_value_float=0.0, y_value_float=0.0)
            self._pad.right_joystick_float(x_value_float=0.0, y_value_float=0.0)
            self._set_trigger("left", 0)
            self._set_trigger("right", 0)
            for button in list(self._pressed):
                self._pad.release_button(button=button)
            self._pressed.clear()
            self._pad.update()
        except Exception:
            pass

    def update(self, left: dict[str, float], right: dict[str, float],
               triggers: dict[str, int], buttons: dict[str, bool],
               dpad: str | None) -> None:
        if self._closed or self._pad is None:
            return
        pad = self._pad
        pad.left_joystick_float(x_value_float=float(left["x"]), y_value_float=float(left["y"]))
        pad.right_joystick_float(x_value_float=float(right["x"]), y_value_float=float(right["y"]))
        self._set_trigger("left", triggers.get("l2", 0))
        self._set_trigger("right", triggers.get("r2", 0))

        desired: set[Any] = set()
        for source, target in BUTTON_MAP.items():
            if buttons.get(source):
                desired.add(self._button(target))
        if dpad:
            for direction, target in DPAD_BUTTONS.items():
                if direction in dpad:
                    desired.add(self._button(target))

        for button in list(self._pressed - desired):
            pad.release_button(button=button)
        for button in list(desired - self._pressed):
            pad.press_button(button=button)
        self._pressed = desired
        pad.update()

    def close(self) -> None:
        if self._closed:
            return
        self.neutral()
        self._closed = True
        self._pad = None
        gc.collect()
