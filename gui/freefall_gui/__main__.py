"""Freefall GUI. python -m freefall_gui [--demo | --brain URL | --start-brain] [options]

Ship only this folder. The brain (the original freefall) stays a separate install and is
reached over its WebSocket (protocol v1), or started for you with --start-brain."""

from __future__ import annotations

import argparse
import os
import shlex
import socket
import subprocess
import sys
import time

DEFAULT_URL = "ws://127.0.0.1:8765/v1/session"


def parse(argv: list[str] | None = None) -> argparse.Namespace:
    ap = argparse.ArgumentParser(prog="freefall_gui", description="Freefall GUI (PySide6 / PyQt6).")
    src = ap.add_mutually_exclusive_group()
    src.add_argument("--demo", action="store_true", help="offline sample data, no brain (default when no source is given)")
    src.add_argument("--brain", metavar="URL", nargs="?", const=DEFAULT_URL, help=f"connect to a running brain (default {DEFAULT_URL})")
    src.add_argument("--start-brain", action="store_true", help="launch the original freefall brain, then connect to it")
    ap.add_argument("--brain-cmd", default=None, help='command that starts the brain; {port} is replaced (default: python -m freefall serve --host 127.0.0.1 --port {port})')
    ap.add_argument("--port", type=int, default=8765, help="port for --start-brain")
    ap.add_argument("--mode", choices=["dry-run", "background", "drive", "guide"], default="dry-run")
    ap.add_argument("--qt", choices=["pyside6", "pyqt6"], help="Qt binding (same as FREEFALL_QT)")
    ap.add_argument("--dark", action="store_true", help="force the dark theme")
    ap.add_argument("--stress", action="store_true", help="run the stress harness and exit (see python -m freefall_gui.stress -h)")
    return ap.parse_args(argv)


def start_brain(cmd: str | None, port: int) -> subprocess.Popen:
    args = shlex.split((cmd or f'"{sys.executable}" -m freefall serve --host 127.0.0.1 --port {{port}}').replace("{port}", str(port)), posix=os.name != "nt")
    proc = subprocess.Popen(args)
    for _ in range(100):
        if proc.poll() is not None:
            raise SystemExit(f"brain exited with code {proc.returncode}")
        with socket.socket() as s:
            s.settimeout(0.2)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc
        time.sleep(0.2)
    proc.terminate()
    raise SystemExit("brain did not open its port in 20 s")


def main(argv: list[str] | None = None) -> int:
    a = parse(argv)
    if a.qt:
        os.environ["FREEFALL_QT"] = a.qt
    if a.stress:
        from .stress import main as stress_main

        return stress_main([])

    from . import model as M
    from .popover import Popover
    from .qt import make_app
    from .theme import th

    app = make_app()
    from .icon import app_icon

    app.setWindowIcon(app_icon())
    hints = app.styleHints()
    th.set_dark(a.dark or (hints.colorScheme().name == "Dark" if hasattr(hints, "colorScheme") else False))

    brain = None
    link = None
    if a.start_brain:
        brain = start_brain(a.brain_cmd, a.port)
        a.brain = f"ws://127.0.0.1:{a.port}/v1/session"
    if a.brain:
        from .link import BrainLink

        link = BrainLink(a.brain, a.mode, M.AppModel(status="connecting", recent=[], tasks=[]))
        w = Popover(link.model)
        from .qt import QTimer

        tick = QTimer()
        tick.setSingleShot(True)
        tick.setInterval(33)  # at most one rebuild per 33 ms
        tick.timeout.connect(lambda: w.set_model(link.model))
        link.changed.connect(lambda: None if tick.isActive() else tick.start())
        w._tick = tick
        w.ask.connect(link.ask)
        link.start()
    else:
        w = Popover(M.idle())
    w.show()
    try:
        return app.exec()
    finally:
        if link:
            link.close()
        if brain and brain.poll() is None:
            brain.terminate()  # only the brain this process started


sys.exit(main())
