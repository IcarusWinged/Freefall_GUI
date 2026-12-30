"""Line icons drawn with QPainter (the macOS app uses SF Symbols, which Windows
does not have, and icon fonts are not on every Windows install).

draw_icon(painter, "gear", rect, color) paints into rect on a 24 x 24 grid.
"""

from __future__ import annotations

import math

from .qt import QColor, QPainter, QPainterPath, QPen, QPointF, QRectF, Qt, QBrush
from .gfx import pen


def _line(p, x1, y1, x2, y2):
    p.drawLine(QPointF(x1, y1), QPointF(x2, y2))


def _poly(p, pts, close=False):
    path = QPainterPath(QPointF(*pts[0]))
    for x, y in pts[1:]:
        path.lineTo(x, y)
    if close:
        path.closeSubpath()
    p.drawPath(path)


def _circ(p, cx, cy, r):
    p.drawEllipse(QPointF(cx, cy), r, r)


def _gear(p, c):
    _circ(p, 12, 12, 7)
    _circ(p, 12, 12, 2.8)
    for i in range(8):
        a = math.radians(i * 45)
        _line(p, 12 + 7 * math.cos(a), 12 + 7 * math.sin(a), 12 + 10 * math.cos(a), 12 + 10 * math.sin(a))


def _mic(p, c):
    p.drawRoundedRect(QRectF(9, 3, 6, 11), 3, 3)
    p.drawArc(QRectF(5, 7, 14, 11), 180 * 16, 180 * 16)
    _line(p, 12, 18, 12, 21)
    _line(p, 8.5, 21, 15.5, 21)


def _mic_filled(p, c):
    p.save()
    p.setBrush(QBrush(c))
    p.drawRoundedRect(QRectF(9, 3, 6, 11), 3, 3)
    p.restore()
    p.drawArc(QRectF(5, 7, 14, 11), 180 * 16, 180 * 16)
    _line(p, 12, 18, 12, 21)
    _line(p, 8.5, 21, 15.5, 21)


def _check(p, c):
    _poly(p, [(5, 12.5), (10, 17.5), (19, 7)])


def _cross(p, c):
    _line(p, 6, 6, 18, 18)
    _line(p, 18, 6, 6, 18)


def _chev_l(p, c):
    _poly(p, [(15, 5), (8, 12), (15, 19)])


def _chev_r(p, c):
    _poly(p, [(9, 5), (16, 12), (9, 19)])


def _chev_d(p, c):
    _poly(p, [(5, 9), (12, 16), (19, 9)])


def _chev_ud(p, c):
    _poly(p, [(7, 10), (12, 5), (17, 10)])
    _poly(p, [(7, 14), (12, 19), (17, 14)])


def _shield(p, c):
    path = QPainterPath(QPointF(12, 3))
    path.lineTo(19, 6)
    path.lineTo(19, 12)
    path.cubicTo(19, 16.5, 15.5, 19.5, 12, 21)
    path.cubicTo(8.5, 19.5, 5, 16.5, 5, 12)
    path.lineTo(5, 6)
    path.closeSubpath()
    p.drawPath(path)


def _lock(p, c):
    p.drawRoundedRect(QRectF(5, 11, 14, 10), 2.5, 2.5)
    p.drawArc(QRectF(8, 3, 8, 10), 0, 180 * 16)
    _line(p, 8, 8, 8, 11)
    _line(p, 16, 8, 16, 11)


def _cpu(p, c):
    p.drawRoundedRect(QRectF(7, 7, 10, 10), 1.5, 1.5)
    for v in (10, 14):
        _line(p, v, 3, v, 7)
        _line(p, v, 17, v, 21)
        _line(p, 3, v, 7, v)
        _line(p, 17, v, 21, v)


def _info(p, c):
    _circ(p, 12, 12, 9)
    _line(p, 12, 11, 12, 17)
    p.save()
    p.setBrush(QBrush(c))
    _circ(p, 12, 7.6, 0.9)
    p.restore()


def _command(p, c):
    p.drawRect(QRectF(8, 8, 8, 8))
    for x, y in ((8, 8), (16, 8), (8, 16), (16, 16)):
        _circ(p, x, y, 2.6)


def _pointer(p, c):
    path = QPainterPath(QPointF(6, 4))
    for x, y in [(6, 18), (10, 14.5), (13, 21), (15.6, 19.8), (12.7, 13.4), (18, 13)]:
        path.lineTo(x, y)
    path.closeSubpath()
    p.drawPath(path)


def _screen_record(p, c):
    q = QPen(p.pen())
    q.setStyle(Qt.PenStyle.DashLine)
    p.save()
    p.setPen(q)
    p.drawRoundedRect(QRectF(3, 5, 18, 14), 2, 2)
    p.restore()
    p.save()
    p.setBrush(QBrush(c))
    _circ(p, 12, 12, 2.6)
    p.restore()


def _keyboard(p, c):
    p.drawRoundedRect(QRectF(2.5, 6, 19, 12), 2.5, 2.5)
    p.save()
    p.setBrush(QBrush(c))
    for x in (7, 10.5, 14, 17.5):
        _circ(p, x, 10, 0.8)
    for x in (8.5, 12, 15.5):
        _circ(p, x, 13.2, 0.8)
    p.restore()


def _hourglass(p, c):
    _line(p, 7, 3, 17, 3)
    _line(p, 7, 21, 17, 21)
    _poly(p, [(7.5, 3), (16.5, 3), (12, 12), (16.5, 21), (7.5, 21), (12, 12)], True)


def _play(p, c):
    p.save()
    p.setBrush(QBrush(c))
    _poly(p, [(8, 5), (19, 12), (8, 19)], True)
    p.restore()


def _speaker(p, c):
    _poly(p, [(4, 9.5), (8, 9.5), (13, 5.5), (13, 18.5), (8, 14.5), (4, 14.5)], True)
    p.drawArc(QRectF(11, 8, 8, 8), -50 * 16, 100 * 16)
    p.drawArc(QRectF(10, 5, 14, 14), -50 * 16, 100 * 16)


def _wave(p, c):
    for x, h in ((5, 4), (9, 9), (13, 14), (17, 8), (21, 3)):
        _line(p, x - 1, 12 - h / 2, x - 1, 12 + h / 2)


def _cloud(p, c):
    path = QPainterPath()
    path.addRoundedRect(QRectF(3, 12, 18, 7), 3.5, 3.5)
    path.addEllipse(QRectF(6.5, 6.5, 8, 8))
    path.addEllipse(QRectF(11.5, 8.5, 7, 7))
    p.drawPath(path.simplified())


def _globe(p, c):
    _circ(p, 12, 12, 9)
    p.drawEllipse(QPointF(12, 12), 4, 9)
    _line(p, 3, 12, 21, 12)


def _warn(p, c):
    _poly(p, [(12, 3.5), (21.5, 20), (2.5, 20)], True)
    _line(p, 12, 9.5, 12, 14.5)
    p.save()
    p.setBrush(QBrush(c))
    _circ(p, 12, 17.2, 0.9)
    p.restore()


def _warn_filled(p, c):
    p.save()
    p.setBrush(QBrush(c))
    p.setPen(pen(c, 1.2))
    _poly(p, [(12, 3.5), (21.5, 20), (2.5, 20)], True)
    p.restore()
    p.save()
    p.setPen(pen(QColor(255, 255, 255), 2.2))
    _line(p, 12, 9.5, 12, 14.2)
    p.setBrush(QBrush(QColor(255, 255, 255)))
    _circ(p, 12, 17.2, 0.9)
    p.restore()


def _circle(p, c):
    _circ(p, 12, 12, 9)


def _circle_dashed(p, c):
    q = QPen(p.pen())
    q.setStyle(Qt.PenStyle.DotLine)
    p.save()
    p.setPen(q)
    _circ(p, 12, 12, 9)
    p.restore()


def _circle_check(p, c):
    p.save()
    p.setBrush(QBrush(c))
    _circ(p, 12, 12, 10)
    p.restore()
    p.save()
    p.setPen(pen(QColor(255, 255, 255), 2.4))
    _poly(p, [(7.5, 12.5), (10.7, 15.7), (16.5, 9)])
    p.restore()


def _bubble_warn(p, c):
    p.drawRoundedRect(QRectF(3, 4, 18, 13), 4, 4)
    _poly(p, [(8, 17), (8, 21), (12.5, 17)])
    _line(p, 12, 7.5, 12, 11.5)
    p.save()
    p.setBrush(QBrush(c))
    _circ(p, 12, 14, 0.8)
    p.restore()


def _asterisk(p, c):
    for deg in (0, 60, 120):
        a = math.radians(deg + 90)
        _line(p, 12 - 8 * math.cos(a), 12 - 8 * math.sin(a), 12 + 8 * math.cos(a), 12 + 8 * math.sin(a))


def _triangle(p, c):
    p.save()
    p.setBrush(QBrush(c))
    _poly(p, [(12, 4), (21, 19.5), (3, 19.5)], True)
    p.restore()


def _desktop(p, c):
    p.drawRoundedRect(QRectF(3, 4, 18, 12), 2, 2)
    _line(p, 9, 20, 15, 20)
    _line(p, 12, 16, 12, 20)


def _building(p, c):
    p.drawRect(QRectF(6, 3, 12, 18))
    p.save()
    p.setBrush(QBrush(c))
    for y in (7, 11, 15):
        _circ(p, 10, y, 0.8)
        _circ(p, 14, y, 0.8)
    p.restore()


def _download(p, c):
    _circ(p, 12, 12, 9)
    _line(p, 12, 7, 12, 16)
    _poly(p, [(8.5, 12.8), (12, 16.3), (15.5, 12.8)])


def _search(p, c):
    _circ(p, 10.5, 10.5, 6.5)
    _line(p, 15.3, 15.3, 20.5, 20.5)


def _stop(p, c):
    p.save()
    p.setBrush(QBrush(c))
    p.drawRoundedRect(QRectF(7, 7, 10, 10), 2, 2)
    p.restore()


def _network(p, c):
    _circ(p, 12, 6, 2.5)
    _circ(p, 6, 18, 2.5)
    _circ(p, 18, 18, 2.5)
    _line(p, 11, 8.3, 7, 15.7)
    _line(p, 13, 8.3, 17, 15.7)
    _line(p, 8.5, 18, 15.5, 18)


def _keyboard_small(p, c):
    _keyboard(p, c)


def _plus(p, c):
    _line(p, 12, 5, 12, 19)
    _line(p, 5, 12, 19, 12)


def _minus(p, c):
    _line(p, 5, 12, 19, 12)


_ICONS = {
    "gear": _gear,
    "mic": _mic,
    "mic_filled": _mic_filled,
    "check": _check,
    "cross": _cross,
    "chevron_left": _chev_l,
    "chevron_right": _chev_r,
    "chevron_down": _chev_d,
    "chevron_updown": _chev_ud,
    "shield": _shield,
    "lock": _lock,
    "cpu": _cpu,
    "info": _info,
    "command": _command,
    "pointer": _pointer,
    "screen_record": _screen_record,
    "keyboard": _keyboard,
    "hourglass": _hourglass,
    "play": _play,
    "speaker": _speaker,
    "wave": _wave,
    "cloud": _cloud,
    "globe": _globe,
    "warn": _warn,
    "warn_filled": _warn_filled,
    "circle": _circle,
    "circle_dashed": _circle_dashed,
    "circle_check": _circle_check,
    "bubble_warn": _bubble_warn,
    "asterisk": _asterisk,
    "triangle": _triangle,
    "desktop": _desktop,
    "building": _building,
    "download": _download,
    "search": _search,
    "stop": _stop,
    "network": _network,
    "plus": _plus,
    "minus": _minus,
}


def draw_icon(p: QPainter, name: str, rect: QRectF, color: QColor, width: float = 2.0) -> None:
    fn = _ICONS.get(name)
    if fn is None:
        return
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.translate(rect.x(), rect.y())
    p.scale(rect.width() / 24.0, rect.height() / 24.0)
    p.setPen(pen(color, width))
    p.setBrush(Qt.BrushStyle.NoBrush)
    fn(p, color)
    p.restore()
