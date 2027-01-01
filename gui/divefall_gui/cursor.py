"""The Divefall cursor: a classic pointer arrow, softened.

Apple-style: a slim arrow with a notch, tip at the hotspot, a thick white rim
and soft shadow so it reads on any background. Every corner is rounded (round
joins), including the tip. Two inks: "dark" (default, like the system arrow)
and "canopy" (Divefall orange, used while the agent is driving).
States only add a ring around the arrow, never change its shape."""

from __future__ import annotations

from .gfx import draw_text, font, pen, rrect
from .qt import (
    AF,
    QBrush,
    QColor,
    QPainter,
    QPainterPath,
    QPointF,
    QRectF,
    QWidget,
    Qt,
)
from .theme import th, with_alpha

INK = QColor(0x16, 0x17, 0x1A)

# Arrow outline on a 24 unit grid, tip at (0, 0). Inset a little so the
# stroked, rounded outline stays inside the grid.
_PTS = [(0.8, 0.8), (3.0, 15.6), (6.6, 11.6), (12.6, 10.4)]  # no tail: just the head
INSET = 2.2  # stroke half-width we reserve at the tip


def arrow_path() -> QPainterPath:
    path = QPainterPath(QPointF(*_PTS[0]))
    for x, y in _PTS[1:]:
        path.lineTo(x, y)
    path.closeSubpath()
    return path


def draw_cursor(p: QPainter, x: float, y: float, size: float = 22, state: str = "idle", ink="dark") -> None:
    """Paint with the hotspot at x, y. size = height of the arrow in px."""
    k = size / 20.0
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(x, y)
    if state == "press":
        k *= 0.9
    p.scale(k, k)
    p.translate(INSET * 0.6, INSET * 0.6)
    path = arrow_path()
    fill = ink if isinstance(ink, QColor) else (INK if ink == "dark" else th.canopy)

    if state in ("press", "busy"):
        c = QPointF(6.2, 9.5)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(pen(with_alpha(th.canopy, 0.30), 1.4))
        p.drawEllipse(c, 15.5, 15.5)
        if state == "busy":
            p.setPen(pen(th.canopy, 1.7))
            p.drawArc(QRectF(c.x() - 15.5, c.y() - 15.5, 31, 31), 40 * 16, 110 * 16)

    # soft shadow
    p.setPen(Qt.PenStyle.NoPen)
    for dy, a in ((2.2, 0.05), (1.5, 0.07), (0.8, 0.10)):
        p.setBrush(QColor(0, 0, 0, int(a * 255)))
        p.drawPath(path.translated(0.5, dy))

    # white rim, then the ink, both with round joins
    p.setPen(pen(QColor(255, 255, 255), 5.6))
    p.setBrush(QBrush(QColor(255, 255, 255)))
    p.drawPath(path)
    p.setPen(pen(fill, 3.4))
    p.setBrush(QBrush(fill))
    p.drawPath(path)
    p.restore()


class CursorSheet(QWidget):
    """Design sheet: big view, then states in both inks on light and dark."""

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
        draw_cursor(p, 92, 90, 190, "idle")
        draw_text(p, QRectF(20, 350, 260, 30), "Divefall cursor", font(13, "semibold"), ink, (AF.AlignHCenter, AF.AlignVCenter))
        cells = [("Idle", "idle", "dark"), ("Driving", "busy", "canopy"), ("Press", "press", "dark")]
        themes = ((QColor(255, 255, 255), ink), (QColor(0x1D, 0x1F, 0x26), QColor(0xF3, 0xF4, 0xF7)))
        for row, (bg, fg) in enumerate(themes):
            for i, (name, state, ink_name) in enumerate(cells):
                r = QRectF(300 + i * 150, 20 + row * 200, 140, 180)
                rrect(p, r, 14, bg, QColor(0, 0, 0, 25), 1)
                draw_cursor(p, r.left() + 48, r.top() + 40, 56, state, ink_name)
                draw_text(p, QRectF(r.left(), r.bottom() - 36, r.width(), 24), name, font(12, "semibold"), fg, (AF.AlignHCenter, AF.AlignVCenter))
