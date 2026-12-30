"""The Drop (the companion), its label pill, confirmation pill and speech bubble.

Port of BuddyViews.swift: DropShape, BuddyView, LabelPill, ConfirmPill,
BubbleShape and SpeechBubble."""

from __future__ import annotations

import math

from .gfx import capsule, circle, diag_gradient, draw_text, font, pen, rrect, shadow, text_width
from .icons import draw_icon
from .qt import (
    AF,
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPointF,
    QRadialGradient,
    QRectF,
    QSize,
    QWidget,
    Policy,
    Qt,
    flags,
    TF,
)
from .theme import T_BUBBLE, T_CALLOUT, T_LABEL, T_MONO, th, with_alpha

STATES = ["idle", "listening", "thinking", "working", "waiting", "paused", "error", "done"]

STATE_WORD = {
    "idle": "",
    "listening": "Listening",
    "thinking": "Thinking",
    "working": "Working",
    "waiting": "Waiting for you",
    "paused": "Paused",
    "error": "Error",
    "done": "Done",
}


def state_dot(state: str) -> QColor:
    if state in ("waiting", "paused"):
        return th.hold
    if state == "error":
        return th.cutaway
    if state == "done":
        return th.landed
    return th.canopy


def uses_canopy(state: str) -> bool:
    return state not in ("waiting", "paused", "error")


def body_colors(state: str) -> list[QColor]:
    if state in ("waiting", "paused"):
        return [with_alpha(th.hold, 0.85), th.hold, th.hold_deep]
    if state == "error":
        return [with_alpha(th.cutaway, 0.85), th.cutaway, th.cutaway]
    return [th.canopy_hi, th.canopy, th.canopy_deep]


def drop_path() -> QPainterPath:
    """A circle (r 9, centre 16,16 in a 28 unit box) with a tangent point at 3,3."""
    path = QPainterPath(QPointF(3, 3))
    path.lineTo(18.43, 7.34)
    start = -math.degrees(math.atan2(7.34 - 16, 18.43 - 16))
    end = -math.degrees(math.atan2(18.43 - 16, 7.34 - 16))
    path.arcTo(QRectF(7, 7, 18, 18), start, end - start)
    path.closeSubpath()
    return path


_DROP = None


def _drop() -> QPainterPath:
    global _DROP
    if _DROP is None:
        _DROP = drop_path()
    return _DROP


def draw_buddy(
    p: QPainter,
    state: str,
    x: float = 0,
    y: float = 0,
    scale: float = 1.0,
    mic: float = 0.0,
    t: float = 0.0,
    breath: float = 0.0,
    burst: float | None = None,
) -> None:
    """Paint the Drop with its state effects. (x, y) is the top left of its 28 unit box."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(x, y)
    p.scale(scale, scale)
    # breathing: scale about the circle centre, lift 1.5
    p.translate(16, 16 - 1.5 * breath)
    p.scale(1 + 0.035 * breath, 1 + 0.035 * breath)
    p.translate(-16, -16)

    # glow
    glow_color = {
        "waiting": with_alpha(th.hold, 0.45),
        "paused": with_alpha(th.hold, 0.45),
        "error": with_alpha(th.cutaway, 0.40),
        "working": with_alpha(th.canopy, 0.55),
    }.get(state, with_alpha(th.canopy, 0.40))
    g = QRadialGradient(QPointF(16, 19), 17)
    g.setColorAt(0.0, glow_color)
    g.setColorAt(0.55, with_alpha(glow_color, glow_color.alphaF() * 0.35))
    g.setColorAt(1.0, with_alpha(glow_color, 0.0))
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(g))
    p.drawEllipse(QPointF(16, 19), 17, 17)

    if state == "listening":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(th.canopy, 1.6))
        p.setOpacity(0.55)
        r = 11 * (1 + mic * 0.9)
        p.drawEllipse(QPointF(16, 16), r, r)
        p.setPen(pen(th.canopy, 1.2))
        p.setOpacity(0.22)
        r2 = 11 * (1.3 + mic * 1.3)
        p.drawEllipse(QPointF(16, 16), r2, r2)
        p.setOpacity(1.0)
    if burst is not None and burst < 0.6:
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(th.landed, 2))
        p.setOpacity(0.5 * (1 - burst / 0.6))
        r = 11 * (0.6 + 1.6 * burst / 0.6)
        p.drawEllipse(QPointF(16, 16), r, r)
        p.setOpacity(1.0)

    path = _drop()
    box = QRectF(0, 0, 28, 28)
    p.setPen(Qt.PenStyle.NoPen)
    p.setBrush(QBrush(diag_gradient(box, body_colors(state))))
    p.drawPath(path)

    if state == "thinking":
        p.save()
        p.setClipPath(path)
        phase = (t % 1.1) / 1.1
        p.translate(14 + (-24 + 48 * phase), 14)
        p.rotate(25)
        band = QLinearGradient(QPointF(-7, 0), QPointF(7, 0))
        band.setColorAt(0.0, QColor(255, 255, 255, 0))
        band.setColorAt(0.35, QColor(255, 255, 255, 204))
        band.setColorAt(0.7, with_alpha(th.sky, 0.5))
        band.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(QBrush(band))
        p.drawRect(QRectF(-7, -24, 14, 48))
        p.restore()

    # highlight
    p.save()
    p.translate(12.5, 12.5)
    p.rotate(-45)
    p.setBrush(QColor(255, 255, 255, 89))
    p.drawEllipse(QPointF(0, 0), 4.5, 3)
    p.restore()

    p.setBrush(Qt.BrushStyle.NoBrush)
    p.setPen(pen(QColor(255, 255, 255, 242), 1.6))
    p.drawPath(path)

    # glyph
    white = QColor(255, 255, 255)
    if state in ("paused", "waiting"):
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(white)
        p.drawRoundedRect(QRectF(16 - 3.3, 12.5, 2.2, 7), 0.8, 0.8)
        p.drawRoundedRect(QRectF(16 + 1.1, 12.5, 2.2, 7), 0.8, 0.8)
    elif state == "error":
        draw_text(p, QRectF(11, 10, 10, 12), "!", font(11, "heavy"), white, (AF.AlignHCenter, AF.AlignVCenter))
    elif state == "done":
        draw_icon(p, "check", QRectF(12, 12, 8, 8), white, 3.8)
    p.restore()


class DropMark(QWidget):
    """The Drop as a brand mark."""

    def __init__(self, size: int = 16):
        super().__init__()
        self._s = size
        self.setFixedSize(size, size)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.scale(self._s / 28, self._s / 28)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QBrush(diag_gradient(QRectF(0, 0, 28, 28), body_colors("idle"))))
        p.drawPath(_drop())
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(QColor(255, 255, 255, 230), 28 / self._s))
        p.drawPath(_drop())


class BuddyWidget(QWidget):
    def __init__(self, state: str = "idle", scale: float = 1.6, mic: float = 0.5, t: float = 0.3):
        super().__init__()
        self.state, self.scale, self.mic, self.t = state, scale, mic, t
        side = int(28 * scale) + 16
        self.setFixedSize(side, side)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        draw_buddy(p, self.state, 8, 8, self.scale, self.mic, self.t)


# ----------------------------------------------------------------- pills
PAD = 12  # room around a floating surface for its shadow


def floating_surface(p: QPainter, rect: QRectF, radius: float) -> None:
    shadow(p, rect, radius, 9, 6, 0.16)
    shadow(p, rect, radius, 1.5, 1, 0.10)
    rrect(p, rect, radius, th.material_tint, th.hairline, 1)


class LabelPill(QWidget):
    """Capsule under the buddy: state dot, word, whole-screen badge, Stop."""

    def __init__(self, state: str, text: str, whole_screen: bool = False, t: float = 0.0):
        super().__init__()
        self.state, self.text, self.t = state, text, t
        self.badge = whole_screen and state in ("thinking", "working", "waiting", "paused", "listening")
        self._f = font(T_LABEL, "semibold")
        self._bf = font(T_CALLOUT, "semibold")
        self._stop_w = max(24.0, 8 + 7 + 4 + text_width("Stop", self._f) + 8)
        self._badge_w = 6 + 9 + 3 + text_width("Whole screen", self._bf) + 6 if self.badge else 0
        w = 10 + 6 + 7 + text_width(text, self._f) + 7 + (self._badge_w + 7 if self.badge else 0) + self._stop_w + 2
        self._cw, self._ch = w, 28.0
        self.setFixedSize(int(w) + 2 * PAD, int(self._ch) + 2 * PAD)
        self.setSizePolicy(Policy.Fixed, Policy.Fixed)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(PAD, PAD, self._cw, self._ch)
        floating_surface(p, r, self._ch / 2)
        x, cy = r.left() + 10, r.center().y()
        p.setOpacity(0.55 + 0.45 * math.cos(2 * math.pi * self.t / 1.2) if self.state == "listening" else 1.0)
        circle(p, x + 3, cy, 3, state_dot(self.state))
        p.setOpacity(1.0)
        x += 6 + 7
        tw = text_width(self.text, self._f)
        draw_text(p, QRectF(x, r.top(), tw + 2, r.height()), self.text, self._f, th.ink)
        x += tw + 7
        if self.badge:
            b = QRectF(x, cy - 10, self._badge_w, 20)
            capsule(p, b, with_alpha(th.canopy, 0.14))
            draw_icon(p, "screen_record", QRectF(b.left() + 6, cy - 4.5, 9, 9), th.canopy, 2.6)
            draw_text(p, QRectF(b.left() + 6 + 9 + 3, b.top(), b.width(), b.height()), "Whole screen", self._bf, th.canopy)
            x += self._badge_w + 7
        s = QRectF(x, cy - 12, self._stop_w, 24)
        capsule(p, s, with_alpha(th.ink, 0.10))
        rrect(p, QRectF(s.left() + 8, cy - 3.5, 7, 7), 1.5, th.ink)
        draw_text(p, QRectF(s.left() + 8 + 7 + 4, s.top(), s.width(), s.height()), "Stop", self._f, th.ink)


class ConfirmPill(QWidget):
    """Countdown ring + what it will do + Cancel / Now (replaces the label pill)."""

    def __init__(self, summary: str, remaining: float = 3.0, total: float = 5.0, armed: bool = True):
        super().__init__()
        self.summary, self.remaining, self.total, self.armed = summary, remaining, total, armed
        self._f = font(T_LABEL, "semibold")
        self._cf = font(T_CALLOUT)
        secs = int(math.ceil(remaining))
        self._secs = secs
        self._in = f"in {secs} s"
        self._cancel_w = text_width("Cancel", self._f) + 18
        self._now_w = text_width("Now", self._f) + 18
        w = 6 + 22 + 8 + text_width(summary, self._f) + 8 + text_width(self._in, self._cf) + 8 + 0.5 + 8 + self._cancel_w + 8 + self._now_w + 6
        self._cw, self._ch = w, 34.0
        self.setFixedSize(int(w) + 2 * PAD, int(self._ch) + 2 * PAD)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(PAD, PAD, self._cw, self._ch)
        floating_surface(p, r, self._ch / 2)
        cy = r.center().y()
        x = r.left() + 6
        # ring
        ring = QRectF(x + 1.1, cy - 9.9, 19.8, 19.8)
        p.setPen(pen(with_alpha(th.ink, 0.12), 2.2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(ring)
        p.setPen(pen(th.hold, 2.2))
        frac = self.remaining / self.total if self.total else 0
        p.drawArc(ring, 90 * 16, int(-360 * 16 * frac))
        draw_text(p, QRectF(x, cy - 11, 22, 22), str(self._secs), font(T_MONO, "semibold", mono=True), th.ink, (AF.AlignHCenter, AF.AlignVCenter))
        x += 22 + 8
        sw = text_width(self.summary, self._f)
        draw_text(p, QRectF(x, r.top(), sw + 2, r.height()), self.summary, self._f, th.ink)
        x += sw + 8
        iw = text_width(self._in, self._cf)
        draw_text(p, QRectF(x, r.top(), iw + 2, r.height()), self._in, self._cf, th.ink2)
        x += iw + 8
        p.fillRect(QRectF(x, cy - 9, 0.8, 18), th.hairline_strong)
        x += 0.5 + 8
        capsule(p, QRectF(x, cy - 11, self._cancel_w, 22), with_alpha(th.ink, 0.07))
        draw_text(p, QRectF(x, cy - 11, self._cancel_w, 22), "Cancel", self._f, th.ink, (AF.AlignHCenter, AF.AlignVCenter))
        x += self._cancel_w + 8
        p.setOpacity(1.0 if self.armed else 0.4)
        draw_text(p, QRectF(x, cy - 11, self._now_w, 22), "Now", self._f, th.canopy, (AF.AlignHCenter, AF.AlignVCenter))


class SpeechBubble(QWidget):
    """Rounded bubble with a tail toward the buddy. style: 'say' or 'transcript'."""

    TAIL = 8

    def __init__(self, text: str, style: str = "say", tail_left: bool = True, caret: bool = True):
        super().__init__()
        self.text, self.style, self.tail_left, self.caret = text, style, tail_left, caret
        self._f = font(T_BUBBLE, "medium")
        from .qt import QFontMetricsF

        fm = QFontMetricsF(self._f)
        br = fm.boundingRect(QRectF(0, 0, 216, 1000), flags(AF.AlignLeft, TF.TextWordWrap), text)
        self._tw, self._th = br.width(), br.height()
        self._cw = self._tw + 24 + self.TAIL + (2 if style == "transcript" else 0)
        self._ch = self._th + 18
        self.setFixedSize(int(self._cw) + 2 * PAD, int(self._ch) + 2 * PAD)

    def _path(self, r: QRectF) -> QPainterPath:
        t = self.TAIL
        body = QRectF(r.left() + (t if self.tail_left else 0), r.top(), r.width() - t, r.height())
        path = QPainterPath()
        rad = min(14, body.height() / 2)
        path.addRoundedRect(body, rad, rad)
        cy = r.center().y()
        tail = QPainterPath()
        if self.tail_left:
            tail.moveTo(body.left() + 1, cy - 5)
            tail.quadTo(body.left() - 2, cy - 1, r.left(), cy)
            tail.quadTo(body.left() - 2, cy + 1, body.left() + 1, cy + 5)
        else:
            tail.moveTo(body.right() - 1, cy - 5)
            tail.quadTo(body.right() + 2, cy - 1, r.right(), cy)
            tail.quadTo(body.right() + 2, cy + 1, body.right() - 1, cy + 5)
        tail.closeSubpath()
        return path.united(tail)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(PAD, PAD, self._cw, self._ch)
        path = self._path(r)
        # shadow: two offset copies of the outline
        p.setPen(Qt.PenStyle.NoPen)
        for dy, a in ((6, 0.05), (4, 0.07), (2, 0.08)):
            p.setBrush(QColor(0, 0, 0, int(a * 255)))
            p.drawPath(path.translated(0, dy))
        p.setBrush(QBrush(th.material_tint))
        p.setPen(pen(th.hairline, 1))
        p.drawPath(path)
        x = r.left() + 12 + (self.TAIL if self.tail_left else 0)
        col = th.ink2 if self.style == "transcript" else th.ink
        draw_text(p, QRectF(x, r.top() + 9, self._tw + 4, self._th + 2), self.text, self._f, col, (AF.AlignLeft, AF.AlignTop), wrap=True)
        if self.style == "transcript" and self.caret:
            p.fillRect(QRectF(x + self._tw + 2, r.top() + 9, 1.5, 15), th.canopy)
