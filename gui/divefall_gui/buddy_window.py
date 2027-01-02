"""The buddy as a real window: a small, click-through, always-on-top overlay that follows the
mouse and shows the agent's state (the Freefall cursor, plus a label pill under it).

Before this file existed nothing ever created the buddy: the app only opened the popover."""

from __future__ import annotations

import math

from . import model as M
from .buddy import LabelPill, draw_buddy
from .qt import QPainter, QPoint, QPixmap, QCursor, QTimer, QWidget, Qt, Signal

SCALE = 1.0
BOX = int(28 * SCALE) + 16
OFFSET = QPoint(18, 20)  # trail the real pointer a little so both stay visible
LABELS = {"listening": "Listening", "thinking": "Thinking", "working": "Working", "waiting": "Waiting for you", "paused": "Paused", "error": "Can't reach Freefall"}


def buddy_state(m: M.AppModel) -> str:
    if m.status == "unreachable" or getattr(m, "answer_is_problem", False):
        return "error"
    return m.activity if m.activity in ("listening", "thinking", "working", "waiting", "paused") else "idle"


class BuddyWindow(QWidget):
    clicked = Signal(QPoint)

    def __init__(self, model: M.AppModel | None = None, follow: bool = True):
        super().__init__()
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.NoDropShadowWindowHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Divefall buddy")
        self._passthrough = None
        self.state = "idle"
        self._pill: LabelPill | None = None
        self._t = 0.0
        self._follow = follow
        self._pos = None  # eased position, floats
        self.set_model(model or M.idle())
        self._timer = QTimer(self)
        self._timer.setInterval(16)
        self._timer.timeout.connect(self._tick)
        self._timer.start()

    # ---- model -> look
    def set_model(self, m: M.AppModel) -> None:
        state = buddy_state(m)
        if state == self.state and getattr(self, "_built", False):
            return
        self.state = state
        self._built = True
        if self._pill is not None:
            self._pill.setParent(None)
            self._pill.deleteLater()
            self._pill = None
        w, h = BOX, BOX
        if state != "idle":
            self._pill = LabelPill(state if state != "error" else "paused", LABELS[state], False)
            self._pill.setParent(self)
            self._pill.move(0, BOX - 8)
            self._pill.show()
            w = max(BOX, self._pill.width())
            h = BOX - 8 + self._pill.height()
        self.setFixedSize(w, h)
        self._apply_input()
        self.update()

    def _apply_input(self) -> None:
        """Click through while the agent works or in a static sheet; clickable when idle."""
        want = (not self._follow) or self.state != "idle"
        h = self.windowHandle()
        if h is not None and want != self._passthrough:
            h.setFlag(Qt.WindowType.WindowTransparentForInput, want)
            self._passthrough = want

    def showEvent(self, e) -> None:
        super().showEvent(e)
        self._apply_input()

    def mousePressEvent(self, e) -> None:
        if e.button() == Qt.MouseButton.LeftButton and self.state == "idle":
            self.clicked.emit(self.pos())

    # ---- animation
    def _tick(self) -> None:
        self._t += 0.016
        if self._follow and not self.geometry().contains(QCursor.pos()):  # stay put under the pointer so it can be clicked
            target = QCursor.pos() + OFFSET - QPoint(int(8 + 5 * SCALE), int(8 + 4 * SCALE))
            if self._pos is None:
                self._pos = [float(target.x()), float(target.y())]
            self._pos[0] += (target.x() - self._pos[0]) * 0.22
            self._pos[1] += (target.y() - self._pos[1]) * 0.22
            self.move(int(self._pos[0]), int(self._pos[1]))
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        breath = 0.5 * (1 + math.sin(self._t * 2.0))
        mic = 0.5 + 0.5 * math.sin(self._t * 7.0) if self.state == "listening" else 0.0
        draw_buddy(p, "error" if self.state == "error" else self.state, 8, 8, SCALE, mic, self._t, breath)

    def snapshot(self) -> QPixmap:
        pm = QPixmap(self.size())
        pm.fill(Qt.GlobalColor.transparent)
        self.render(pm)
        return pm
