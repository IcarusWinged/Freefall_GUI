"""App icon: the Divefall cursor on a canopy tile. app_icon() for the window, IconSheet for shots."""

from __future__ import annotations

from .cursor import draw_cursor
from .gfx import diag_gradient
from .qt import QColor, QIcon, QPainter, QPen, QPixmap, QRectF, QWidget, Qt


def paint_icon(p: QPainter, size: float) -> None:
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r = QRectF(0, 0, size, size)
    p.setPen(Qt.PenStyle.NoPen)
    from .qt import QBrush

    p.setBrush(QBrush(diag_gradient(r, [QColor(0x2B, 0xD9, 0xC8), QColor(0x13, 0x7C, 0xD8), QColor(0x0A, 0x38, 0x8C)])))
    p.drawRoundedRect(r, size * 0.225, size * 0.225)
    draw_cursor(p, size * 0.30, size * 0.17, size * 0.56, "idle", QColor(255, 255, 255))
    # a dive: two ripples under the cursor
    p.setBrush(Qt.BrushStyle.NoBrush)
    for i, a in enumerate((150, 90)):
        c = QColor(255, 255, 255, a)
        p.setPen(QPen(c, max(1.0, size * 0.028), Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        w = size * (0.34 + 0.16 * i)
        p.drawArc(QRectF(size * 0.5 - w / 2, size * 0.74 + i * size * 0.07, w, size * 0.10), 200 * 16, 140 * 16)


def app_icon() -> QIcon:
    ic = QIcon()
    for s in (16, 24, 32, 48, 64, 128, 256):
        pm = QPixmap(s, s)
        pm.fill(Qt.GlobalColor.transparent)
        p = QPainter(pm)
        paint_icon(p, s)
        p.end()
        ic.addPixmap(pm)
    return ic


class IconSheet(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedSize(560, 300)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0xF2, 0xF3, 0xF5))
        p.save()
        p.translate(24, 24)
        paint_icon(p, 252)
        p.restore()
        x = 300
        for s in (96, 64, 40, 24, 16):
            p.save()
            p.translate(x, 150 - s / 2 if s > 24 else 130)
            paint_icon(p, s)
            p.restore()
            x += s + 14
