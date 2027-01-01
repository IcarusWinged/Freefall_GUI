"""Reusable widgets: the port of Components.swift and OnboardingStyle.swift.

Everything is custom painted so that PySide6 and PyQt6 render identically and
the look matches the SwiftUI original (rounded cards, hairlines, the Canopy
accent) instead of the stock Windows controls.
"""

from __future__ import annotations

from .gfx import (
    capsule,
    circle,
    draw_text,
    elide,
    font,
    pen,
    rrect,
    shadow,
    text_width,
    vgradient,
)
from .icons import draw_icon
from .qt import (
    AF,
    QAbstractButton,
    QBrush,
    QColor,
    QCursor,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QPainter,
    QPalette,
    QPointF,
    QRectF,
    QScrollArea,
    QSize,
    QVBoxLayout,
    QWidget,
    Policy,
    Qt,
    Signal,
)
from .theme import (
    R_BUTTON,
    R_CARD,
    R_SEGMENT,
    T_BODY,
    T_CALLOUT,
    T_CAPTION,
    T_LABEL,
    T_MONO,
    th,
    with_alpha,
)


# ---------------------------------------------------------------- helpers
def css(c: QColor) -> str:
    return f"rgba({c.red()},{c.green()},{c.blue()},{c.alphaF():.3f})"


def resolve(color) -> QColor:
    """A token name ("ink2") or a QColor."""
    return getattr(th, color) if isinstance(color, str) else QColor(color)


def clear_layout(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        w = item.widget()
        if w is not None:
            w.setParent(None)
            w.deleteLater()
        elif item.layout() is not None:
            clear_layout(item.layout())


def fit_height(widget: QWidget, width: int) -> None:
    """Give a fixed-width widget the height its wrapped text needs."""
    lay = widget.layout()
    if lay is None:
        return
    lay.activate()
    h = lay.totalHeightForWidth(width) if lay.hasHeightForWidth() else lay.sizeHint().height()
    h = max(h, lay.minimumSize().height())
    widget.setFixedSize(width, h)


def hbox(*items, spacing: int = 8, margins=(0, 0, 0, 0)) -> QHBoxLayout:
    lay = QHBoxLayout()
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    for it in items:
        if it is None:
            continue
        if it == "stretch":
            lay.addStretch(1)
        elif isinstance(it, int):
            lay.addSpacing(it)
        else:
            lay.addWidget(it)
    return lay


def vbox(*items, spacing: int = 0, margins=(0, 0, 0, 0)) -> QVBoxLayout:
    lay = QVBoxLayout()
    lay.setContentsMargins(*margins)
    lay.setSpacing(spacing)
    for it in items:
        if it is None:
            continue
        if it == "stretch":
            lay.addStretch(1)
        elif isinstance(it, int):
            lay.addSpacing(it)
        elif isinstance(it, QWidget):
            lay.addWidget(it)
        else:
            lay.addLayout(it)
    return lay


def wrap(layout) -> QWidget:
    w = QWidget()
    w.setLayout(layout)
    return w


# ------------------------------------------------------------------ text
class Text(QLabel):
    """A label in the app's type scale, coloured by token."""

    def __init__(
        self,
        text: str = "",
        px: float = T_BODY,
        weight: str = "regular",
        color="ink",
        mono: bool = False,
        wrap: bool = False,
        align=None,
        parent=None,
    ) -> None:
        super().__init__(text, parent)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setFont(font(px, weight, mono))
        self.setWordWrap(wrap)
        self.set_color(color)
        self.setSizePolicy(Policy.Preferred if not wrap else Policy.Expanding, Policy.Minimum)
        if align is not None:
            self.setAlignment(align)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, False)

    def set_color(self, color) -> None:
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.WindowText, resolve(color))
        self.setPalette(pal)


class ElidedText(QWidget):
    """One line that is cut with an ellipsis instead of widening its parent."""

    def __init__(self, text, px=T_BODY, weight="regular", color="ink", mono=False, mode=Qt.TextElideMode.ElideRight):
        super().__init__()
        self._text, self._f, self._color, self._mode = text, font(px, weight, mono), color, mode
        self.setSizePolicy(Policy.Expanding, Policy.Fixed)
        self.setFixedHeight(int(self._f.pixelSize() * 1.5))
        self.setMinimumWidth(20)

    def sizeHint(self) -> QSize:
        return QSize(int(text_width(self._text, self._f)) + 2, self.height())

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(self.rect())
        draw_text(p, r, elide(self._text, self._f, r.width(), self._mode), self._f, resolve(self._color))


class Dot(QWidget):
    def __init__(self, color="canopy", size: int = 6):
        super().__init__()
        self._color, self._size = color, size
        self.setFixedSize(size, size)

    def set_color(self, color) -> None:
        self._color = color
        self.update()

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        circle(p, self._size / 2, self._size / 2, self._size / 2, resolve(self._color))


class Divider(QWidget):
    def __init__(self, color="hairline", inset: int = 0):
        super().__init__()
        self._color, self._inset = color, inset
        self.setFixedHeight(1)
        self.setSizePolicy(Policy.Expanding, Policy.Fixed)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.fillRect(QRectF(self._inset, 0, self.width() - self._inset, 1), resolve(self._color))


class Surface(QWidget):
    """A window or panel with a flat token background."""

    def __init__(self, bg="surface", parent=None):
        super().__init__(parent)
        self._bg = bg
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.fillRect(self.rect(), resolve(self._bg))


class Card(QFrame):
    """A rounded panel: sunken fill, optional coloured border or accent bar."""

    def __init__(
        self,
        fill="surface_sunken",
        stroke=None,
        stroke_width: float = 1.0,
        radius: float = R_CARD,
        margins=(10, 10, 10, 10),
        spacing: int = 8,
        accent_bar=None,
    ):
        super().__init__()
        self._fill, self._stroke, self._sw, self._r, self._bar = fill, stroke, stroke_width, radius, accent_bar
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(*margins)
        self.lay.setSpacing(spacing)
        self.setSizePolicy(Policy.Expanding, Policy.Minimum)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        r = QRectF(self.rect())
        rrect(p, r, self._r, resolve(self._fill), resolve(self._stroke) if self._stroke else None, self._sw)
        if self._bar:
            rrect(p, QRectF(0, 14, 4, r.height() - 28), 2, resolve(self._bar))


# --------------------------------------------------------------- buttons
class Button(QAbstractButton):
    """primary | secondary | link | ob_primary | ob_secondary | ob_text | ob_accent | pill | pill_fill"""

    def __init__(self, text: str, kind: str = "secondary", icon: str | None = None, color=None, parent=None):
        super().__init__(parent)
        self.setText(text)
        self.kind, self.icon_name, self._color = kind, icon, color
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setSizePolicy(Policy.Fixed, Policy.Fixed)

    # (font px, weight, pad x, height)
    _SPEC = {
        "primary": (12.5, "semibold", 12, 28),
        "secondary": (12.5, "medium", 12, 28),
        "link": (T_CALLOUT, "regular", 0, 18),
        "ob_primary": (13, "bold", 20, 38),
        "ob_secondary": (13, "semibold", 16, 36),
        "ob_text": (13, "medium", 4, 30),
        "ob_accent": (13, "medium", 4, 30),
        "pill": (T_LABEL, "semibold", 9, 22),
        "pill_fill": (T_LABEL, "semibold", 9, 22),
    }

    def _spec(self):
        return self._SPEC[self.kind]

    def sizeHint(self) -> QSize:
        px, weight, padx, h = self._spec()
        w = text_width(self.text(), font(px, weight)) + padx * 2
        if self.icon_name:
            w += 14 + 6
        return QSize(int(w + 1), h)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        px, weight, padx, _h = self._spec()
        f = font(px, weight)
        r = QRectF(self.rect())
        down, on = self.isDown(), self.isEnabled()
        k = self.kind
        text_color = th.ink
        if k == "primary":
            p.setOpacity(1.0 if on else 0.5)
            shadow(p, r.adjusted(2, 2, -2, -2), R_BUTTON, 4, 2, 0.35 * 0.6)
            bottom = th.canopy_deep if down else th.canopy
            rrect(p, r, R_BUTTON, vgradient(r, [(0, th.canopy_hi), (1, bottom)]))
            text_color = QColor(0, 0, 0)
        elif k == "secondary":
            p.setOpacity((0.7 if down else 1.0) if on else 0.5)
            rrect(p, r, R_BUTTON, th.surface, th.hairline_strong, 1)
        elif k == "link":
            p.setOpacity((0.6 if down else 1.0) if on else 0.5)
            text_color = resolve(self._color or "ink2")
        elif k == "ob_primary":
            p.setOpacity((0.85 if down else 1.0) if on else 0.45)
            rrect(p, r, 10, th.ob_action)
            text_color = th.ob_action_text
        elif k == "ob_secondary":
            p.setOpacity((0.75 if down else 1.0) if on else 0.45)
            rrect(p, r, 10, th.ob_card, th.ob_line, 1)
            text_color = th.ob_ink
        elif k in ("ob_text", "ob_accent"):
            p.setOpacity((0.6 if down else 1.0) if on else 0.45)
            text_color = th.ob_accent_text if k == "ob_accent" else th.ob_ink2
        else:  # pill, pill_fill
            col = resolve(self._color or "ink")
            if k == "pill_fill":
                capsule(p, r, with_alpha(th.ink, 0.14 if down else 0.07))
            text_color = col
        x = padx
        if self.icon_name:
            draw_icon(p, self.icon_name, QRectF(x, (r.height() - 14) / 2, 14, 14), text_color, 2.4)
            x += 14 + 6
        draw_text(p, QRectF(x, 0, r.width() - x, r.height()), self.text(), f, text_color, (AF.AlignLeft, AF.AlignVCenter))


def link(text: str, color=None) -> Button:
    return Button(text, "link", color=color)


class IconButton(QAbstractButton):
    def __init__(self, icon: str, size: int = 24, glyph: int = 13, color="ink2"):
        super().__init__()
        self._icon, self._glyph, self._color = icon, glyph, color
        self.setFixedSize(size, size)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setOpacity(0.6 if self.isDown() else 1.0)
        g = self._glyph
        draw_icon(p, self._icon, QRectF((self.width() - g) / 2, (self.height() - g) / 2, g, g), resolve(self._color), 2.0)


class Switch(QAbstractButton):
    """kind 'canopy' (Settings, 32 x 19) or 'ob' (onboarding, 38 x 22)."""

    def __init__(self, checked: bool = False, kind: str = "canopy"):
        super().__init__()
        self.kind = kind
        self.setCheckable(True)
        self.setChecked(checked)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedSize(*((32, 19) if kind == "canopy" else (38, 22)))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        on = self.isChecked()
        if self.kind == "canopy":
            track = th.canopy if on else with_alpha(th.ink, 0.12)
            pad, d = 1, 17
        else:
            track = th.ob_action if on else th.ob_line
            pad, d = 2, 18
        p.setOpacity(1.0 if self.isEnabled() else 0.5)
        capsule(p, QRectF(0, 0, w, h), track)
        x = w - d - pad if on else pad
        knob = QRectF(x, (h - d) / 2, d, d)
        shadow(p, knob, d / 2, 2, 0.5, 0.2)
        circle(p, knob.center().x(), knob.center().y(), d / 2, QColor(255, 255, 255))


class Segments(QWidget):
    """Mode picker.  kind 'track': sunken track, white selected segment (ModeSegments).
    kind 'pill': separate capsules with a check on the chosen one (OBSegments)."""

    changed = Signal(int)

    def __init__(self, options: list[str], index: int = 0, kind: str = "track", disabled=(), min_segment: int = 70):
        super().__init__()
        self.options, self.index, self.kind, self.disabled = options, index, kind, set(disabled)
        self._min = min_segment
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        if kind == "track":
            self.setSizePolicy(Policy.Expanding, Policy.Fixed)
            self.setFixedHeight(28)
        else:
            self.setSizePolicy(Policy.Fixed, Policy.Fixed)
            self.setFixedHeight(32)

    def _pill_widths(self) -> list[float]:
        f = font(T_CALLOUT, "semibold")
        return [text_width(o, f) + 24 + (15 if i == self.index else 0) for i, o in enumerate(self.options)]

    def sizeHint(self) -> QSize:
        if self.kind == "track":
            f = font(12, "semibold")
            seg = max(self._min, max(text_width(o, f) for o in self.options) + 20)
            return QSize(int(seg * len(self.options) + 4 + 2 * (len(self.options) - 1)), 28)
        return QSize(int(sum(self._pill_widths()) + 4 * (len(self.options) - 1)), 32)

    def _rects(self) -> list[QRectF]:
        n = len(self.options)
        if self.kind == "track":
            seg = (self.width() - 4 - 2 * (n - 1)) / n
            return [QRectF(2 + i * (seg + 2), 2, seg, 24) for i in range(n)]
        out, x = [], 0.0
        for w in self._pill_widths():
            out.append(QRectF(x, 1, w, 30))
            x += w + 4
        return out

    def set_index(self, i: int) -> None:
        self.index = i
        self.updateGeometry()
        self.update()

    def mousePressEvent(self, e) -> None:
        pos = e.position() if hasattr(e, "position") else QPointF(e.pos())
        for i, r in enumerate(self._rects()):
            if r.contains(pos) and i not in self.disabled:
                self.set_index(i)
                self.changed.emit(i)
                return

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        rects = self._rects()
        if self.kind == "track":
            rrect(p, QRectF(self.rect()), 9, th.surface_sunken)
            for i, (o, r) in enumerate(zip(self.options, rects)):
                sel, dis = i == self.index, i in self.disabled
                if sel:
                    shadow(p, r, R_SEGMENT, 1.5, 1, 0.08)
                    rrect(p, r, R_SEGMENT, th.surface)
                f = font(12, "semibold" if sel else "regular")
                draw_text(p, r, o, f, th.ink3 if dis else th.ink, (AF.AlignHCenter, AF.AlignVCenter))
        else:
            for i, (o, r) in enumerate(zip(self.options, rects)):
                sel = i == self.index
                capsule(p, r, th.ob_action if sel else th.ob_surface, None if sel else th.ob_line, 1)
                col = th.ob_action_text if sel else th.ob_ink
                f = font(T_CALLOUT, "semibold" if sel else "regular")
                tx = r.left() + 12
                if sel:
                    draw_icon(p, "check", QRectF(tx, r.center().y() - 5, 10, 10), col, 3.2)
                    tx += 15
                draw_text(p, QRectF(tx, r.top(), r.right() - tx, r.height()), o, f, col)


class Keycap(QWidget):
    """A key as a small rounded box. ob=True is the larger onboarding style."""

    def __init__(self, text: str, lit: bool = False, ob: bool = False, small: bool = False):
        super().__init__()
        self.text, self.lit, self.ob, self.small = text, lit, ob, small
        self.setSizePolicy(Policy.Fixed, Policy.Fixed)
        self._f = self._font()
        w = text_width(text, self._f)
        if ob:
            self.setFixedSize(int(max(32 if small else 44, w + (14 if small else 24))), 26 if small else 40 + 2)
        else:
            self.setFixedSize(int(w + 12), 20)

    def _font(self):
        if self.ob:
            return font(12 if self.small else 15, "semibold")
        return font(T_MONO, "regular", mono=True)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        if self.ob:
            h = self.height() - 2
            r = QRectF(0, 0, self.width(), h)
            p.fillRect(QRectF(2, 2, self.width() - 4, h), with_alpha(QColor(0, 0, 0), 0.08))
            rrect(p, r, 9, th.ob_surface, th.ob_line, 1)
            draw_text(p, r, self.text, self._f, th.ob_ink, (AF.AlignHCenter, AF.AlignVCenter))
        else:
            r = QRectF(self.rect())
            rrect(p, r, 5, th.surface, th.canopy if self.lit else th.hairline_strong, 1.5 if self.lit else 1)
            draw_text(p, r, self.text, self._f, th.ink2, (AF.AlignHCenter, AF.AlignVCenter))


def paint_step_glyph(p: QPainter, status: str, phase: float = 1.0) -> None:
    """The 16 x 16 step glyph at the painter's origin."""
    p.save()
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    if status == "done":
        circle(p, 8, 8, 8, th.canopy_soft)
        draw_icon(p, "check", QRectF(4, 4, 8, 8), th.canopy, 3.6)
    elif status == "active":
        circle(p, 8, 8, 8, th.canopy_soft)
        p.setOpacity(0.5 + 0.5 * phase)
        circle(p, 8, 8, 3, th.canopy)
    elif status == "waiting":
        circle(p, 8, 8, 6, None, th.hold, 2)
    elif status == "todo":
        circle(p, 8, 8, 6.25, None, th.ink3, 1)
    elif status == "failed":
        circle(p, 8, 8, 8, with_alpha(th.cutaway, 0.14))
        draw_icon(p, "cross", QRectF(4.5, 4.5, 7, 7), th.cutaway, 3.6)
    p.restore()


class StepGlyph(QWidget):
    """16 pt status glyph: done, active, waiting, todo, failed."""

    def __init__(self, status: str = "done", phase: float = 0.0):
        super().__init__()
        self.status, self.phase = status, phase
        self.setFixedSize(16, 16)

    def paintEvent(self, _e) -> None:
        paint_step_glyph(QPainter(self), self.status, self.phase)


class StatusTag(QWidget):
    """'Allowed' with a check, or 'Not yet' with an empty circle (OBStatusTag)."""

    def __init__(self, on: bool, on_text: str = "On", off_text: str = "Off"):
        super().__init__()
        self.on, self.text = on, on_text if on else off_text
        self._f = font(T_CALLOUT, "semibold")
        self.setFixedSize(int(text_width(self.text, self._f)) + 10 * 2 + 18, 26)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        col = th.ob_ok if self.on else th.ob_ink2
        capsule(p, QRectF(self.rect()), th.ob_surface, th.ob_ok if self.on else th.ob_line, 1)
        draw_icon(p, "circle_check" if self.on else "circle", QRectF(10, 5.5, 15, 15), col, 2.2)
        draw_text(p, QRectF(30, 0, self.width() - 30, self.height()), self.text, self._f, col)


class ProgressBar(QWidget):
    def __init__(self, value: float, width: int = 180):
        super().__init__()
        self.value = value
        self.setFixedSize(width, 6)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        capsule(p, QRectF(self.rect()), th.ob_line)
        capsule(p, QRectF(0, 0, self.width() * max(0.0, min(1.0, self.value)), 6), th.ob_action)


class Slider(QWidget):
    changed = Signal(float)

    def __init__(self, value: float = 0.5, width: int = 150, steps: int | None = None):
        super().__init__()
        self.value, self.steps = value, steps
        self.setFixedSize(width, 20)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def _set_from_x(self, x: float) -> None:
        v = max(0.0, min(1.0, (x - 8) / max(1, self.width() - 16)))
        if self.steps:
            v = round(v * self.steps) / self.steps
        self.value = v
        self.update()
        self.changed.emit(v)

    def mousePressEvent(self, e) -> None:
        self._set_from_x(e.position().x() if hasattr(e, "position") else e.pos().x())

    def mouseMoveEvent(self, e) -> None:
        self._set_from_x(e.position().x() if hasattr(e, "position") else e.pos().x())

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        cy, x = self.height() / 2, 8 + (self.width() - 16) * self.value
        capsule(p, QRectF(8, cy - 2, self.width() - 16, 4), with_alpha(th.ink, 0.12))
        capsule(p, QRectF(8, cy - 2, x - 8, 4), th.canopy)
        knob = QRectF(x - 8, cy - 8, 16, 16)
        shadow(p, knob, 8, 2, 1, 0.25)
        circle(p, x, cy, 8, QColor(255, 255, 255), th.hairline_strong, 0.8)


class Stepper(QWidget):
    changed = Signal(int)

    def __init__(self, value: int = 3, lo: int = 1, hi: int = 10):
        super().__init__()
        self.value, self.lo, self.hi = value, lo, hi
        self.setFixedSize(16, 24)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def mousePressEvent(self, e) -> None:
        y = e.position().y() if hasattr(e, "position") else e.pos().y()
        v = self.value + (1 if y < self.height() / 2 else -1)
        self.value = max(self.lo, min(self.hi, v))
        self.update()
        self.changed.emit(self.value)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        rrect(p, QRectF(self.rect()), 5, th.surface, th.hairline_strong, 1)
        draw_icon(p, "chevron_updown", QRectF(2.5, 4, 11, 16), th.ink2, 3.0)


class Picker(QWidget):
    """A drop-down that looks like a macOS pop-up button; opens a QMenu."""

    changed = Signal(int)

    def __init__(self, options: list[str], index: int = 0, width: int | None = None, mono: bool = False):
        super().__init__()
        self.options, self.index, self.mono = options, index, mono
        f = font(T_BODY if not mono else T_CALLOUT, "regular", mono)
        w = width or int(max((text_width(o, f) for o in options), default=60) + 40)
        self.setFixedSize(w, 24)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def set_index(self, i: int) -> None:
        self.index = i
        self.update()

    def mousePressEvent(self, _e) -> None:
        menu = QMenu(self)
        for i, o in enumerate(self.options):
            act = menu.addAction(o)
            act.triggered.connect(lambda _checked=False, i=i: (self.set_index(i), self.changed.emit(i)))
        menu.exec(self.mapToGlobal(self.rect().bottomLeft()))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(self.rect())
        rrect(p, r, 6, th.surface, th.hairline_strong, 1)
        f = font(T_BODY if not self.mono else T_CALLOUT, "regular", self.mono)
        txt = elide(self.options[self.index] if self.options else "", f, r.width() - 34)
        draw_text(p, QRectF(9, 0, r.width() - 30, r.height()), txt, f, th.ink)
        draw_icon(p, "chevron_updown", QRectF(r.width() - 20, 6, 12, 12), th.ink2, 2.6)


class Field(QLineEdit):
    """A text or key field in the app's look."""

    def __init__(self, text: str = "", placeholder: str = "", mono: bool = False, secure: bool = False, width: int | None = None):
        super().__init__(text)
        self.setPlaceholderText(placeholder)
        self.setFont(font(T_CALLOUT if mono else T_BODY, "regular", mono))
        if secure:
            self.setEchoMode(QLineEdit.EchoMode.Password)
        self.setFixedHeight(26)
        if width:
            self.setFixedWidth(width)
        self.setStyleSheet(
            f"QLineEdit{{background:{css(th.surface)};border:1px solid {css(th.hairline_strong)};"
            f"border-radius:6px;padding:0 8px;color:{css(th.ink)};"
            f"selection-background-color:{css(th.canopy)};selection-color:black;}}"
            f"QLineEdit:focus{{border:1.5px solid {css(with_alpha(th.canopy, 0.7))};}}"
        )
        pal = self.palette()
        pal.setColor(QPalette.ColorRole.PlaceholderText, th.ink3)
        self.setPalette(pal)


class Scroll(QScrollArea):
    """A transparent scroll area with a thin scroll bar."""

    def __init__(self, inner: QWidget):
        super().__init__()
        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setWidget(inner)
        inner.setAutoFillBackground(False)
        self.viewport().setAutoFillBackground(False)
        thumb = css(with_alpha(th.ink, 0.25))
        self.setStyleSheet(
            "QScrollArea{background:transparent;border:none;}"
            "QScrollArea>QWidget>QWidget{background:transparent;}"
            "QScrollBar:vertical{background:transparent;width:8px;margin:2px 1px;}"
            f"QScrollBar::handle:vertical{{background:{thumb};border-radius:3px;min-height:24px;}}"
            "QScrollBar::add-line:vertical,QScrollBar::sub-line:vertical{height:0;}"
            "QScrollBar::add-page:vertical,QScrollBar::sub-page:vertical{background:transparent;}"
        )


class SectionHeader(QWidget):
    def __init__(self, text: str, trailing: QWidget | None = None):
        super().__init__()
        lay = hbox(Text(text, T_CAPTION, "medium", "ink3"), "stretch", trailing, spacing=6)
        self.setLayout(lay)
        self.setSizePolicy(Policy.Expanding, Policy.Fixed)


# ---------------------------------------------------------- settings forms
class Row(QWidget):
    """label (+ detail) on the left, a control on the right."""

    def __init__(self, label: str | None = None, control: QWidget | None = None, detail: str | None = None, detail_color="ink2"):
        super().__init__()
        left = QVBoxLayout()
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(2)
        if label:
            left.addWidget(Text(label, T_BODY, "regular", "ink", wrap=True))
        if detail:
            left.addWidget(Text(detail, T_CALLOUT, "regular", detail_color, wrap=True))
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 9, 12, 9)
        lay.setSpacing(12)
        lay.addLayout(left, 1)
        if control is not None:
            lay.addWidget(control, 0, AF.AlignVCenter)
        self.setSizePolicy(Policy.Expanding, Policy.Minimum)


class Group(QWidget):
    """A titled, rounded group of rows (a grouped Form section)."""

    def __init__(self, title: str | None = None):
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(6)
        if title:
            head = Text(title, T_CAPTION, "medium", "ink3")
            head.setContentsMargins(4, 0, 0, 0)
            outer.addWidget(head)
        self.card = Card("surface", "hairline", 1, R_CARD, margins=(0, 0, 0, 0), spacing=0)
        outer.addWidget(self.card)
        self._count = 0
        self.setSizePolicy(Policy.Expanding, Policy.Minimum)

    def add(self, widget: QWidget) -> QWidget:
        if self._count:
            self.card.lay.addWidget(Divider("hairline", 12))
        self.card.lay.addWidget(widget)
        self._count += 1
        return widget

    def row(self, label=None, control=None, detail=None, detail_color="ink2") -> Row:
        return self.add(Row(label, control, detail, detail_color))

    def toggle(self, title: str, detail: str | None = None, on: bool = False) -> Switch:
        sw = Switch(on, "canopy")
        self.add(Row(title, sw, detail))
        return sw

    def note(self, text: str, color="ink2") -> QWidget:
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(12, 8, 12, 9)
        lay.addWidget(Text(text, T_CALLOUT, "regular", color, wrap=True))
        return self.add(box)


class Icon(QWidget):
    """A line icon as a widget."""

    def __init__(self, name: str, color="ink2", size: int = 12, width: float = 2.2):
        super().__init__()
        self._n, self._c, self._s, self._w = name, color, size, width
        self.setFixedSize(size + 2, size + 2)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        draw_icon(p, self._n, QRectF(1, 1, self._s, self._s), resolve(self._c), self._w)


def padded(widget: QWidget, l: int = 12, t: int = 10, r: int = 12, b: int = 10) -> QWidget:
    box = QWidget()
    lay = QVBoxLayout(box)
    lay.setContentsMargins(l, t, r, b)
    lay.addWidget(widget)
    return box
