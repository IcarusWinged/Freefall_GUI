"""First-run onboarding: Agent, What is sent, Permissions, Voice, Practice.
Port of OnboardingView.swift, OnboardingAgentStep.swift, OnboardingVoiceStep.swift,
OnboardingArt.swift and ShareView.swift. 760 x 620: a sky band with art on top,
the step's controls below, Back / Continue at the bottom."""

from __future__ import annotations

from .buddy import draw_buddy
from .gfx import capsule, circle, diag_gradient, draw_text, font, rrect, shadow, text_width
from .icons import draw_icon
from .qt import (
    AF,
    QColor,
    QHBoxLayout,
    QLinearGradient,
    QPainter,
    QRectF,
    QVBoxLayout,
    QWidget,
    Policy,
    Qt,
    Signal,
)
from .theme import ALTITUDE, T_BODY, T_CALLOUT, T_CAPTION, th, with_alpha
from .widgets import (
    Button,
    Card,
    Divider,
    Field,
    Icon,
    Keycap,
    Picker,
    ProgressBar,
    Scroll,
    Segments,
    StatusTag,
    Surface,
    Switch,
    Text,
    hbox,
    padded,
    vbox,
    wrap,
)

W, H, SKY_H = 760, 620, 190
STEPS = ["Agent", "What is sent", "Permissions", "Voice", "Practice"]
TITLES = [
    ("Pick the agent that does the work", "Use an account already signed in on this PC, or paste a key."),
    ("See what leaves this PC", "Check this once. It is the same list Settings shows later."),
    ("Three permissions, and why", "Freefall asks Windows for only what it needs to see and act."),
    ("Say it instead of typing it", "Hold the keys, speak, let go. Speech to text can stay on this PC."),
    ("Watch it do one thing", "A practice directory. Freefall searches it while you watch."),
]

WHITE = QColor(255, 255, 255)
INK = QColor(0x15, 0x17, 0x1C)
INK2 = QColor(0x50, 0x55, 0x5F)
LINE = QColor(0xD5, 0xD8, 0xDE)
ORANGE = QColor(0xC9, 0x3C, 0x12)
GREEN = QColor(0x13, 0x7A, 0x50)


def _chip(p: QPainter, x: float, y: float, text: str, icon: str | None = None, on: bool = False) -> float:
    f = font(13, "semibold")
    w = text_width(text, f) + 26 + (18 if icon else 0) + (18 if on else 0)
    r = QRectF(x, y, w, 32)
    shadow(p, r, 16, 6, 3, 0.12)
    capsule(p, r, QColor(255, 255, 255, 255 if on else 224), ORANGE if on else None, 2)
    tx = x + 13
    if icon:
        draw_icon(p, icon, QRectF(tx, y + 10, 12, 12), INK, 2.6)
        tx += 18
    draw_text(p, QRectF(tx, y, w, 32), text, f, INK)
    if on:
        draw_icon(p, "circle_check", QRectF(x + w - 26, y + 10, 12, 12), ORANGE, 2)
    return w


def _mini_window(p: QPainter, r: QRectF) -> None:
    shadow(p, r, 10, 14, 8, 0.16)
    rrect(p, r, 10, WHITE)
    for i, c in enumerate((0xFF5F57, 0xFEBC2E, 0x28C840)):
        circle(p, r.left() + 14 + i * 13, r.top() + 13, 4, QColor((c >> 16) & 255, (c >> 8) & 255, c & 255))


class SkyArt(QWidget):
    """The gradient band with the step's picture. `step` 0..4."""

    def __init__(self, step: int, recipients=("OpenAI",), private_app: str | None = None, granted=(True, True, False), phase: str = "done"):
        super().__init__()
        self.step, self.recipients, self.private_app = step, list(recipients), private_app
        self.granted, self.phase = granted, phase
        self.setFixedHeight(SKY_H)
        self.setSizePolicy(Policy.Expanding, Policy.Fixed)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(self.rect())
        stops = [QColor((c >> 16) & 255, (c >> 8) & 255, c & 255) for c in ALTITUDE]
        g = QLinearGradient(r.topLeft(), r.bottomLeft())
        for i, c in enumerate(stops):
            g.setColorAt(i / (len(stops) - 1), c)
        p.fillRect(r, g)
        cx, cy = r.width() / 2, r.height() / 2
        [self._agent, self._share, self._perms, self._voice, self._practice][self.step](p, cx, cy)

    def _agent(self, p, cx, cy):
        x = cx - 250
        for text, icon, on in (("ChatGPT", "bubble_warn", True), ("Claude", "asterisk", False), ("OpenAI key", "lock", False)):
            x += _chip(p, x, cy - 16, text, icon, on) + 14

    def _share(self, p, cx, cy):
        x0 = cx - 230
        win = QRectF(x0, cy - 56, 190, 112)
        if self.private_app:
            rrect(p, QRectF(x0 - 46, cy - 74, 150, 96), 10, QColor(0, 0, 0, 209))
            rrect(p, QRectF(x0 + 62, cy - 30, 120, 80), 10, QColor(0, 0, 0, 209))
        _mini_window(p, win)
        rrect(p, QRectF(win.left() + 10, win.top() + 28, 56, 72), 5, QColor(0, 0, 0, 15))
        for i, w in enumerate((96, 80, 104, 60)):
            capsule(p, QRectF(win.left() + 76, win.top() + 32 + i * 12, w, 5), QColor(0, 0, 0, 26))
        label = f"Only {self.private_app}" if self.private_app else "Your screen"
        f = font(12, "bold")
        lw = text_width(label, f) + 18
        capsule(p, QRectF(win.center().x() - lw / 2, win.bottom() + 8, lw, 22), WHITE, LINE, 1)
        draw_text(p, QRectF(win.center().x() - lw / 2, win.bottom() + 8, lw, 22), label, f, INK, (AF.AlignHCenter, AF.AlignVCenter))
        for i in range(5):
            circle(p, x0 + 214 + i * 11, cy, 2.5, QColor(255, 255, 255, 230))
        draw_icon(p, "play", QRectF(x0 + 268, cy - 6, 12, 12), WHITE, 2)
        y = cy - 16 * max(1, len(self.recipients[:3])) - 4 * (len(self.recipients[:3]) - 1) / 1 if self.recipients else cy - 16
        if not self.recipients:
            _chip(p, x0 + 296, cy - 16, "This PC only", "desktop", True)
        for i, name in enumerate(self.recipients[:3]):
            _chip(p, x0 + 296, cy - 36 + i * 40, name, "building")

    def _perms(self, p, cx, cy):
        for i, (icon, word) in enumerate((("pointer", "Act"), ("screen_record", "See"), ("mic", "Hear"))):
            x = cx - 150 + i * 104
            r = QRectF(x, cy - 52, 78, 78)
            shadow(p, r, 20, 10, 5, 0.14)
            rrect(p, r, 20, WHITE)
            draw_icon(p, icon, QRectF(x + 24, cy - 28, 30, 30), INK, 2.2)
            on = self.granted[i]
            circle(p, r.right() - 3, r.top() + 3, 10, WHITE)
            draw_icon(p, "circle_check" if on else "circle_dashed", QRectF(r.right() - 13, r.top() - 7, 20, 20), GREEN if on else INK2, 2.4)
            f = font(13, "bold")
            lw = text_width(word, f) + 18
            capsule(p, QRectF(x + 39 - lw / 2, cy + 34, lw, 22), QColor(255, 255, 255, 230))
            draw_text(p, QRectF(x + 39 - lw / 2, cy + 34, lw, 22), word, f, INK, (AF.AlignHCenter, AF.AlignVCenter))

    def _voice(self, p, cx, cy):
        x = cx - 130
        for text in ("Ctrl", "Space"):
            f = font(15, "semibold")
            w = max(48, text_width(text, f) + 28)
            r = QRectF(x, cy - 24, w, 44)
            p.fillRect(QRectF(x + 2, cy - 22, w - 4, 46), QColor(0, 0, 0, 24))
            rrect(p, r, 10, WHITE, LINE, 1)
            draw_text(p, r, text, f, INK, (AF.AlignHCenter, AF.AlignVCenter))
            x += w + 12
        for i, h in enumerate((10, 22, 34, 18, 28, 12, 20, 8)):
            capsule(p, QRectF(x + 30 + i * 12, cy - h / 2 - 2, 6, h), QColor(255, 255, 255, 235))

    def _practice(self, p, cx, cy):
        card = QRectF(cx - 190, 22, 380, 126)
        shadow(p, card, 12, 18, 10, 0.18)
        rrect(p, card, 12, WHITE)
        for i, c in enumerate((0xFF5F57, 0xFEBC2E, 0x28C840)):
            circle(p, card.left() + 20 + i * 14, card.top() + 20, 4.5, QColor((c >> 16) & 255, (c >> 8) & 255, c & 255))
        draw_text(p, QRectF(card.left() + 66, card.top() + 10, 200, 20), "Practice: Directory", font(13, "semibold"), INK)
        typed = self.phase in ("typing", "pressSearch", "done")
        field = QRectF(card.left() + 16, card.top() + 42, 230, 28)
        active = self.phase in ("clickField", "typing")
        rrect(p, field, 7, WHITE, ORANGE if active else LINE, 2 if active else 1)
        draw_text(p, QRectF(field.left() + 26, field.top(), 190, 28), "Jev" if typed else "Search people", font(13), INK if typed else INK2)
        draw_icon(p, "search", QRectF(field.left() + 9, field.top() + 8, 12, 12), INK2, 2.4)
        btn = QRectF(field.right() + 8, field.top(), 76, 28)
        rrect(p, btn, 7, QColor(0xEE, 0xF0, 0xF3), ORANGE if self.phase == "pressSearch" else LINE, 2 if self.phase == "pressSearch" else 1)
        draw_text(p, btn, "Search", font(13, "semibold"), INK, (AF.AlignHCenter, AF.AlignVCenter))
        res = "Results for Jev: Jev Lindqvist" if self.phase == "done" else "No search yet"
        draw_text(p, QRectF(card.left() + 16, card.top() + 82, 340, 24), res, font(12, mono=True), INK2)
        target = {"idle": (card.right() + 90, 116), "asked": (card.right() + 90, 116), "clickField": (field.center().x(), field.center().y()),
                  "typing": (field.center().x(), field.center().y()), "pressSearch": (btn.right() - 14, btn.center().y()), "done": (btn.right() - 14, btn.center().y())}[self.phase]
        draw_buddy(p, {"idle": "idle", "asked": "thinking", "done": "done"}.get(self.phase, "working"), target[0] - 4, target[1] - 4, 1.4)
        if self.phase in ("clickField", "typing", "pressSearch"):
            cap = {"clickField": "Click the search field", "typing": "Type “Jev”", "pressSearch": "Press Search"}[self.phase]
            f = font(12, "semibold")
            w = text_width(cap, f) + 20
            capsule(p, QRectF(target[0] + 30, target[1] + 22, w, 26), ORANGE)
            draw_text(p, QRectF(target[0] + 30, target[1] + 22, w, 26), cap, f, WHITE, (AF.AlignHCenter, AF.AlignVCenter))


class Onboarding(Surface):
    finished = Signal()

    def __init__(self, model, step: int = 0, **art):
        super().__init__("ob_surface")
        self.m, self.step, self.art = model, step, art
        self.setFixedSize(W, H)
        self.setWindowTitle("Welcome to Freefall")
        self.root = QVBoxLayout(self)
        self.root.setContentsMargins(0, 0, 0, 0)
        self.root.setSpacing(0)
        self.build()

    def build(self) -> None:
        from .widgets import clear_layout

        clear_layout(self.root)
        self.root.addWidget(SkyArt(self.step, **self.art))
        # progress dots
        dots = hbox(*[_Dot(i, self.step) for i in range(5)], "stretch", spacing=8)
        head = QVBoxLayout()
        head.setContentsMargins(28, 14, 28, 0)
        head.setSpacing(4)
        head.addLayout(dots)
        title, sub = TITLES[self.step]
        head.addSpacing(4)
        head.addWidget(Text(title, 22, "bold", "ob_ink"))
        head.addWidget(Text(sub, T_BODY, "regular", "ob_ink2", wrap=True))
        self.root.addWidget(wrap(head))
        inner = QWidget()
        il = QVBoxLayout(inner)
        il.setContentsMargins(28, 12, 28, 12)
        il.setSpacing(12)
        [self.agent, self.share, self.permissions, self.voice, self.practice][self.step](il)
        il.addStretch(1)
        self.root.addWidget(Scroll(inner), 1)
        self.root.addWidget(Divider("ob_line"))
        back = Button("Back", "ob_text")
        back.setEnabled(self.step > 0)
        last = self.step == 4
        nxt = Button("Finish" if last else "Continue", "ob_primary")
        nxt.clicked.connect(self.next)
        self.root.addWidget(padded(wrap(hbox(back, "stretch", Text(f"Step {self.step + 1} of 5", T_CAPTION, "medium", "ob_ink2"), 14, nxt, spacing=8)), 28, 12, 28, 12))

    def next(self) -> None:
        if self.step < 4:
            self.step += 1
            self.art = {}
            self.build()
        else:
            self.finished.emit()

    # ----------------------------------------------------------- steps
    def _list_card(self, rows) -> Card:
        card = Card("ob_card", "ob_line", 1, 14, margins=(0, 0, 0, 0), spacing=0)
        for i, row in enumerate(rows):
            if i:
                card.lay.addWidget(Divider("ob_line", 14))
            card.lay.addWidget(row)
        return card

    def _row(self, icon, title, detail, right, selected=False, extra=None) -> QWidget:
        w = QWidget()
        text = vbox(wrap(hbox(Text(title, T_BODY, "semibold", "ob_ink"), Text(extra, T_CALLOUT, "regular", "ob_ink2") if extra else None, spacing=6)),
                    Text(detail, T_CALLOUT, "regular", "ob_ink2", wrap=True), spacing=2)
        lay = hbox(Icon(icon, "ob_accent_text" if selected else "ob_ink2", 16, 2.2), wrap(text), "stretch", right, spacing=12, margins=(12, 9, 12, 9))
        w.setLayout(lay)
        return w

    def agent(self, lay) -> None:
        lay.addWidget(Text("Signed in on this PC", 15, "semibold", "ob_ink"))
        rows = [
            self._row("bubble_warn", "ChatGPT", "Uses your ChatGPT plan through Codex. No API key.", Text("Selected", T_CALLOUT, "semibold", "ob_accent_text"), True, "Signed in on this PC"),
            self._row("asterisk", "Claude", "Uses your Claude account through the Claude CLI.", Button("Use Claude", "ob_secondary"), False, "Signed in on this PC"),
        ]
        lay.addWidget(self._list_card(rows))
        lay.addWidget(Text("Data goes to OpenAI", T_CALLOUT, "semibold", "ob_ink"))
        lay.addWidget(Text("Freefall only asks each tool whether it is signed in. It never opens their sign-in files.", T_CAPTION, "regular", "ob_ink2", wrap=True))
        lay.addWidget(Button("▸  Configure manually", "ob_text"))
        lay.addWidget(Button("Just looking? Use the Demo model", "ob_accent"))

    def share(self, lay) -> None:
        lay.addWidget(Text("Freefall sends to OpenAI (gpt-6.1-terra):", T_BODY, "semibold", "ob_ink"))
        rows = [
            self._row("screen_record", "Your whole screen", "A screenshot of every window, with password managers blacked out.", None),
            self._row("keyboard", "What you ask", "The text of your request, or your voice if speech stays in the cloud.", None),
            self._row("lock", "Never sent", "Keys, files, history, and what you type into password fields.", None),
        ]
        lay.addWidget(self._list_card(rows))
        sw = Switch(False, "ob")
        lay.addWidget(wrap(hbox(wrap(vbox(Text("Private mode: share one app only", T_BODY, "semibold", "ob_ink"), Text("Multi-app tasks need whole-screen sharing.", T_CALLOUT, "regular", "ob_ink2"), spacing=2)), "stretch", sw, spacing=12)))
        self.agree = Button("Share whole screen & keep going", "ob_primary")
        lay.addWidget(self.agree)

    def permissions(self, lay) -> None:
        rows = [
            self._row("pointer", "Act", "Lets Freefall click and type in other apps (UI Automation).", StatusTag(True, "Allowed")),
            self._row("screen_record", "See", "Lets Freefall capture your screen to read what is on it.", StatusTag(True, "Allowed")),
            self._row("mic", "Hear", "Lets Freefall listen while you hold the talk keys.", Button("Allow", "ob_secondary")),
        ]
        lay.addWidget(self._list_card(rows))
        lay.addWidget(Text("Each one is checked live. Change them any time in Windows Settings > Privacy.", T_CALLOUT, "regular", "ob_ink2", wrap=True))

    def voice(self, lay) -> None:
        keys = hbox(Text("Hold", 17, "semibold", "ob_ink"), Keycap("Ctrl", ob=True), Text("+", 17, "regular", "ob_ink2"), Keycap("Space", ob=True), Text("to talk, in any app.", 17, "semibold", "ob_ink"), "stretch", spacing=10)
        lay.addWidget(wrap(keys))
        lay.addWidget(Text("Speech to text", 15, "semibold", "ob_ink"))
        rows = []
        for name, size, note, state in (("Parakeet v3", "640 MB", "Fast and accurate on a CPU.", "dl"), ("Whisper small", "480 MB", "Many languages.", "btn"), ("Whisper turbo", "1.6 GB", "Most accurate, slowest.", "btn")):
            if state == "dl":
                right = Button("Cancel", "ob_secondary")
                detail = wrap(hbox(ProgressBar(0.42, 180), Text("Downloading 42%", T_CALLOUT, "regular", "ob_ink2"), "stretch", spacing=8))
            else:
                right, detail = Button("Download", "ob_secondary"), Text(note, T_CALLOUT, "regular", "ob_ink2")
            w = QWidget()
            w.setLayout(hbox(Icon("wave", "ob_ink2", 15), wrap(vbox(wrap(hbox(Text(name, T_BODY, "semibold", "ob_ink"), Text(("Recommended · " if name.startswith("Para") else "") + size, T_CALLOUT, "regular", "ob_ink2"), spacing=6)), detail, spacing=2)), "stretch", right, spacing=12, margins=(12, 8, 12, 8)))
            rows.append(w)
        cloud = QWidget()
        cloud.setLayout(hbox(Icon("cloud", "ob_ink2", 15), wrap(vbox(Text("Cloud", T_BODY, "semibold", "ob_ink"), Text("No download. Your voice goes with your request, to the companies you agreed to.", T_CALLOUT, "regular", "ob_ink2", wrap=True), spacing=2)), "stretch", Button("Use", "ob_secondary"), spacing=12, margins=(12, 8, 12, 8)))
        rows.append(cloud)
        lay.addWidget(self._list_card(rows))
        lay.addWidget(Text("Nothing downloads until you pick a model. You can continue without one and pick it later in Settings > Voice.", T_CALLOUT, "regular", "ob_ink2", wrap=True))

    def practice(self, lay) -> None:
        lay.addWidget(Text("Say or type: “Search the directory for Jev”. Then watch the Drop click, type and press Search for you.", T_BODY, "regular", "ob_ink", wrap=True))
        lay.addWidget(wrap(hbox(Button("Start the practice", "ob_secondary"), Button("Skip", "ob_text"), "stretch", spacing=10)))
        lay.addWidget(Text("Practice never touches your real apps.", T_CALLOUT, "regular", "ob_ink2"))


class _Dot(QWidget):
    def __init__(self, i: int, current: int):
        super().__init__()
        self.i, self.cur = i, current
        self.setFixedSize(26 if i == current else 8, 8)

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        capsule(p, QRectF(self.rect()), th.ob_action if self.i <= self.cur else th.ob_line)
