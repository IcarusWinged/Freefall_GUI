"""Small painting helpers shared by every widget."""

from __future__ import annotations

import math

from .qt import (
    AF,
    QBrush,
    QColor,
    QFont,
    QFontMetricsF,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QPointF,
    QRectF,
    Qt,
    TF,
    flags,
)
from .theme import MONO, SANS, with_alpha

_WEIGHTS = {
    "regular": QFont.Weight.Normal,
    "medium": QFont.Weight.Medium,
    "semibold": QFont.Weight.DemiBold,
    "bold": QFont.Weight.Bold,
    "heavy": QFont.Weight.ExtraBold,
}


def font(px: float, weight: str = "regular", mono: bool = False, rounded: bool = False) -> QFont:
    f = QFont()
    f.setFamilies(MONO if mono else SANS)
    f.setPixelSize(int(round(px)))
    f.setWeight(_WEIGHTS.get(weight, QFont.Weight.Normal))
    f.setHintingPreference(QFont.HintingPreference.PreferNoHinting)
    return f


def text_width(text: str, f: QFont) -> float:
    return QFontMetricsF(f).horizontalAdvance(text)


def text_height(f: QFont) -> float:
    return QFontMetricsF(f).height()


def draw_text(
    p: QPainter,
    rect: QRectF,
    text: str,
    f: QFont,
    color: QColor,
    align=(AF.AlignLeft, AF.AlignVCenter),
    wrap: bool = False,
) -> None:
    p.save()
    p.setFont(f)
    p.setPen(color)
    items = list(align) + ([TF.TextWordWrap] if wrap else [])
    p.drawText(rect, flags(*items), text)
    p.restore()


def elide(text: str, f: QFont, width: float, mode=Qt.TextElideMode.ElideRight) -> str:
    return QFontMetricsF(f).elidedText(text, mode, width)


def pen(color: QColor, width: float = 1.0, cap=Qt.PenCapStyle.RoundCap, join=Qt.PenJoinStyle.RoundJoin) -> QPen:
    q = QPen(color)
    q.setWidthF(width)
    q.setCapStyle(cap)
    q.setJoinStyle(join)
    return q


def rrect(
    p: QPainter,
    rect: QRectF,
    radius: float,
    fill=None,
    stroke: QColor | None = None,
    sw: float = 1.0,
) -> None:
    """Rounded rectangle; strokes are drawn inside the rect like SwiftUI's overlay stroke."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    r = QRectF(rect)
    if stroke is not None:
        r = r.adjusted(sw / 2, sw / 2, -sw / 2, -sw / 2)
    p.setPen(pen(stroke, sw) if stroke is not None else Qt.PenStyle.NoPen)
    p.setBrush(QBrush(fill) if fill is not None else Qt.BrushStyle.NoBrush)
    p.drawRoundedRect(r, max(0.0, radius - (sw / 2 if stroke is not None else 0)), max(0.0, radius - (sw / 2 if stroke is not None else 0)))
    p.restore()


def capsule(p: QPainter, rect: QRectF, fill=None, stroke: QColor | None = None, sw: float = 1.0) -> None:
    rrect(p, rect, min(rect.width(), rect.height()) / 2, fill, stroke, sw)


def circle(p: QPainter, cx: float, cy: float, r: float, fill=None, stroke: QColor | None = None, sw: float = 1.0) -> None:
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(pen(stroke, sw) if stroke is not None else Qt.PenStyle.NoPen)
    p.setBrush(QBrush(fill) if fill is not None else Qt.BrushStyle.NoBrush)
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.restore()


def shadow(p: QPainter, rect: QRectF, radius: float, blur: float = 9, dy: float = 6, alpha: float = 0.16) -> None:
    """A soft drop shadow made of stacked translucent rounded rects."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(Qt.PenStyle.NoPen)
    steps = max(4, int(blur))
    for i in range(steps, 0, -1):
        grow = blur * i / steps
        a = alpha * (1 - i / (steps + 1)) ** 2 / steps * 2.2
        p.setBrush(QColor(0, 0, 0, max(0, min(255, int(a * 255)))))
        r = QRectF(rect).adjusted(-grow, -grow + dy, grow, grow + dy)
        p.drawRoundedRect(r, radius + grow, radius + grow)
    p.restore()


def vgradient(rect: QRectF, stops: list[tuple[float, QColor]], horizontal: bool = False) -> QLinearGradient:
    g = QLinearGradient(rect.topLeft(), rect.topRight() if horizontal else rect.bottomLeft())
    for pos, col in stops:
        g.setColorAt(pos, col)
    return g


def diag_gradient(rect: QRectF, colors: list[QColor]) -> QLinearGradient:
    g = QLinearGradient(rect.topLeft(), rect.bottomRight())
    n = len(colors) - 1
    for i, c in enumerate(colors):
        g.setColorAt(i / n if n else 0, c)
    return g


def hatch(p: QPainter, rect: QRectF, stripe: QColor, wash_alpha: float = 0.25) -> None:
    """Amber diagonal stripes for time spent waiting on a confirmation."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    clip = QPainterPath()
    clip.addRoundedRect(rect, 2, 2)
    p.setClipPath(clip)
    p.fillRect(rect, with_alpha(stripe, wash_alpha))
    p.setPen(pen(stripe, 1.6, Qt.PenCapStyle.FlatCap))
    x = rect.left() - rect.height()
    while x < rect.right():
        p.drawLine(QPointF(x, rect.bottom()), QPointF(x + rect.height(), rect.top()))
        x += 4
    p.restore()


def polar(cx: float, cy: float, r: float, deg: float) -> QPointF:
    a = math.radians(deg)
    return QPointF(cx + r * math.cos(a), cy + r * math.sin(a))
