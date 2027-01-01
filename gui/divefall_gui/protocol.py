"""Protocol v1 helpers with no Qt in them: envelopes, the session.create payload and a
reducer that folds brain events into an AppModel. Used by link.py and the stress harness."""

from __future__ import annotations

import itertools
import json
import time
from dataclasses import dataclass
from typing import Any

from . import model as M

DEFAULT_URL = "ws://127.0.0.1:8765/v1/session"
MODE_WIRE = {"Dry-run": "dry-run", "Background": "background", "Drive": "drive", "Guide": "guide"}
WIRE_MODE = {v: k for k, v in MODE_WIRE.items()}
ALL_MODES = ["dry-run", "background", "drive", "guide"]
CLIENT_NAME = "divefall-gui-python"

_ids = itertools.count(1)
_T0 = time.monotonic()


def now() -> float:
    return time.monotonic() - _T0


def envelope(type_: str, data: dict[str, Any] | None = None, session: str | None = None) -> str:
    return json.dumps({"type": type_, "id": f"g{next(_ids)}", "session": session, "ts": round(now(), 3), "data": data or {}})


def session_create(mode: str = "dry-run", confirmations: bool = True) -> dict[str, Any]:
    return {
        "client": CLIENT_NAME,
        "mode": mode,
        "modes": ALL_MODES,
        "platform": "windows",
        "capabilities": ["activity.log"],
        "confirmations": confirmations,
    }


@dataclass
class Effect:
    """Something the transport must do after an event (reply to the brain, ask the user)."""

    kind: str  # reply | confirm | drive
    type: str = ""
    data: dict[str, Any] | None = None
    id: str = ""
    summary: str = ""
    seconds: float = 0.0


class Reducer:
    """Folds brain -> client events into an AppModel. Pure: no threads, no Qt."""

    def __init__(self, model: M.AppModel | None = None):
        self.model = model or M.AppModel(status="connecting", recent=[], tasks=[])
        self.session: str | None = None
        self.tasks: dict[str, M.Task] = {}
        self.events = 0
        self.unknown = 0

    # -- helpers
    def _finish(self, key: str, state: str) -> None:
        task = self.tasks.pop(key, None)
        m = self.model
        if task is None:
            return
        task.status = "done" if state == "done" else "stopped"
        task.ago = "now"
        for s in task.steps:
            if s.status in ("active", "waiting", "todo"):
                s.status = "done" if state == "done" else "failed"
        if m.current is task:
            m.current = None
        m.recent = [task, *m.recent][:20]
        m.tasks = [task, *m.tasks][:200]
        if not self.tasks:
            m.activity = "idle"
        elif m.current is None:
            m.current = next(iter(self.tasks.values()))

    # -- the reducer
    def apply(self, type_: str, data: dict[str, Any], session: str | None = None) -> list[Effect]:
        self.events += 1
        m = self.model
        out: list[Effect] = []
        if type_ == "session.created":
            self.session = data.get("session") or session
            m.status = "connected"
            m.brain_note = None
            if data.get("provider"):
                m.provider = str(data["provider"])
            m.sending_text = "Nothing leaves this PC" if str(data.get("provider", "")).startswith(("fake", "local")) else f"Your whole screen goes to {m.provider}"
        elif type_ == "task.updated":
            key = str(data.get("task_id"))
            state = data.get("state", "active")
            title = str(data.get("title", ""))
            if state in ("done", "stopped"):
                if key not in self.tasks:
                    self.tasks[key] = M.Task(title, status="active", mode=m.mode)
                self.tasks[key].title = title or self.tasks[key].title
                self._finish(key, state)
            else:
                task = self.tasks.get(key)
                if task is None:
                    task = self.tasks[key] = M.Task(title, status="active" if state == "active" else "queued", mode=m.mode)
                    task.steps.append(M.Step(title or "Working", "active" if state == "active" else "todo"))
                task.title = title or task.title
                if state == "active":
                    m.current = task
                    m.activity = "working"
        elif type_ in ("say", "say.partial"):
            text = str(data.get("text", ""))
            if type_ == "say.partial" and m.answer and not m.answer_is_problem:
                m.answer += text
            else:
                m.answer, m.answer_is_problem = text, False
        elif type_ == "error":
            m.answer, m.answer_is_problem = str(data.get("message", "Something went wrong")), True
        elif type_ == "model.call":
            m.provider = str(data.get("provider") or m.provider)
            m.model = str(data.get("model") or m.model)
        elif type_ == "live.state":
            m.live = bool(data.get("on"))
            m.activity = "listening" if m.live else ("idle" if not self.tasks else m.activity)
        elif type_ == "live.transcript":
            m.live_detail = str(data.get("text", m.live_detail))[:120]
        elif type_ == "confirm.request":
            m.activity = "waiting"
            m.countdown = int(data.get("countdown_s", 3))
            if m.current and m.current.steps:
                m.current.steps[-1].text = str(data.get("summary", ""))
                m.current.steps[-1].status = "waiting"
            out.append(Effect("confirm", id=str(data.get("confirm_id", "")), summary=str(data.get("summary", "")), seconds=float(data.get("countdown_s", 0))))
        elif type_ == "drive.request":
            out.append(Effect("drive", id=str(data.get("request_id", "")), summary=str(data.get("summary", data.get("reason", "")))))
        elif type_ == "computer.commands":
            # A GUI-only client has no hands. It never acts; it tells the brain so.
            for c in data.get("cmds", []):
                cid = str(c.get("cmd_id", ""))
                if cid:
                    out.append(Effect("reply", "computer.command.results", {"results": [{"cmd_id": cid, "ok": False, "at": round(now(), 3), "error": "bad_command"}]}))
        elif type_ in ("computer.label.updated", "computer.safety.started", "computer.safety.finished", "clock.report", "ink.draw", "drive.answered", "drive.task", "live.activity", "ax.query"):
            pass
        else:
            self.unknown += 1
        return out

    def disconnected(self, note: str) -> None:
        self.model.status = "unreachable"
        self.model.brain_note = note
        self.model.activity = "idle"
