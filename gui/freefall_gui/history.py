"""History: task list on the left, the chosen task's steps and timings on the right.
Port of HistoryView.swift (760 x 520)."""

from __future__ import annotations

from . import model as M
from .gfx import capsule, draw_text, font, hatch, rrect
from .popover import fmt_duration
from .qt import (
    AF,
    QAbstractButton,
    QCursor,
    QHBoxLayout,
    QPainter,
    QRectF,
    QVBoxLayout,
    QWidget,
    Policy,
    Qt,
    Signal,
)
from .theme import R_CARD, T_BODY, T_CALLOUT, T_CAPTION, T_HEADLINE, T_MONO, T_TITLE, th, with_alpha
from .widgets import (
    Button,
    Card,
    Divider,
    ElidedText,
    Scroll,
    SectionHeader,
    StepGlyph,
    Surface,
    Text,
    hbox,
    padded,
    vbox,
    wrap,
)

W, H, LIST_W = 760, 520, 260
CLOCK_COLORS = ["sky", "landed", "canopy", "hold", "ink3", "ink2"]


class TaskRow(QAbstractButton):
    def __init__(self, task: M.Task, selected: bool):
        super().__init__()
        self.task, self.selected = task, selected
        self.setFixedHeight(46)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(self.rect()).adjusted(6, 1, -6, -1)
        if self.selected:
            rrect(p, r, 8, with_alpha(th.canopy, 0.12))
        glyph = {"done": "landed", "failed": "cutaway", "stopped": "hold"}.get(self.task.status, "canopy")
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(getattr(th, glyph))
        p.drawEllipse(QRectF(16, 20, 6, 6))
        from .gfx import elide

        f = font(T_BODY, "medium")
        draw_text(p, QRectF(30, 5, r.width() - 40, 20), elide(self.task.title, f, r.width() - 40), f, th.ink)
        sub = f"{self.task.mode}  ·  {fmt_duration(self.task.duration)}  ·  {self.task.time}"
        draw_text(p, QRectF(30, 24, r.width() - 40, 18), sub, font(T_CAPTION, "medium"), th.ink3)


class ClockBar(QWidget):
    """One step's time split into See, Send, Think, Act, App, Check, plus hatched waiting."""

    def __init__(self, step: M.Step, scale_ms: float):
        super().__init__()
        self.step, self.scale = step, scale_ms
        self.setFixedHeight(8)
        self.setSizePolicy(Policy.Expanding, Policy.Fixed)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w = self.width()
        capsule(p, QRectF(self.rect()), with_alpha(th.ink, 0.06))
        x = 0.0
        for v, name in zip(self.step.clocks, CLOCK_COLORS):
            seg = w * v / self.scale
            if seg > 0.5:
                p.fillRect(QRectF(x, 0, seg, 8), getattr(th, name))
            x += seg
        if self.step.waited_ms:
            seg = w * self.step.waited_ms / self.scale
            hatch(p, QRectF(x, 0, seg, 8), th.hold)


class History(Surface):
    selected = Signal(int)

    def __init__(self, model: M.AppModel, index: int = 0):
        super().__init__("surface")
        self.m, self.index = model, index
        self.setFixedSize(W, H)
        self.setWindowTitle("Freefall History")
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._list())
        line = QWidget()
        line.setFixedWidth(1)
        line.paintEvent = lambda _e, w=line: QPainter(w).fillRect(w.rect(), th.hairline)
        outer.addWidget(line)
        outer.addWidget(self._detail(), 1)

    def _list(self) -> QWidget:
        side = Surface("sidebar")
        side.setFixedWidth(LIST_W)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(0, 12, 0, 8)
        lay.setSpacing(0)
        lay.addWidget(padded(Text("History", T_TITLE, "semibold"), 16, 0, 16, 8))
        inner = QWidget()
        il = QVBoxLayout(inner)
        il.setContentsMargins(0, 0, 0, 8)
        il.setSpacing(0)
        day = None
        for i, t in enumerate(self.m.tasks):
            if t.day != day:
                day = t.day
                il.addWidget(padded(Text(day, T_CAPTION, "medium", "ink3"), 16, 8, 16, 2))
            row = TaskRow(t, i == self.index)
            row.clicked.connect(lambda _c=False, i=i: self.selected.emit(i))
            il.addWidget(row)
        il.addStretch(1)
        lay.addWidget(Scroll(inner), 1)
        return side

    def _detail(self) -> QWidget:
        if not self.m.tasks:
            return wrap(vbox("stretch", Text("No tasks yet.", T_BODY, "regular", "ink2", align=AF.AlignCenter), "stretch"))
        t = self.m.tasks[self.index]
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(20, 18, 20, 20)
        lay.setSpacing(14)
        lay.addWidget(Text(t.title, T_TITLE, "semibold", wrap=True))
        meta = {"done": "Finished", "failed": "Failed", "stopped": "Stopped"}.get(t.status, "Running")
        lay.addWidget(Text(f"{meta}  ·  {t.mode} mode  ·  {fmt_duration(t.duration)}  ·  {t.day} {t.time}", T_CALLOUT, "regular", "ink2"))
        for n in t.notes:
            c = Card("surface_sunken", with_alpha(th.hold, 0.6), 1, R_CARD)
            c.lay.addWidget(Text(n, T_CALLOUT, "regular", "ink", wrap=True))
            lay.addWidget(c)
        scale = max((sum(s.clocks) + s.waited_ms for s in t.steps), default=1) or 1
        lay.addWidget(SectionHeader("Steps"))
        steps = Card("surface", "hairline", 1, R_CARD, margins=(0, 0, 0, 0), spacing=0)
        for i, s in enumerate(t.steps):
            if i:
                steps.lay.addWidget(Divider("hairline", 12))
            row = QWidget()
            rl = QVBoxLayout(row)
            rl.setContentsMargins(12, 10, 12, 10)
            rl.setSpacing(6)
            head = hbox(
                StepGlyph("done" if s.ok else "failed"),
                ElidedText(s.text, T_BODY, "medium"),
                Text(f"{s.ms / 1000:.1f} s", T_MONO, "regular", "ink3", mono=True),
                spacing=8,
            )
            rl.addWidget(wrap(head))
            if s.line:
                rl.addWidget(Text(s.line, T_MONO, "regular", "ink2", mono=True))
            rl.addWidget(ClockBar(s, scale))
            steps.lay.addWidget(row)
        lay.addWidget(steps)
        legend = hbox(*[_Key(n, c) for n, c in zip(M.CLOCKS, CLOCK_COLORS)], _Key("Waited for you", "hold"), "stretch", spacing=12)
        lay.addWidget(wrap(legend))
        lay.addLayout(hbox(Button("Copy a report", "secondary"), Button("Run again", "secondary"), "stretch", spacing=8))
        lay.addStretch(1)
        return Scroll(inner)


class _Key(QWidget):
    def __init__(self, text: str, color: str):
        super().__init__()
        from .widgets import Dot

        self.setLayout(hbox(Dot(color, 6), Text(text, T_CAPTION, "medium", "ink2"), spacing=5))
