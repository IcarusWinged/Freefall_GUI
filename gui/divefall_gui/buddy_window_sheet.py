"""Shot scene: the floating buddy window rendered in each state on a fake desktop."""

from __future__ import annotations

from . import model as M
from .buddy_window import BuddyWindow
from .gfx import rrect
from .qt import QColor, QPainter, QRectF, QWidget
from .theme import th


class BuddyWindowSheet(QWidget):
    STATES = [("idle", M.idle), ("listening", M.listening), ("working", M.working), ("waiting", M.waiting), ("error", M.unreachable)]

    def __init__(self):
        super().__init__()
        self.setFixedSize(760, 220)
        self._shots = []
        for name, make in self.STATES:
            w = BuddyWindow(make(), follow=False)
            w.show()
            self._shots.append((name, w.snapshot()))
            w._timer.stop()
            w.close()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), QColor(0x2B, 0x2F, 0x3A) if th.dark else QColor(0xE9, 0xEC, 0xF1))
        x = 24
        for name, pm in self._shots:
            p.drawPixmap(x, 40, pm)
            p.setPen(QColor(255, 255, 255) if th.dark else QColor(0x16, 0x17, 0x1A))
            p.drawText(QRectF(x - 8, 150, 140, 24), 0x84, name)
            x += 146
