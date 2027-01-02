"""The ask box that opens from the buddy: click the buddy, type, Enter."""

from __future__ import annotations

from .buddy import PAD, floating_surface
from .qt import QEvent, QHBoxLayout, QPoint, QRectF, QPainter, QWidget, Qt, Signal
from .widgets import Field


class AskBubble(QWidget):
    submitted = Signal(str)

    def __init__(self):
        super().__init__()
        self.setWindowFlags(Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setWindowTitle("Divefall ask")
        self.edit = Field("", "Ask Divefall to do something", width=300)
        self.edit.returnPressed.connect(self._send)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(PAD + 8, PAD + 6, PAD + 8, PAD + 6)
        lay.addWidget(self.edit)
        self.adjustSize()

    def popup(self, near: QPoint) -> None:
        self.move(near.x(), near.y() + 40)
        self.show()
        self.raise_()
        self.activateWindow()
        self.edit.setFocus()

    def _send(self) -> None:
        text = self.edit.text().strip()
        self.edit.clear()
        self.hide()
        if text:
            self.submitted.emit(text)

    def keyPressEvent(self, e) -> None:
        if e.key() == Qt.Key.Key_Escape:
            self.hide()
        else:
            super().keyPressEvent(e)

    def changeEvent(self, e) -> None:
        if e.type() == QEvent.Type.ActivationChange and not self.isActiveWindow() and self.isVisible():
            self.hide()
        super().changeEvent(e)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        floating_surface(p, QRectF(PAD, PAD, self.width() - 2 * PAD, self.height() - 2 * PAD), 14)
