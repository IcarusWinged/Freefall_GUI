"""divefall: the command line. Connect the Divefall GUI to the original Freefall brain.

    divefall connect               open the GUI on the brain at ws://127.0.0.1:8765
    divefall connect 9000          a port, host:port or full ws:// URL also work
    divefall start                 start `freefall serve` for you, then connect
    divefall check [URL]           no GUI: open a session, print the brain's hello, exit 0/1
    divefall check --ask "open calculator"    same, and wait for the brain's answer
    divefall demo                  the GUI with sample data, no brain
    divefall stress                stress harness against an in-process fake brain

Only this package ships. The brain (the original freefall) is a separate install."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import shlex
import socket
import subprocess
import sys
import time

DEFAULT_URL = "ws://127.0.0.1:8765/v1/session"
MODES = ["dry-run", "background", "drive", "guide"]


def normalize_url(target: str | None) -> str:
    """8765 | host:8765 | ws://host:8765 | full URL  ->  ws://host:port/v1/session"""
    if not target:
        return DEFAULT_URL
    t = target.strip()
    if t.isdigit():
        t = f"127.0.0.1:{t}"
    if "://" not in t:
        t = "ws://" + t
    if t.startswith("http"):
        t = "ws" + t[4:]
    rest = t.split("://", 1)[1]
    if "/" not in rest:
        t += "/v1/session"
    return t


# ---------------------------------------------------------------- parser
def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(prog="divefall", description="Divefall GUI for Freefall (PySide6 / PyQt6).")
    sub = ap.add_subparsers(dest="cmd", metavar="command")

    def gui_flags(p: argparse.ArgumentParser) -> None:
        p.add_argument("--mode", choices=MODES, default="dry-run", help="session mode (default dry-run: nothing is clicked)")
        p.add_argument("--qt", choices=["pyside6", "pyqt6"], help="Qt binding (same as DIVEFALL_QT)")
        p.add_argument("--dark", action="store_true", help="force the dark theme")
        p.add_argument("--no-buddy", action="store_true", help="do not show the floating buddy")
        p.add_argument("--hands", metavar="CMD", help="the Freefall client that runs requests (default freefall-windows, or freefall-linux)")
        p.add_argument("--private", metavar="APP", help="bind requests to one app (needed for --mode background)")
        p.add_argument("--accept-hosted", action="store_true", help="accept, once, that the screen goes to the brain's hosted model (passes --yes to the client)")

    c = sub.add_parser("connect", help="open the GUI on a running Freefall brain")
    c.add_argument("target", nargs="?", help="port, host:port or ws:// URL (default 8765)")
    gui_flags(c)

    s = sub.add_parser("start", help="start the Freefall brain (freefall serve), then connect")
    s.add_argument("--port", type=int, default=8765)
    s.add_argument("--brain-cmd", help="command that starts the brain; {port} is replaced (default: python -m freefall serve --host 127.0.0.1 --port {port})")
    gui_flags(s)

    k = sub.add_parser("check", help="no GUI: connect, print the brain's hello, exit 0 (ok) or 1")
    k.add_argument("target", nargs="?")
    k.add_argument("--mode", choices=MODES, default="dry-run")
    k.add_argument("--ask", metavar="TEXT", help="also send this request and wait for the answer")
    k.add_argument("--timeout", type=float, default=20)

    d = sub.add_parser("demo", help="the GUI with sample data, no brain")
    gui_flags(d)

    t = sub.add_parser("stress", help="stress harness (fake brain, or --brain URL)")
    t.add_argument("--events", type=int, default=20000)
    t.add_argument("--timeout", type=float, default=120)
    t.add_argument("--brain", metavar="URL")
    t.add_argument("--out", metavar="FILE")
    t.add_argument("--qt", choices=["pyside6", "pyqt6"])
    return ap


# ---------------------------------------------------------------- brain process
def start_brain(cmd: str | None, port: int) -> subprocess.Popen:
    line = (cmd or f'"{sys.executable}" -m freefall serve --host 127.0.0.1 --port {{port}}').replace("{port}", str(port))
    proc = subprocess.Popen(shlex.split(line, posix=os.name != "nt"))
    for _ in range(100):
        if proc.poll() is not None:
            raise SystemExit(f"divefall: the brain exited with code {proc.returncode}. Is freefall installed? (pip install freefall)")
        with socket.socket() as s:
            s.settimeout(0.2)
            if s.connect_ex(("127.0.0.1", port)) == 0:
                return proc
        time.sleep(0.2)
    proc.terminate()
    raise SystemExit("divefall: the brain did not open its port within 20 s")


# ---------------------------------------------------------------- check (no Qt)
async def _check(url: str, mode: str, ask: str | None, timeout: float) -> dict:
    from websockets.asyncio.client import connect

    from .protocol import Reducer, envelope, session_create

    red = Reducer()
    out: dict = {"url": url, "ok": False}
    t0 = time.perf_counter()
    try:
        async with connect(url, max_size=None, open_timeout=min(timeout, 10)) as ws:
            await ws.send(envelope("session.create", session_create(mode), None))
            asked = False
            end = time.perf_counter() + timeout
            while time.perf_counter() < end:
                try:
                    msg = await asyncio.wait_for(ws.recv(), timeout=max(0.1, end - time.perf_counter()))
                except asyncio.TimeoutError:
                    break
                if not isinstance(msg, str):
                    continue
                env = json.loads(msg)
                type_, data = env["type"], env.get("data") or {}
                for fx in red.apply(type_, data, env.get("session")):
                    if fx.kind == "reply":
                        await ws.send(envelope(fx.type, fx.data, red.session))
                    elif fx.kind == "confirm":
                        await ws.send(envelope("confirm.reply", {"confirm_id": fx.id, "approved": False}, red.session))
                if type_ == "session.created":
                    out.update(ok=True, session=data.get("session"), brain=data.get("brain"), provider=data.get("provider"), decider=data.get("decider"), connect_ms=round((time.perf_counter() - t0) * 1000))
                    if data.get("missing_key_env"):
                        out["missing_key_env"] = data["missing_key_env"]
                    if not ask:
                        return out
                    await ws.send(envelope("input.text.append", {"text": ask}, red.session))
                    asked = True
                elif type_ == "error":
                    out.update(error=data.get("message"), code=data.get("code"))
                    if not asked:
                        out["ok"] = False
                        return out
                elif asked and type_ == "task.updated" and data.get("state") in ("done", "stopped"):
                    out["answer"] = red.model.answer
                    out["task"] = data.get("title")
                    return out
                elif asked and type_ == "say":
                    out["answer"] = data.get("text")
            if ask:
                out["answer"] = red.model.answer
                out["ok"] = out["ok"] and out.get("answer") is not None
                out.setdefault("error", "timed out waiting for the answer")
            else:
                out["error"] = "timed out waiting for session.created"
    except Exception as e:  # noqa: BLE001 - report every connection failure the same way
        out["error"] = f"{type(e).__name__}: {e}"
    return out


# ---------------------------------------------------------------- GUI
def run_gui(a: argparse.Namespace, url: str | None, brain: subprocess.Popen | None = None) -> int:
    if getattr(a, "qt", None):
        os.environ["DIVEFALL_QT"] = a.qt
    from . import model as M
    from .icon import app_icon
    from .popover import Popover
    from .qt import QTimer, make_app
    from .theme import th

    app = make_app()
    app.setWindowIcon(app_icon())
    hints = app.styleHints()
    th.set_dark(a.dark or (hints.colorScheme().name == "Dark" if hasattr(hints, "colorScheme") else False))
    from . import hands as H
    from .ask_bubble import AskBubble

    link = None
    buddy = None
    if url:
        from .link import BrainLink

        link = BrainLink(url, a.mode, M.AppModel(status="connecting", recent=[], tasks=[]))
        model = link.model
    else:
        model = M.idle()
    w = Popover(model)
    tick = QTimer()
    tick.setSingleShot(True)
    tick.setInterval(33)  # at most one rebuild per 33 ms

    def refresh() -> None:
        w.set_model(model)
        if buddy:
            buddy.set_model(model)

    tick.timeout.connect(refresh)

    def changed() -> None:
        if not tick.isActive():
            tick.start()

    hands = H.Hands(getattr(a, "hands", None), url or "", a.mode, getattr(a, "private", None), getattr(a, "accept_hosted", False)) if url else None
    bubble = AskBubble()

    def on_ask(text: str) -> None:
        if hands is not None and hands.available():
            if hands.run(text):
                H.begin(model, text)
            else:
                return
        elif url is None:  # demo: a pretend run so the colours can be seen
            H.begin(model, text)
            QTimer.singleShot(1800, lambda: (setattr(model, "activity", "waiting"), changed()))
            QTimer.singleShot(3600, lambda: (H.end(model, 0, ""), setattr(model, "answer", "Demo: nothing was sent anywhere."), changed()))
        else:
            link.ask(text)  # no client on this PC: the brain plans, nothing acts
        changed()

    if hands is not None:
        hands.line.connect(lambda ln: (print("hands:", ln, flush=True), H.progress(model, ln), changed()))
        hands.finished.connect(lambda code, last: (H.end(model, code, last), changed()))
        if not hands.available():
            print(f"divefall: {hands.cmd[0]} not found; requests will only be planned by the brain (pass --hands PATH)", flush=True)
    bubble.submitted.connect(on_ask)
    w.ask.connect(on_ask)
    if link:
        link.changed.connect(changed)
    if not a.no_buddy:
        from .buddy_window import BuddyWindow

        buddy = BuddyWindow(model)
        buddy.clicked.connect(bubble.popup)
    w._tick, w._bubble, w._hands = tick, bubble, hands
    if link:
        link.start()
    w.show()
    if buddy:
        buddy.show()
    try:
        return app.exec()
    finally:
        if hands is not None:
            hands.stop()
        if link:
            link.close()
        if brain and brain.poll() is None:
            brain.terminate()  # only the brain this process started


# ---------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> int:
    ap = build_parser()
    a = ap.parse_args(argv)
    if a.cmd is None:
        ap.print_help()
        return 2
    if a.cmd == "check":
        res = asyncio.run(_check(normalize_url(a.target), a.mode, a.ask, a.timeout))
        print(json.dumps(res, indent=2))
        return 0 if res["ok"] else 1
    if a.cmd == "stress":
        if a.qt:
            os.environ["DIVEFALL_QT"] = a.qt
        from .stress import main as stress_main

        args = ["--events", str(a.events), "--timeout", str(a.timeout)]
        if a.brain:
            args += ["--brain", normalize_url(a.brain)]
        if a.out:
            args += ["--out", a.out]
        return stress_main(args)
    if a.cmd == "demo":
        return run_gui(a, None)
    if a.cmd == "connect":
        return run_gui(a, normalize_url(a.target))
    if a.cmd == "start":
        brain = start_brain(a.brain_cmd, a.port)
        return run_gui(a, f"ws://127.0.0.1:{a.port}/v1/session", brain)
    return 2


if __name__ == "__main__":
    sys.exit(main())
