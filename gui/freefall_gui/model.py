"""Sample state for the GUI.

The macOS app keeps this in AppState.swift and talks to the brain over the
protocol in protocol/. This module holds the same shapes as plain dataclasses
and a few ready-made states, so every window can be shown and screenshotted
without a brain running. A real connection plugs in by filling AppModel.
"""

from __future__ import annotations

from dataclasses import dataclass, field

MODES = ["Dry-run", "Background", "Drive", "Guide"]
MODE_NOTES = {
    "Dry-run": "Shows what it would do. Nothing is clicked.",
    "Background": "Acts in your apps while you keep working. Your pointer stays put.",
    "Drive": "Uses your real mouse and keyboard. Move to take over.",
    "Guide": "Explains, points and draws. You do the clicking; it never acts.",
}
CLOCKS = ["See", "Send", "Think", "Act", "App", "Check"]

TALK_KEYS = "Ctrl+Space"


@dataclass
class Step:
    text: str
    status: str = "done"  # done | active | waiting | todo | failed
    ms: float = 0.0
    line: str = ""
    ok: bool = True
    clocks: tuple = (0, 0, 0, 0, 0, 0)  # see, send, think, act, app, check (ms)
    waited_ms: float = 0.0


@dataclass
class Task:
    title: str
    steps: list[Step] = field(default_factory=list)
    status: str = "done"  # done | failed | stopped | active
    mode: str = "Background"
    duration: float = 0.0
    ago: str = "2 m"
    day: str = "Today"
    time: str = "10:42"
    notes: list[str] = field(default_factory=list)


@dataclass
class AppModel:
    status: str = "connected"  # off | connecting | unreachable | connected
    activity: str = "idle"  # idle | listening | thinking | working | waiting | paused
    mode: str = "Background"
    drive_allowed: bool = False
    live: bool = False
    live_detail: str = "Listening and watching"
    draft: str = ""
    talk: str = TALK_KEYS
    open_shortcut: str | None = "Ctrl+Alt+F"
    provider: str = "OpenAI"
    model: str = "gpt-6.1-terra"
    sending_text: str = "Your whole screen goes to OpenAI"
    whole_screen: bool = True
    brain_note: str | None = None
    model_offer: tuple[str, str] | None = None  # (note, button title)
    first_task: bool = False
    update_note: str | None = None
    shortcut_note: str | None = None
    answer: str | None = None
    answer_is_problem: bool = False
    current: Task | None = None
    countdown: int = 3
    recent: list[Task] = field(default_factory=list)
    tasks: list[Task] = field(default_factory=list)


def _steps(*items) -> list[Step]:
    return [Step(*i) if isinstance(i, tuple) else i for i in items]


def sample_recent() -> list[Task]:
    return [
        Task("Open Calculator", status="done", duration=1.4, ago="2 m"),
        Task("Search the directory for Jev", status="done", duration=6.8, ago="14 m"),
        Task("Reply to Bob's kickoff email", status="stopped", duration=22.0, ago="1 h"),
        Task("Move setup-notes.txt to Documents", status="failed", duration=9.1, ago="Tue"),
    ]


def sample_tasks() -> list[Task]:
    def clocks(think, act, app=120, check=90):
        return (60, 40, think, act, app, check)

    search = Task(
        "Search the directory for Jev",
        status="done",
        mode="Background",
        duration=6.8,
        day="Today",
        time="10:31",
        steps=[
            Step("Clicked the search field", "done", 1480, "click 412 188", True, clocks(900, 160), 0),
            Step("Typed text", "done", 1210, "type [typed 3 chars]", True, clocks(700, 140), 0),
            Step("Pressed Search", "done", 3160, "press \"Search\"", True, clocks(1500, 260), 1100),
            Step("Checked the result", "done", 880, "done", True, (60, 40, 500, 0, 100, 180), 0),
        ],
    )
    reply = Task(
        "Reply to Bob's kickoff email",
        status="stopped",
        mode="Drive",
        duration=22.0,
        day="Today",
        time="09:58",
        notes=["Stopped with Esc twice before sending."],
        steps=[
            Step("Opened Mail", "done", 2100, "open Mail", True, clocks(1200, 400)),
            Step("Selected the message", "done", 1800, "press \"Kickoff\"", True, clocks(900, 380)),
            Step("Asked before sending", "failed", 5000, "press \"Send\"", False, clocks(800, 300, 40, 40), 3800),
        ],
    )
    calc = Task(
        "Open Calculator",
        status="done",
        mode="Dry-run",
        duration=1.4,
        day="Yesterday",
        time="17:12",
        steps=[Step("Opened Calculator", "done", 1400, "open Calculator", True, (20, 10, 0, 300, 900, 170))],
    )
    move = Task(
        "Move setup-notes.txt to Documents",
        status="failed",
        mode="Background",
        duration=9.1,
        day="Earlier",
        time="Tue 14:05",
        steps=[
            Step("Opened Explorer", "done", 2200, "open Explorer", True, clocks(1300, 350)),
            Step("Could not find the file", "failed", 6900, "press \"setup-notes.txt\"", False, clocks(4800, 800)),
        ],
    )
    return [search, reply, calc, move]


def idle() -> AppModel:
    return AppModel(recent=sample_recent(), tasks=sample_tasks())


def first_run() -> AppModel:
    m = idle()
    m.first_task = True
    m.recent = []
    return m


def working() -> AppModel:
    m = idle()
    m.activity = "working"
    m.current = Task(
        "Search the directory for Jev",
        status="active",
        duration=4.0,
        steps=[
            Step("Clicked the search field", "done", 1480),
            Step("Typed text", "done", 1210),
            Step("Pressing Search", "active", 0),
            Step("Check the result", "todo", 0),
        ],
    )
    return m


def waiting() -> AppModel:
    m = working()
    m.activity = "waiting"
    m.current.steps[2] = Step("Send the email to Bob?", "waiting", 0)
    m.current.title = "Reply to Bob's kickoff email"
    return m


def answered() -> AppModel:
    m = idle()
    m.answer = "Found one result: Jev Lindqvist, Platform team. His desk is on floor 3."
    return m


def problem() -> AppModel:
    m = idle()
    m.answer = "Not started: Screen capture is off for Freefall. Turn it on, then try again."
    m.answer_is_problem = True
    return m


def offer() -> AppModel:
    m = idle()
    m.provider, m.model = "Demo", "scripted"
    m.model_offer = (
        "The Demo model only shows a plan. Pick a model that can do real work.",
        "Use GPT-6.1 Terra",
    )
    m.sending_text = "Nothing leaves this PC"
    m.whole_screen = False
    return m


def unreachable() -> AppModel:
    m = idle()
    m.status = "unreachable"
    m.brain_note = "Freefall could not reach its brain at ws://127.0.0.1:8765. Starting it again may fix this."
    return m


def listening() -> AppModel:
    m = idle()
    m.activity = "listening"
    m.live = True
    m.update_note = "Freefall 0.5.1 is out."
    return m
