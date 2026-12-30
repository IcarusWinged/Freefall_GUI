"""The Freefall cursor: a small rounded drop, tip at the hotspot.

Minimal on purpose: one flat Canopy fill, a thin white rim so it reads on dark
and light, a soft shadow, rounded everywhere (even the tip). States only change
size and a ring, never the shape."""

from __future__ import annotations

from .buddy import drop_path
from .gfx import draw_text, font, pen, rrect
from .qt import (
    AF,
    QBrush,
    QColor,
    QPainter,
    QPointF,
    QRectF,
    QWidget,
    Qt,
)
from .theme import th, with_alpha

TIP = QPointF(3, 3)  # the tip inside drop_path's 28 unit box


def draw_cursor(p: QPainter, x: float, y: float, size: float = 22, state: str = "idle") -> None:
    """Paint with the hotspot (tip) at x, y. size = height of the shape in px."""
    k = size / 24.0
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(x, y)
    if state == "press":
        k *= 0.86
    p.scale(k, k)
    p.translate(-TIP.x(), -TIP.y())
    path = drop_path()

    if state == "press":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(with_alpha(th.canopy, 0.35), 1.6))
        p.drawEllipse(QPointF(16, 16), 15, 15)
    if state == "busy":
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(with_alpha(th.canopy, 0.25), 1.6))
        p.drawEllipse(QPointF(16, 16), 14, 14)
        p.setPen(pen(th.canopy, 1.8))
        p.drawArc(QRectF(2, 2, 28, 28), 40 * 16, 110 * 16)

    p.setPen(Qt.PenStyle.NoPen)
    for dy, a in ((2.4, 0.06), (1.6, 0.08), (0.8, 0.10)):
        p.setBrush(QColor(0, 0, 0, int(a * 255)))
        p.drawPath(path.translated(0.4, dy))

    p.setPen(pen(QColor(255, 255, 255), 5.2))
    p.setBrush(QBrush(QColor(255, 255, 255)))
    p.drawPath(path)
    p.setPen(pen(th.canopy, 3.2))
    p.setBrush(QBrush(th.canopy))
    p.drawPath(path)
    p.restore()


class CursorSheet(QWidget):
    """Design sheet: states on light and dark, plus a large view."""

    def __init__(self):
        super().__init__()
        self.setFixedSize(760, 420)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        p.fillRect(self.rect(), QColor(0xF2, 0xF3, 0xF5))
        ink = QColor(0x15, 0x17, 0x1C)
        rrect(p, QRectF(20, 20, 260, 380), 14, QColor(255, 255, 255), QColor(0, 0, 0, 25), 1)
        draw_cursor(p, 100, 120, 150, "idle")
        draw_text(p, QRectF(20, 350, 260, 30), "Freefall cursor", font(13, "semibold"), ink, (AF.AlignHCenter, AF.AlignVCenter))
        names = ["Idle", "Press", "Busy"]
        themes = ((QColor(255, 255, 255), ink), (QColor(0x1D, 0x1F, 0x26), QColor(0xF3, 0xF4, 0xF7)))
        for row, (bg, fg) in enumerate(themes):
            for i, state in enumerate(("idle", "press", "busy")):
                r = QRectF(300 + i * 150, 20 + row * 200, 140, 180)
                rrect(p, r, 14, bg, QColor(0, 0, 0, 25), 1)
                draw_cursor(p, r.left() + 52, r.top() + 56, 44, state)
                draw_text(p, QRectF(r.left(), r.bottom() - 36, r.width(), 24), names[i], font(12, "semibold"), fg, (AF.AlignHCenter, AF.AlignVCenter))
