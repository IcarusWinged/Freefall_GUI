"""Divefall GUI for Freefall, Windows, PySide6 and PyQt6 (one code base).

Only the GUI layer ships. It talks to the original Freefall brain over protocol v1
(see link.py, protocol.py). Command line: `divefall connect`, see cli.py."""

__version__ = "0.5.0"


def __getattr__(name: str):  # BINDING is lazy so `divefall check` needs no Qt installed
    if name == "BINDING":
        from .qt import BINDING

        return BINDING
    raise AttributeError(name)
