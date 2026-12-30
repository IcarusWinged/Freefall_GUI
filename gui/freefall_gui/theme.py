"""Design tokens: a port of Theme.swift (Theme.Palette, Typography, Radius) and
OnboardingStyle.swift (the OB palette). Colours are (light, dark, light alpha,
dark alpha). Call set_dark() before building any window."""

from __future__ import annotations

from .qt import QColor


def qcolor(hex_value: int, alpha: float = 1.0) -> QColor:
    c = QColor((hex_value >> 16) & 0xFF, (hex_value >> 8) & 0xFF, hex_value & 0xFF)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


def with_alpha(color: QColor, alpha: float) -> QColor:
    c = QColor(color)
    c.setAlphaF(max(0.0, min(1.0, alpha)))
    return c


# name: (light, dark, light alpha, dark alpha)
_TOKENS: dict[str, tuple[int, int, float, float]] = {
    # brand
    "canopy": (0xFF6233, 0xFF7246, 1, 1),
    "canopy_hi": (0xFF8F61, 0xFF9C73, 1, 1),
    "canopy_deep": (0xE34A1C, 0xF0582B, 1, 1),
    "canopy_soft": (0xFF6233, 0xFF7246, 0.12, 0.16),
    "sky": (0x5E9BFF, 0x7EAFFF, 1, 1),
    "hold": (0xF2A600, 0xFFBB2E, 1, 1),
    "hold_deep": (0xD48A00, 0xE8A010, 1, 1),
    "cutaway": (0xE3365A, 0xFF5577, 1, 1),
    "cutaway_ink": (0xC8264A, 0xFF5577, 1, 1),
    "hold_ink": (0x9A5B00, 0xFFBB2E, 1, 1),
    "landed": (0x1FA971, 0x38C98B, 1, 1),
    # text and surfaces
    "ink": (0x15171C, 0xF3F4F7, 1, 1),
    "ink2": (0x5A606C, 0xA4A9B5, 1, 1),
    "ink3": (0x686E79, 0x939AA7, 1, 1),
    "hairline": (0x15171C, 0xFFFFFF, 0.10, 0.09),
    "hairline_strong": (0x15171C, 0xFFFFFF, 0.16, 0.16),
    "surface": (0xFFFFFF, 0x1D1F26, 1, 1),
    "surface_sunken": (0xF2F3F5, 0x15171C, 1, 1),
    "sidebar": (0xEBECEF, 0x12141A, 1, 1),
    "material_tint": (0xFFFFFF, 0x1E2028, 0.94, 0.94),
    "stratos": (0x0E1222, 0x0E1222, 1, 1),
    # onboarding (OB)
    "ob_ink": (0x15171C, 0xF3F4F7, 1, 1),
    "ob_ink2": (0x50555F, 0xB4B9C4, 1, 1),
    "ob_surface": (0xFFFFFF, 0x17191F, 1, 1),
    "ob_card": (0xF6F7F9, 0x22252D, 1, 1),
    "ob_card_on": (0xFFF3EE, 0x3A2620, 1, 1),
    "ob_action": (0xC93C12, 0xC93C12, 1, 1),
    "ob_action_text": (0xFFFFFF, 0xFFFFFF, 1, 1),
    "ob_accent_text": (0xB33A10, 0xFF9A78, 1, 1),
    "ob_ok": (0x137A50, 0x4FD39A, 1, 1),
    "ob_line": (0xD5D8DE, 0x3A3E48, 1, 1),
}

SKY_LIGHT = [0xA9C6F2, 0xD3DCEF, 0xF8D9C2, 0xF6BE9E]
SKY_DARK = [0x121A33, 0x1E2747, 0x3B2E4A, 0x5A3542]
ALTITUDE = [0x8DB3EC, 0xC9D3EA, 0xF6C9A8, 0xF4A27C]


class _Theme:
    """Colours that follow the scheme. `th.canopy`, `th.ink2`, ..."""

    def __init__(self) -> None:
        self.dark = False

    def set_dark(self, value: bool) -> None:
        self.dark = bool(value)

    @property
    def scheme(self) -> str:
        return "dark" if self.dark else "light"

    def __getattr__(self, name: str) -> QColor:
        spec = _TOKENS.get(name)
        if spec is None:
            raise AttributeError(name)
        light, dark, la, da = spec
        return qcolor(dark if self.dark else light, da if self.dark else la)

    def sky_stops(self) -> list[int]:
        return SKY_DARK if self.dark else SKY_LIGHT


th = _Theme()

# radii and spacing (Theme.Radius, Theme.Space)
R_BUBBLE = 14
R_POPOVER = 14
R_WINDOW = 12
R_CARD = 10
R_FIELD = 8
R_BUTTON = 7
R_SEGMENT = 7
R_KEYCAP = 8

# type scale in pixels (SwiftUI points at 1x)
T_DISPLAY = 26
T_TITLE = 15
T_HEADLINE = 13
T_BODY = 13
T_BUBBLE = 13.5
T_LABEL = 12
T_CALLOUT = 12
T_CAPTION = 11
T_MONO = 11

SANS = ["Segoe UI", "Segoe UI Variable", "Inter", "Noto Sans", "Helvetica Neue", "Arial"]
MONO = ["Cascadia Mono", "Consolas", "DejaVu Sans Mono", "Courier New"]
