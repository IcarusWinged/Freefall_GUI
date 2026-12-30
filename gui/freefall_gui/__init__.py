"""Freefall GUI for Windows, in PySide6 and PyQt6 (one code base).

A port of the macOS SwiftUI app in app/Sources/FreefallApp and
app/Sources/FreefallClient/UI: the menu-bar popover, settings, history,
the first-run disclosure, onboarding, the Drop companion and its overlay.
"""

from .qt import BINDING

__all__ = ["BINDING"]
__version__ = "0.5.0"
