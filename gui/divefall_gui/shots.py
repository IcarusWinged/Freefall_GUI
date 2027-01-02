"""Render every window to a PNG (used by CI). python -m divefall_gui.shots OUT_DIR"""

from __future__ import annotations

import sys
from pathlib import Path

from . import model as M
from .qt import BINDING, make_app
from .theme import th


def scenes():
    from .history import History
    from .onboarding import Onboarding
    from .overlay import BuddySheet, OverlayScene
    from .popover import Popover
    from .settings import PANES, Settings

    out = {
        "popover-idle": lambda: Popover(M.idle()),
        "popover-first-run": lambda: Popover(M.first_run()),
        "popover-working": lambda: Popover(M.working()),
        "popover-waiting": lambda: Popover(M.waiting()),
        "popover-answer": lambda: Popover(M.answered()),
        "popover-problem": lambda: Popover(M.problem()),
        "popover-model-offer": lambda: Popover(M.offer()),
        "popover-unreachable": lambda: Popover(M.unreachable()),
        "popover-listening": lambda: Popover(M.listening()),
        "history": lambda: History(M.idle(), 0),
        "overlay-working": lambda: OverlayScene("working", bubble=True),
        "overlay-confirm": lambda: OverlayScene("waiting", confirm=True),
        "buddy-states": lambda: BuddySheet(),
        "buddy-window": lambda: __import__("divefall_gui.buddy_window_sheet", fromlist=["X"]).BuddyWindowSheet(),
        "ask-bubble": lambda: __import__("divefall_gui.ask_bubble", fromlist=["AskBubble"]).AskBubble(),
        "icon": lambda: __import__("divefall_gui.icon", fromlist=["IconSheet"]).IconSheet(),
        "cursor": lambda: __import__("divefall_gui.cursor", fromlist=["CursorSheet"]).CursorSheet(),
    }
    for name, *_ in PANES:
        out[f"settings-{name.lower()}"] = lambda n=name: Settings(M.idle(), n)
    for i, n in enumerate(["agent", "share", "permissions", "voice", "practice"]):
        art = {"phase": "pressSearch"} if i == 4 else {}
        out[f"onboarding-{i + 1}-{n}"] = lambda i=i, art=art: Onboarding(M.idle(), i, **art)
    return out


def main(argv: list[str]) -> int:
    out = Path(argv[1] if len(argv) > 1 else "shots")
    out.mkdir(parents=True, exist_ok=True)
    app = make_app([sys.argv[0]])
    failed = 0
    for dark in (False, True):
        th.set_dark(dark)
        for name, make in scenes().items():
            try:
                w = make()
                w.show()
                app.processEvents()
                path = out / f"{BINDING.lower()}-{'dark' if dark else 'light'}-{name}.png"
                w.grab().save(str(path))
                w.close()
                print("ok", path)
            except Exception as e:  # keep going so one bad scene does not hide the rest
                failed += 1
                import traceback

                traceback.print_exc()
                print("FAILED", name, e)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
