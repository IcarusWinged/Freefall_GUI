"""The menu-bar popover (the command box): ask, pick a mode, watch the steps.

Port of PopoverView.swift. 360 wide; its height follows its content."""

from __future__ import annotations

import math

from . import model as M
from .buddy import DropMark, state_dot
from .gfx import capsule, circle, draw_text, font, rrect
from .icons import draw_icon
from .qt import (
    AF,
    QAbstractButton,
    QCursor,
    QEvent,
    QFrame,
    QHBoxLayout,
    QLineEdit,
    QPainter,
    QPalette,
    QPoint,
    QRectF,
    QSize,
    QVBoxLayout,
    QWidget,
    Policy,
    Qt,
    Signal,
)
from .theme import R_CARD, R_FIELD, T_BODY, T_CALLOUT, T_CAPTION, T_HEADLINE, T_LABEL, T_MONO, th, with_alpha
from .widgets import (
    Button,
    Card,
    Divider,
    Icon,
    ElidedText,
    IconButton,
    Keycap,
    Segments,
    SectionHeader,
    StepGlyph,
    paint_step_glyph,
    Surface,
    Switch,
    Text,
    clear_layout,
    fit_height,
    hbox,
    link,
    vbox,
    wrap,
)

WIDTH = 360


def status_text(m: M.AppModel) -> tuple[str, str]:
    if m.status == "off":
        return "Not connected", "ink3"
    if m.status == "connecting":
        return "Connecting", "hold"
    if m.status == "unreachable":
        return "Not reachable", "cutaway"
    if m.activity == "idle":
        return "Ready", "landed"
    word = {"waiting": "Waiting for you"}.get(m.activity, m.activity.capitalize())
    return word, ("hold" if m.activity in ("waiting", "paused") else "canopy")


def elapsed(s: float) -> str:
    return f"{int(s) // 60}:{int(s) % 60:02d}"


def fmt_duration(s: float) -> str:
    if s < 10:
        return f"{s:.1f} s"
    if s < 60:
        return f"{s:.0f} s"
    if s < 3600:
        return f"{s / 60:.0f} min"
    return f"{s / 3600:.0f} h"


class StopCapsule(QAbstractButton):
    def __init__(self):
        super().__init__()
        self.setFixedSize(52, 22)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        capsule(p, QRectF(self.rect()), th.surface, th.hairline_strong, 1)
        rrect(p, QRectF(10, 7.5, 7, 7), 1.5, th.cutaway)
        draw_text(p, QRectF(22, 0, 30, 22), "Stop", font(T_LABEL, "semibold"), th.ink)


class MicButton(QAbstractButton):
    def __init__(self, listening: bool):
        super().__init__()
        self.listening = listening
        self.setFixedSize(28, 28)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        if self.listening:
            circle(p, 14, 14, 14, th.canopy)
        else:
            circle(p, 14, 14, 13.4, None, th.canopy, 1.2)
        draw_icon(p, "mic", QRectF(8, 8, 12, 12), QColor_white() if self.listening else th.canopy, 2.8)


def QColor_white():
    from .qt import QColor

    return QColor(255, 255, 255)


class AskField(QFrame):
    """The 40 pt field: round mic button and the request box."""

    submitted = Signal(str)
    mic_clicked = Signal()

    def __init__(self, text: str = "", listening: bool = False):
        super().__init__()
        self.setFixedHeight(40)
        self.mic = MicButton(listening)
        self.mic.clicked.connect(self.mic_clicked)
        self.edit = QLineEdit(text)
        self.edit.setPlaceholderText("Ask Divefall to do something")
        self.edit.setFrame(False)
        self.edit.setFont(font(T_BODY))
        self.edit.setStyleSheet(f"QLineEdit{{background:transparent;border:none;color:rgba({th.ink.red()},{th.ink.green()},{th.ink.blue()},255);}}")
        pal = self.edit.palette()
        pal.setColor(QPalette.ColorRole.PlaceholderText, th.ink3)
        self.edit.setPalette(pal)
        self.edit.returnPressed.connect(lambda: self.submitted.emit(self.edit.text()))
        self.edit.installEventFilter(self)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 0, 8, 0)
        lay.setSpacing(8)
        lay.addWidget(self.mic)
        lay.addWidget(self.edit, 1)

    def eventFilter(self, obj, ev):
        if obj is self.edit and ev.type() in (QEvent.Type.FocusIn, QEvent.Type.FocusOut):
            self.update()
        return False

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        focus = self.edit.hasFocus()
        rrect(p, QRectF(self.rect()), R_FIELD, th.surface_sunken, with_alpha(th.canopy, 0.6) if focus else th.hairline, 1.5 if focus else 1)


class Popover(Surface):
    """The whole box. Call set_model() to redraw it."""

    mode_changed = Signal(str)
    ask = Signal(str)
    open_settings = Signal()
    open_history = Signal()

    def __init__(self, model: M.AppModel):
        super().__init__("surface")
        self.setWindowTitle("Divefall")
        self.m = model
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(0)
        self.build()

    def set_model(self, model: M.AppModel) -> None:
        self.m = model
        self.build()

    # --------------------------------------------------------------- build
    def build(self) -> None:
        clear_layout(self.root)
        m = self.m
        pad = (14, 0, 14, 0)

        def add(widget, top=0, bottom=0):
            box = QVBoxLayout()
            box.setContentsMargins(14, top, 14, bottom)
            box.addWidget(widget)
            self.root.addWidget(wrap(box))

        add(self.header(), 12, 10)
        if m.brain_note and m.status != "connected":
            add(self.brain_problem(), 0, 10)
        if m.status == "connected":
            add(self.sending(), 0, 10)
        if m.model_offer:
            add(self.model_offer(), 0, 10)
        if m.first_task:
            add(self.first_task(), 0, 10)
        ask = AskField(m.draft, listening=m.activity == "listening")
        ask.submitted.connect(self.ask)
        add(ask)
        add(self.talk_hint(), 6, 0)
        if m.shortcut_note:
            add(self.notice("keyboard", m.shortcut_note, "Change"), 6, 0)
        if m.update_note:
            add(self.notice("download", m.update_note, "Download…", "sky"), 6, 0)
        add(self.mode(), 10, 12)
        if m.answer:
            self.root.addWidget(Divider())
            add(self.answer_card(), 14, 14)
        if m.current:
            self.root.addWidget(Divider())
            add(self.now(), 14, 14)
        self.root.addWidget(Divider())
        add(self.recent(), 14, 14)
        self.root.addWidget(Divider())
        add(self.footer(), 9, 9)
        fit_height(self, WIDTH)

    def header(self) -> QWidget:
        text, color = status_text(self.m)
        gear = IconButton("gear", 24, 14)
        gear.clicked.connect(self.open_settings)
        status = hbox(self._dot(color), Text(text, T_CAPTION, "medium", "ink2"), spacing=5)
        return wrap(hbox(DropMark(16), Text("Divefall", T_HEADLINE, "semibold"), "stretch", wrap(status), gear, spacing=8))

    def _dot(self, color):
        from .widgets import Dot

        return Dot(color, 6)

    def brain_problem(self) -> QWidget:
        failed = self.m.status == "unreachable"
        icon = Icon("warn_filled" if failed else "hourglass", "cutaway" if failed else "ink2", 12)
        row = [icon, Text(self.m.brain_note, T_CALLOUT, "regular", "ink2", wrap=True)]
        if failed:
            row.append(link("Retry"))
        lay = hbox(*row, spacing=8)
        lay.setAlignment(icon, AF.AlignTop)
        return wrap(lay)

    def sending(self) -> QWidget:
        m = self.m
        badge = None
        if m.whole_screen and m.activity != "idle":
            badge = _Badge("Whole screen")
        text = Text(m.sending_text, T_CALLOUT, "regular", "ink2", wrap=True)
        return wrap(hbox(self._dot("canopy"), badge, text, spacing=6))

    def model_offer(self) -> QWidget:
        note, title = self.m.model_offer
        card = Card("surface_sunken", with_alpha(th.hold, 0.6), 1, R_CARD)
        top = hbox(Icon("warn_filled", "hold", 12), Text(note, T_CALLOUT, "regular", "ink", wrap=True), spacing=8)
        card.lay.addLayout(top)
        card.lay.addLayout(hbox(Button(title, "primary"), link("Other models"), "stretch", spacing=10))
        return card

    def first_task(self) -> QWidget:
        m = self.m
        card = Card("surface_sunken", with_alpha(th.canopy, 0.6), 1, R_CARD)
        card.lay.addWidget(
            Text(
                f"Start a task: type it below and click Start, or press {m.open_shortcut} in any app to open this box.",
                T_BODY, "regular", "ink", wrap=True,
            )
        )
        card.lay.addLayout(hbox(Button("Start", "primary"), Button("Try “open Calculator”", "secondary"), "stretch", spacing=10))
        return card

    def talk_hint(self) -> QWidget:
        return wrap(
            hbox(
                Text("Hold", T_CAPTION, "medium", "ink2"),
                Keycap(self.m.talk),
                Text("to talk from any app", T_CAPTION, "medium", "ink2"),
                "stretch",
                Text("Instant: “scroll down”", T_CAPTION, "medium", "ink3"),
                spacing=6,
            )
        )

    def notice(self, icon: str, text: str, action: str, color="hold") -> QWidget:
        lay = hbox(Icon(icon, color, 11), Text(text, T_CAPTION, "medium", "ink2", wrap=True), link(action), spacing=6)
        return wrap(lay)

    def mode(self) -> QWidget:
        m = self.m
        sw = Switch(m.live, "canopy")
        sub = m.live_detail if m.live else "Talk while it watches and acts"
        live = hbox(
            self._dot("canopy" if m.live else "ink3"),
            wrap(vbox(Text("Live", T_LABEL, "semibold"), Text(sub, T_CAPTION, "medium", "ink2"), spacing=1)),
            "stretch",
            sw,
            spacing=8,
        )
        seg = Segments(M.MODES, M.MODES.index(m.mode), "track", disabled=() if m.drive_allowed else (2,))
        seg.changed.connect(lambda i: self.mode_changed.emit(M.MODES[i]))
        note = M.MODE_NOTES[m.mode]
        if m.provider == "Demo" and m.mode != "Guide":
            note = "The Demo model always runs as a dry run (or Guide): it plans and clicks nothing."
        return wrap(vbox(wrap(live), 3, seg, 7, Text(note, T_CALLOUT, "regular", "ink2", wrap=True)))

    def answer_card(self) -> QWidget:
        m = self.m
        card = Card("surface_sunken", None, 1, R_CARD)
        card.lay.addWidget(SectionHeader("What happened" if m.answer_is_problem else "Answer", link("Dismiss")))
        card.lay.addWidget(Text(m.answer, T_BODY, "regular", "ink", wrap=True))
        btns = [Button("Copy", "secondary")]
        btns.append(Button("Copy a report" if m.answer_is_problem else "Insert", "secondary"))
        card.lay.addLayout(hbox(*btns, "stretch", spacing=8))
        return card

    def now(self) -> QWidget:
        t = self.m.current
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(8)
        box.addWidget(SectionHeader("Now"))
        card = Card("surface_sunken", None, 1, R_CARD, spacing=0)
        head = hbox(
            ElidedText(t.title, T_HEADLINE, "semibold"),
            Text(elapsed(t.duration), T_MONO, "regular", "ink2", mono=True),
            StopCapsule(),
            spacing=8,
        )
        card.lay.addWidget(wrap(vbox(wrap(head), 8)))
        steps = _StepList(t.steps, self.m.countdown)
        card.lay.addWidget(steps)
        box.addWidget(card)
        return wrap(box)

    def recent(self) -> QWidget:
        box = QVBoxLayout()
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(6)
        box.addWidget(SectionHeader("Recent", link("See all")))
        if not self.m.recent:
            box.addWidget(Text("Nothing yet. Ask for something above.", T_CALLOUT, "regular", "ink2"))
        for t in self.m.recent:
            glyph = {"done": "done", "failed": "failed", "stopped": "waiting"}.get(t.status, "done")
            row = hbox(
                StepGlyph(glyph),
                ElidedText(t.title, T_BODY, "regular", "ink", mode=Qt.TextElideMode.ElideMiddle),
                Text(fmt_duration(t.duration), T_MONO, "regular", "ink3", mono=True),
                _Fixed(Text(t.ago, T_CAPTION, "medium", "ink3", align=AF.AlignRight | AF.AlignVCenter), 34),
                spacing=8,
            )
            row_w = wrap(row)
            row_w.setFixedHeight(26)
            box.addWidget(row_w)
        return wrap(box)

    def footer(self) -> QWidget:
        hist, sett = link("History"), link("Settings")
        hist.clicked.connect(self.open_history)
        sett.clicked.connect(self.open_settings)
        return wrap(hbox(hist, sett, "stretch", link("Quit"), spacing=14))


class _Fixed(QWidget):
    def __init__(self, inner: QWidget, width: int):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.addWidget(inner)
        self.setFixedWidth(width)


class _Badge(QWidget):
    def __init__(self, text: str):
        super().__init__()
        from .gfx import text_width

        self._t, self._f = text, font(T_CAPTION, "semibold")
        self.setFixedSize(int(text_width(text, self._f)) + 14, 18)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        capsule(p, QRectF(self.rect()), with_alpha(th.canopy, 0.14))
        draw_text(p, QRectF(self.rect()), self._t, self._f, th.canopy, (AF.AlignHCenter, AF.AlignVCenter))


class _StepList(QWidget):
    """Steps joined by a thin vertical line (the 'Now' timeline)."""

    def __init__(self, steps, countdown: int):
        super().__init__()
        self.steps, self.countdown = steps, countdown
        self.setFixedHeight(24 * len(steps))
        self.setSizePolicy(Policy.Expanding, Policy.Fixed)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.fillRect(QRectF(7.5, 8, 1, self.height() - 16), th.hairline_strong)
        for i, s in enumerate(self.steps):
            y = i * 24
            p.save()
            p.translate(0, y + 4)
            circle(p, 8, 8, 8, th.surface_sunken)
            p.restore()
            p.save()
            p.translate(0, y + 4)
            paint_step_glyph(p, s.status, 1.0)
            p.restore()
            bold = s.status in ("active", "waiting")
            col = th.ink3 if s.status == "todo" else th.ink
            f = font(T_HEADLINE if bold else T_BODY, "semibold" if bold else "regular")
            draw_text(p, QRectF(24, y, self.width() - 100, 24), s.text, f, col)
            right = QRectF(self.width() - 70, y, 70, 24)
            if s.status == "waiting":
                draw_text(p, right, f"in {self.countdown} s", font(T_MONO, "regular", True), th.hold_ink, (AF.AlignRight, AF.AlignVCenter))
            elif s.ms > 0:
                draw_text(p, right, f"{s.ms / 1000:.1f} s", font(T_MONO, "regular", True), th.ink3, (AF.AlignRight, AF.AlignVCenter))

