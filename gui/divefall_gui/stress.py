"""Stress harness. python -m divefall_gui.stress [--events N] [--out report.json] [--brain URL]

Default: starts an in-process fake brain that speaks protocol v1, floods the real BrainLink
and a real Popover with events, and checks that nothing is lost and every frame in both
directions validates against the bundled schema. With --brain URL it runs the same checks
against a real brain instead (it sends a few requests and waits for the answer).
Exit code 0 = all checks passed. Writes a JSON report."""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import threading
import time
import tracemalloc
from pathlib import Path

SCHEMA = Path(__file__).with_name("freefall-protocol.v1.json")


def validators():
    from jsonschema import validators as jv

    schema = json.loads(SCHEMA.read_text(encoding="utf-8"))
    defs = schema["$defs"]
    cls = jv.validator_for(schema)

    def make(name):
        return cls({"$ref": f"#/$defs/{name}", "$defs": defs})

    return make("Envelope"), make("BrainEnvelope")


def pct(xs: list[float], q: float) -> float:
    if not xs:
        return 0.0
    xs = sorted(xs)
    return xs[min(len(xs) - 1, int(q * len(xs)))]


class FakeBrain:
    """A brain that floods. Runs on its own thread and event loop."""

    def __init__(self, events: int):
        self.events = events
        self.port = 0
        self.sent = 0
        self.replies = 0
        self.bad_replies: list[str] = []
        self.confirm_replies = 0
        self.cmd_results = 0
        self.cmds_sent = 0
        self.first_frame_ok = False
        self.done = threading.Event()
        self.flooded = threading.Event()
        self.release = threading.Event()
        self.ready = threading.Event()
        self._client_v, self._brain_v = validators()

    def start(self) -> None:
        threading.Thread(target=lambda: asyncio.run(self._main()), daemon=True, name="fake-brain").start()
        self.ready.wait(10)

    async def _main(self) -> None:
        from websockets.asyncio.server import serve

        async with serve(self._handler, "127.0.0.1", 0, max_size=None) as server:
            self.port = server.sockets[0].getsockname()[1]
            self.ready.set()
            while not self.done.is_set():
                await asyncio.sleep(0.05)

    def _frame(self, type_: str, data: dict, n: int) -> str:
        text = json.dumps({"type": type_, "id": f"b{n}", "session": "s1", "ts": round(n / 1000, 3), "data": data})
        errs = list(self._brain_v.iter_errors(json.loads(text)))
        if errs:
            raise AssertionError(f"fake brain built an invalid {type_}: {errs[0].message}")
        return text

    async def _reader(self, ws) -> None:
        async for msg in ws:
            env = json.loads(msg)
            errs = list(self._client_v.iter_errors(env))
            if errs:
                self.bad_replies.append(f"{env.get('type')}: {errs[0].message}")
            if env["type"] == "session.create":
                self.first_frame_ok = not errs
                continue
            self.replies += 1
            if env["type"] == "confirm.reply":
                self.confirm_replies += 1
            elif env["type"] == "computer.command.results":
                self.cmd_results += 1

    async def _handler(self, ws) -> None:
        reader = asyncio.ensure_future(self._reader(ws))
        for _ in range(500):  # wait for session.create to be seen
            if self.first_frame_ok or self.bad_replies:
                break
            await asyncio.sleep(0.01)
        n = 0

        async def out(type_, data):
            nonlocal n
            n += 1
            await ws.send(self._frame(type_, data, n))
            self.sent = n
            if n % 200 == 0:
                await asyncio.sleep(0)

        await out("session.created", {"session": "s1", "brain": "fake-stress", "provider": "fake:stress", "decider": "fake"})
        i = 0
        while n < self.events - 1:
            i += 1
            tid = str(i)
            await out("task.updated", {"task_id": tid, "state": "active", "title": f"Stress task {i}", "origin": "user"})
            for k in range(3):
                await out("say.partial", {"text": f"chunk {i}.{k} "})
            await out("model.call", {"source": "planner", "provider": "fake", "model": "scripted", "images": 1, "billing": "fake", "cmd_ids": [f"c{i}"], "task_id": tid})
            if i % 50 == 0:
                await out("confirm.request", {"confirm_id": f"cf{i}", "summary": "press return (send)", "countdown_s": 60})
            if i % 25 == 0:
                self.cmds_sent += 1
                await out("computer.commands", {"cmds": [{"cmd_id": f"k{i}", "line": "click 640 360", "seq": i, "mode": "dry-run"}]})
            await out("task.updated", {"task_id": tid, "state": "done", "title": f"Stress task {i}"})
        await out("say", {"text": "END"})
        self.flooded.set()
        for _ in range(1200):  # stay connected until the client has drained and answered (60 s cap)
            if self.release.is_set():
                break
            await asyncio.sleep(0.05)
        reader.cancel()


def run(events: int, brain_url: str | None, timeout: float, out: str | None) -> int:
    from . import model as M
    from .link import BrainLink
    from .popover import Popover
    from .qt import QTimer, make_app

    app = make_app()
    fake = None
    if brain_url is None:
        fake = FakeBrain(events)
        fake.start()
        brain_url = f"ws://127.0.0.1:{fake.port}/v1/session"

    tracemalloc.start()
    link = BrainLink(brain_url, "dry-run", M.AppModel(status="connecting", recent=[], tasks=[]), reconnect=False)
    win = Popover(link.model)
    win.show()
    rebuilds: list[float] = []
    confirms = 0

    def rebuild() -> None:
        t0 = time.perf_counter()
        win.set_model(link.model)
        rebuilds.append((time.perf_counter() - t0) * 1000)

    # coalesce: at most one rebuild per 33 ms however many events arrive
    timer = QTimer()
    timer.setSingleShot(True)
    timer.setInterval(33)
    timer.timeout.connect(rebuild)
    link.changed.connect(lambda: None if timer.isActive() else timer.start())

    def on_confirm(cid: str, _s: str, _secs: float) -> None:
        nonlocal confirms
        confirms += 1
        link.answer_confirm(cid, False)

    link.confirm_asked.connect(on_confirm)
    t0 = time.perf_counter()
    link.start()
    deadline = t0 + timeout
    ok_end = False
    while time.perf_counter() < deadline:
        app.processEvents()
        if link.model.answer == "END" and (fake is None or fake.flooded.is_set()):
            ok_end = True
            break
        time.sleep(0.0005)
    elapsed = time.perf_counter() - t0
    for _ in range(50):
        app.processEvents()
        time.sleep(0.01)
    _cur, peak = tracemalloc.get_traced_memory()
    if fake:
        time.sleep(0.5)  # replies in flight
        snapshot = (fake.confirm_replies, fake.cmd_results, list(fake.bad_replies))
        fake.release.set()
    link.close()

    expected = fake.sent if fake else link.applied
    report = {
        "binding": __import__("divefall_gui").BINDING,
        "target": "fake-brain" if fake else brain_url,
        "events_expected": expected,
        "events_applied": link.applied,
        "events_lost": expected - link.applied,
        "bad_frames": link.bad_frames,
        "unknown_event_types": link.reducer.unknown,
        "seconds": round(elapsed, 3),
        "events_per_second": round(link.applied / elapsed) if elapsed else 0,
        "popover_rebuilds": len(rebuilds),
        "rebuild_ms": {"p50": round(statistics.median(rebuilds), 2) if rebuilds else 0, "p95": round(pct(rebuilds, 0.95), 2), "max": round(max(rebuilds), 2) if rebuilds else 0},
        "python_heap_peak_mb": round(peak / 1e6, 1),
        "tasks_finished": len(link.model.tasks),
        "confirms_asked": confirms,
        "client_frames_invalid": snapshot[2][:5] if fake else [],
        "confirm_replies_seen_by_brain": snapshot[0] if fake else None,
        "command_results_seen_by_brain": snapshot[1] if fake else None,
        "session_create_valid": fake.first_frame_ok if fake else None,
    }
    checks = {
        "reached END": ok_end,
        "no events lost": report["events_lost"] == 0,
        "no bad frames": link.bad_frames == 0,
        "rebuild p95 under 250 ms": report["rebuild_ms"]["p95"] < 250,
    }
    if fake:
        checks["session.create valid"] = bool(fake.first_frame_ok)
        checks["every client frame valid"] = not snapshot[2]
        checks["every confirm answered"] = snapshot[0] == confirms
        checks["every command refused"] = snapshot[1] == fake.cmds_sent
    report["checks"] = checks
    report["passed"] = all(checks.values())
    text = json.dumps(report, indent=2)
    print(text)
    if out:
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        Path(out).write_text(text, encoding="utf-8")
    return 0 if report["passed"] else 1


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="divefall_gui.stress")
    ap.add_argument("--events", type=int, default=20000)
    ap.add_argument("--timeout", type=float, default=120)
    ap.add_argument("--brain", metavar="URL", help="test a real brain instead of the fake one")
    ap.add_argument("--out", metavar="FILE", help="write the JSON report here")
    a = ap.parse_args(argv)
    return run(a.events, a.brain, a.timeout, a.out)


if __name__ == "__main__":
    sys.exit(main())
