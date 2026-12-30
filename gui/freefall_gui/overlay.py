"""The on-screen overlay scenes: the Drop with its pill and bubble, drawn shapes,
the confirmation pill, and the all-states sheet. Port of DemoStage.swift,
DrawLayer.swift and the BuddySheetView. Painted onto a self-contained
backdrop so a screenshot never includes anything of the user's."""

from __future__ import annotations

import math

from . import model as M
from .buddy import (
    STATES,
    ConfirmPill,
    LabelPill,
    SpeechBubble,
    draw_buddy,
    floating_surface,
)
from .gfx import capsule, circle, draw_text, font, pen, rrect, shadow, text_width
from .icons import draw_icon
from .qt import (
    AF,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPointF,
    QRectF,
    QWidget,
    Qt,
)
from .theme import ALTITUDE, T_BODY, T_CALLOUT, T_HEADLINE, T_LABEL, T_MONO, th, with_alpha

INK = QColor(0x15, 0x17, 0x1C)
GREY = QColor(0x5A, 0x60, 0x6C)


def sky(p: QPainter, r: QRectF) -> None:
    g = QLinearGradient(r.topLeft(), r.bottomRight())
    for i, c in enumerate(ALTITUDE):
        g.setColorAt(i / (len(ALTITUDE) - 1), QColor((c >> 16) & 255, (c >> 8) & 255, c & 255))
    p.fillRect(r, g)


def stage_card(p: QPainter, query: str, result: str, origin: QPointF = QPointF(100, 90)) -> QRectF:
    card = QRectF(origin.x(), origin.y(), 360, 190)
    shadow(p, card, 12, 20, 12, 0.18)
    rrect(p, card, 12, QColor(255, 255, 255))
    for i, c in enumerate((0xFF5F57, 0xFEBC2E, 0x28C840)):
        circle(p, card.left() + 22 + i * 17, card.top() + 21, 5.5, QColor((c >> 16) & 255, (c >> 8) & 255, c & 255))
    draw_text(p, QRectF(card.left() + 16, card.top() + 38, 200, 22), "Directory", font(15, "semibold"), INK)
    field = QRectF(card.left() + 16, card.top() + 72, 220, 26)
    rrect(p, field, 7, QColor(255, 255, 255), QColor(0, 0, 0, 90 if query else 30), 1.5 if query else 0.8)
    draw_icon(p, "search", QRectF(field.left() + 8, field.top() + 7, 12, 12), QColor(128, 128, 128), 2.4)
    draw_text(p, QRectF(field.left() + 26, field.top(), 190, 26), query or "Search", font(13), INK if query else QColor(128, 128, 128))
    btn = QRectF(field.right() + 8, field.top(), 64, 26)
    rrect(p, btn, 7, QColor(0xF2, 0xF3, 0xF5), QColor(0, 0, 0, 30), 0.8)
    draw_text(p, btn, "Search", font(13, "semibold"), INK, (AF.AlignHCenter, AF.AlignVCenter))
    draw_text(p, QRectF(card.left() + 16, card.top() + 112, 330, 22), result, font(11, mono=True), GREY)
    return card


def blit(p: QPainter, widget: QWidget, x: float, y: float) -> None:
    """Draw a pill/bubble widget (which paints its own shadow margin) at x, y."""
    p.drawPixmap(int(x), int(y), widget.grab())


class OverlayScene(QWidget):
    """The Drop mid-task over the demo stage, with its pill, a box, an arrow and a step badge."""

    def __init__(self, state: str = "working", width: int = 760, height: int = 440, confirm: bool = False, bubble: bool = False):
        super().__init__()
        self.state, self.confirm, self.bubble = state, confirm, bubble
        self.setFixedSize(width, height)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        sky(p, QRectF(self.rect()))
        card = stage_card(p, "Jev", "Results for Jev: Jev Lindqvist")
        field = QRectF(card.left() + 16, card.top() + 72, 220, 26)
        # drawn shapes: a box round the field, an arrow, a numbered step
        orange = th.canopy
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(orange, 3))
        p.drawRoundedRect(field.adjusted(-5, -5, 5, 5), 9, 9)
        p.setPen(pen(orange, 3))
        a, b = QPointF(card.right() + 90, card.top() + 20), QPointF(field.right() + 78, field.top() - 4)
        p.drawLine(a, b)
        ang = math.atan2(b.y() - a.y(), b.x() - a.x())
        for d in (2.6, -2.6):
            p.drawLine(b, QPointF(b.x() - 14 * math.cos(ang + d / 6 * 1.0 + (0.5 if d > 0 else -0.5)), b.y() - 14 * math.sin(ang + (0.5 if d > 0 else -0.5))))
        f = font(12, "semibold")
        capsule(p, QRectF(card.right() + 90, card.top() - 4, text_width("Type the name here", f) + 22, 26), orange)
        draw_text(p, QRectF(card.right() + 90, card.top() - 4, text_width("Type the name here", f) + 22, 26), "Type the name here", f, QColor(255, 255, 255), (AF.AlignHCenter, AF.AlignVCenter))
        circle(p, field.left() - 22, field.center().y(), 11, orange)
        draw_text(p, QRectF(field.left() - 33, field.center().y() - 11, 22, 22), "1", font(12, "bold"), QColor(255, 255, 255), (AF.AlignHCenter, AF.AlignVCenter))
        # the Drop at the field, pill below
        bx, by = field.right() - 20, field.center().y() - 6
        draw_buddy(p, self.state, bx, by, 1.4, 0.5, 0.35)
        if self.confirm:
            pill = ConfirmPill("Press “Search”", 3, 5)
            blit(p, pill, bx - 40, by + 52)
        else:
            word = {"working": "Working", "thinking": "Thinking", "listening": "Listening", "waiting": "Waiting for you", "paused": "Paused", "done": "Done", "error": "Can't find Search"}.get(self.state, "")
            if word:
                blit(p, LabelPill(self.state, word, whole_screen=True), bx - 40, by + 52)
        if self.bubble:
            blit(p, SpeechBubble("Search the directory for Jev", "transcript"), bx + 58, by - 40)


class BuddySheet(QWidget):
    """Every Drop state side by side, each with its pill, like the design strip."""

    ITEMS = [
        ("idle", "Idle", "Follows your cursor"),
        ("listening", "Listening", "Rings follow your voice"),
        ("thinking", "Thinking", "A light shimmer"),
        ("working", "Working", "Flies, leaves a trail"),
        ("paused", "Paused", "Amber and still"),
        ("error", "Can't find Search", "One shake, plain words"),
        ("done", "Done", "Landed, verified"),
    ]

    def __init__(self):
        super().__init__()
        self.setFixedSize(16 * 2 + 150 * 7 + 12 * 6, 16 * 2 + 120 + 70)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.fillRect(self.rect(), th.surface_sunken)
        for i, (state, word, note) in enumerate(self.ITEMS):
            x = 16 + i * 162
            card = QRectF(x, 16, 150, 190)
            rrect(p, card, 10, th.surface, th.hairline, 0.8)
            p.save()
            p.setClipRect(QRectF(x, 16, 150, 120))
            p.fillRect(QRectF(x, 16, 150, 120), th.surface_sunken)
            p.restore()
            draw_buddy(p, state, x + 51, 28, 1.6, 0.6, 0.4)
            if state != "idle":
                blit(p, LabelPill(state, word), x + 75 - 40 - 12 + 12, 76)
            title = "Error" if state == "error" else word
            draw_text(p, QRectF(x + 10, 142, 130, 20), title, font(T_HEADLINE, "semibold"), th.ink, (AF.AlignLeft, AF.AlignVCenter))
            draw_text(p, QRectF(x + 10, 162, 132, 38), note, font(T_CALLOUT), th.ink2, (AF.AlignLeft, AF.AlignTop), wrap=True)
