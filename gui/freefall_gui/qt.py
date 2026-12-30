"""One import point for Qt.

The whole GUI is written once and runs on PySide6 (default) or PyQt6.
Pick the binding with the FREEFALL_QT environment variable:

    FREEFALL_QT=pyside6   (default)
    FREEFALL_QT=pyqt6

Only fully scoped enums are used (Qt.AlignmentFlag.AlignLeft, never
Qt.AlignLeft) because PyQt6 requires them. Combine flags with flags().
"""

from __future__ import annotations

import os

_choice = os.environ.get("FREEFALL_QT", "pyside6").strip().lower()

if _choice in ("pyqt6", "pyqt"):
    from PyQt6 import QtCore, QtGui, QtWidgets

    Signal = QtCore.pyqtSignal
    Slot = QtCore.pyqtSlot
    BINDING = "PyQt6"
else:
    from PySide6 import QtCore, QtGui, QtWidgets

    Signal = QtCore.Signal
    Slot = QtCore.Slot
    BINDING = "PySide6"

Qt = QtCore.Qt
QRectF = QtCore.QRectF
QPointF = QtCore.QPointF
QRect = QtCore.QRect
QPoint = QtCore.QPoint
QSize = QtCore.QSize
QTimer = QtCore.QTimer
QEvent = QtCore.QEvent
QObject = QtCore.QObject

QColor = QtGui.QColor
QPainter = QtGui.QPainter
QPainterPath = QtGui.QPainterPath
QPen = QtGui.QPen
QBrush = QtGui.QBrush
QFont = QtGui.QFont
QFontMetricsF = QtGui.QFontMetricsF
QLinearGradient = QtGui.QLinearGradient
QRadialGradient = QtGui.QRadialGradient
QImage = QtGui.QImage
QPixmap = QtGui.QPixmap
QIcon = QtGui.QIcon
QPalette = QtGui.QPalette
QCursor = QtGui.QCursor
QTransform = QtGui.QTransform

QApplication = QtWidgets.QApplication
QWidget = QtWidgets.QWidget
QLabel = QtWidgets.QLabel
QFrame = QtWidgets.QFrame
QVBoxLayout = QtWidgets.QVBoxLayout
QHBoxLayout = QtWidgets.QHBoxLayout
QStackedLayout = QtWidgets.QStackedLayout
QScrollArea = QtWidgets.QScrollArea
QLineEdit = QtWidgets.QLineEdit
QAbstractButton = QtWidgets.QAbstractButton
QSizePolicy = QtWidgets.QSizePolicy
QMenu = QtWidgets.QMenu
QSystemTrayIcon = QtWidgets.QSystemTrayIcon

AF = Qt.AlignmentFlag
TF = Qt.TextFlag
Policy = QSizePolicy.Policy


def flags(*items) -> int:
    """Combine Qt flag enums into the plain int that QPainter.drawText takes.

    PyQt6 refuses `AlignmentFlag | TextFlag`; ints work in both bindings.
    """
    value = 0
    for item in items:
        value |= int(getattr(item, "value", item))
    return value


def make_app(argv=None):
    """The QApplication, created once, with one look on every Windows version."""
    import sys

    app = QApplication.instance() or QApplication(argv if argv is not None else sys.argv)
    app.setStyle("Fusion")
    app.setApplicationName("Freefall")
    return app
