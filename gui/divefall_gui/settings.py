"""Settings: 700 x 520, a sidebar and grouped forms. Port of SettingsView.swift."""

from __future__ import annotations

from .buddy import DropMark
from .gfx import draw_text, font, rrect
from .icons import draw_icon
from .qt import (
    AF,
    QAbstractButton,
    QColor,
    QCursor,
    QHBoxLayout,
    QPainter,
    QRectF,
    QStackedLayout,
    QVBoxLayout,
    QWidget,
    Policy,
    Qt,
    Signal,
)
from .theme import R_CARD, T_BODY, T_CALLOUT, T_CAPTION, T_MONO, T_TITLE, th, with_alpha
from .widgets import (
    Button,
    Card,
    Divider,
    Field,
    Group,
    Keycap,
    Picker,
    Row,
    Scroll,
    Segments,
    Slider,
    Stepper,
    Surface,
    Switch,
    Text,
    hbox,
    Icon,
    padded,
    link,
    vbox,
    wrap,
)

PANES = [
    ("General", "gear", "#8E9099"),
    ("Voice", "mic", None),
    ("Models", "cpu", "sky"),
    ("Safety", "shield", "hold"),
    ("Shortcuts", "command", "#8E9099"),
    ("Privacy", "lock", "landed"),
    ("About", "info", "#8E9099"),
]

W, H, SIDEBAR = 700, 520, 170


def _tile_color(spec):
    if spec is None:
        return th.canopy
    if spec.startswith("#"):
        return QColor(spec)
    return getattr(th, spec)


class SidebarItem(QAbstractButton):
    def __init__(self, title: str, icon: str, tile: str | None, selected: bool):
        super().__init__()
        self.title, self.icon, self.tile, self.selected = title, icon, tile, selected
        self.setFixedHeight(30)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))

    def paintEvent(self, _e) -> None:
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(self.rect())
        if self.selected:
            rrect(p, r, 7, with_alpha(th.ink, 0.10))
        tile = QRectF(8, 5, 20, 20)
        col = _tile_color(self.tile)
        col.setAlphaF(0.85)
        rrect(p, tile, 5, col)
        draw_icon(p, self.icon, QRectF(12, 9, 12, 12), QColor(255, 255, 255), 2.6)
        draw_text(p, QRectF(38, 0, r.width() - 40, r.height()), self.title, font(T_BODY, "medium" if self.selected else "regular"), th.ink)


class Settings(Surface):
    pane_changed = Signal(str)

    def __init__(self, model, pane: str = "General"):
        super().__init__("surface")
        self.m = model
        self.setFixedSize(W, H)
        self.setWindowTitle("Divefall Settings")
        self.pane = pane
        outer = QHBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        side = Surface("sidebar")
        side.setFixedWidth(SIDEBAR)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(8, 12, 8, 8)
        sl.setSpacing(2)
        for name, icon, tile in PANES:
            it = SidebarItem(name, icon, tile, name == pane)
            it.clicked.connect(lambda _c=False, n=name: self.show_pane(n))
            sl.addWidget(it)
        sl.addStretch(1)
        outer.addWidget(side)
        outer.addWidget(_VLine())
        self.body = QVBoxLayout()
        self.body.setContentsMargins(0, 0, 0, 0)
        self.body.setSpacing(0)
        outer.addLayout(self.body, 1)
        self._side = side
        self.show_pane(pane)

    def show_pane(self, name: str) -> None:
        self.pane = name
        for i, (n, *_r) in enumerate(PANES):
            self._side.layout().itemAt(i).widget().selected = n == name
            self._side.layout().itemAt(i).widget().update()
        while self.body.count():
            w = self.body.takeAt(0).widget()
            if w:
                w.setParent(None)
                w.deleteLater()
        self.body.addWidget(padded(Text(name, T_TITLE, "semibold"), 20, 16, 20, 0))
        inner = QWidget()
        lay = QVBoxLayout(inner)
        lay.setContentsMargins(20, 12, 20, 20)
        lay.setSpacing(18)
        for g in getattr(self, "pane_" + name.lower())():
            lay.addWidget(g)
        lay.addStretch(1)
        self.body.addWidget(Scroll(inner), 1)
        self.pane_changed.emit(name)

    # ---------------------------------------------------------- panes
    def pane_general(self):
        m = self.m
        g = Group("Behaviour")
        seg = Segments(["Dry-run", "Background", "Drive", "Guide"], ["Dry-run", "Background", "Drive", "Guide"].index(m.mode), "track", disabled=() if m.drive_allowed else (2,))
        seg.setFixedWidth(320)
        g.row("Input mode", seg)
        spd = wrap(hbox(Text("Careful", T_CAPTION, "medium", "ink3"), Slider(0.5, 150, 2), Text("Fast", T_CAPTION, "medium", "ink3"), spacing=8))
        g.row("Speed", spd, "Careful waits for the screen to settle after every step.")
        g.toggle("Show the buddy", None, True)
        g.toggle("Follow my cursor when idle", None, True)

        d = Group("Drawing on screen")
        d.toggle("Let Divefall draw on my screen", "Boxes, arrows, numbered steps, notes and written answers. Esc clears them; click one to dismiss it.", True)
        d.toggle("Let the model see its drawings", "On: the drawings are in the screenshots, so the model can check where it drew. Private mode never includes them.", False)
        ps = Segments(["Slow", "Normal", "Fast"], 1, "track")
        ps.setFixedWidth(220)
        d.row("Pointer speed", ps)

        s = Group("Startup")
        s.toggle("Open Divefall at login", None, False)
        s.toggle("Check for updates once a day", "Asks GitHub for a newer signed release and only tells you; nothing downloads without your OK.", False)

        b = Group("Setup")
        b.row("Onboarding", Button("Run onboarding again", "secondary"))
        return [g, d, s, self._safety_group(), self._brain_group(), b]

    def _safety_group(self) -> Group:
        s = Group("Safety")
        s.toggle("Ask before sending, deleting, paying or entering a password", "Off: Divefall asks only before quitting an app or closing a window or tab.", True)
        s.row("Countdown", wrap(hbox(Text("3 s", T_MONO, "regular", "ink2", mono=True), Stepper(3), spacing=8)), "How long a confirmation waits. If you don't choose Now, Divefall does not do it.")
        s.toggle("Allow Drive mode", "Drive uses your real mouse and keyboard. Press Esc twice to stop.", self.m.drive_allowed)
        s.row("Stop", Text("Esc twice, always on", T_BODY, "regular", "ink2"))
        tol = Segments(["Strict", "Normal", "Loose"], 1, "track")
        tol.setFixedWidth(240)
        s.row("Pointer tolerance", tol, "Normal allows a few pixels of drift. Used in Drive and Dry-run.")
        return s

    def _brain_group(self) -> Group:
        m = self.m
        g = Group("Brain")
        from .buddy import state_dot

        status = wrap(hbox(_DotLabel("Connected", "landed"), Field("ws://127.0.0.1:8765", mono=True, width=230), spacing=8))
        g.row("Brain", status)
        g.toggle("Start the brain automatically", "When nothing answers at a local brain URL, Divefall starts one with your model and keys.", True)
        prov = wrap(hbox(Picker(["OpenAI", "Anthropic", "Gemini", "OpenRouter", "DeepSeek", "Local", "Demo"], 0, 110), Field(m.model, mono=True, width=130), spacing=8))
        g.row("Provider and model", prov)
        g.note("Best planner in the benchmark for this provider: gpt-6.1-terra.")
        return g

    def pane_voice(self):
        v = Group("Voice")
        v.row("Microphone", Picker(["System default", "Microphone Array (Realtek)", "USB Headset"], 0, 220))
        v.row("Format", Text("24 kHz mono, 40 ms chunks", T_CALLOUT, "regular", "ink2", mono=True))
        v.note("The microphone opens while you hold the talk keys, and stays open while Live is on. A chosen microphone that is unplugged falls back to the system default.")
        s = Group("Speech to text")
        s.toggle("Voice stays on this PC", "Your speech is turned into text by a Whisper server on this PC (http://127.0.0.1:8000), never sent to a cloud service. The text of your request still goes to the model you picked. Live mode stays off while this is on.", False)
        s.row("Language", Picker(["English", "French", "Arabic", "Spanish", "German"], 0, 150))
        s.note("The language you speak. It goes to speech to text and tells the model how to read your request.")
        r = Group("Speech recognition")
        for name, size, note, state in [
            ("Parakeet v3", "640 MB", "Recommended. Fast and accurate on a CPU.", "In use"),
            ("Canary 180M Flash", "190 MB", "Smallest. Good for short commands.", "Download"),
            ("Whisper small", "480 MB", "Many languages.", "Download"),
            ("Whisper turbo", "1.6 GB", "Most accurate, slowest.", "Download"),
        ]:
            ctl = Button("Download", "secondary") if state == "Download" else Text("In use", T_CALLOUT, "semibold", "landed")
            r.row(f"{name}  ·  {size}", ctl, note)
        return [v, s, r]

    def pane_models(self):
        k = Group("API keys")
        k.row("Key", Picker(["OPENAI_API_KEY", "ANTHROPIC_API_KEY", "GEMINI_API_KEY", "OPENROUTER_API_KEY"], 0, 200, True))
        k.row("Saved in Credential Manager", Button("Replace", "secondary"))
        k.note("Keys stay in your Windows Credential Manager. Divefall hands the selected model's key (and the OpenAI key, for voice) only to the brain it starts on this PC, as that process's environment: never over the network, never to files or logs. Saving a key or changing the model restarts that brain.")
        return [self._brain_group(), k]

    def pane_safety(self):
        return [self._safety_group()]

    def pane_privacy(self):
        m = self.m
        a = Group("What leaves your PC")
        seg = Segments(["Whole screen", "Private mode: one app"], 0, "track")
        seg.setFixedWidth(300)
        a.row("Share", seg)
        a.note(m.sending_text + ".")
        a.note("Divefall sees your whole screen — not just one page or window — so it can work across apps, plus the text and controls of the app you ask Divefall to use, even when another window covers it, and your voice.")
        b = Group("What the model sees")
        b.toggle("Let the model see Divefall", "Off: the buddy, pills and popover are hidden from screen capture.", False)
        b.toggle("Hide password managers", "On: the visible part of 1Password, Bitwarden, KeePassXC, Dashlane, LastPass, Proton Pass and password prompt windows is black in every frame.", True)
        c = Group("Memory")
        c.toggle("Remember my recent tasks and preferences", "Kept only on this PC (readable by you alone). A short summary goes to the model you picked with each request.", True)
        c.row("Task", Text("Open Calculator", T_CALLOUT, "regular", "ink"))
        c.row("Preference", Text("Sign emails as Alex", T_CALLOUT, "regular", "ink"))
        c.row(None, Button("Clear memory", "secondary"))
        n = Group("Notes for one app")
        n.note("Instructions the model follows in one app only, such as how to sign emails in your mail app. They never turn confirmations off.")
        n.row("Outlook", Button("Remove", "secondary"), "Sign emails as Alex.")
        n.row("App", Picker(["Choose a running app", "Outlook", "Chrome", "Notepad"], 0, 180))
        n.row("Note", Field("", "One line, up to 200 characters", width=200))
        n.row(None, Button("Add note", "secondary"))
        p = Group("Permissions")
        p.row("Screen capture", _Perm(True))
        p.row("Accessibility (UI Automation)", _Perm(True))
        p.row("Microphone", _Perm(False, "Allow"))
        return [a, b, c, n, p]

    def pane_shortcuts(self):
        k = Group("Keys")
        k.row("Push to talk (hold)", wrap(hbox(Keycap("Ctrl+Space"), Button("Change", "secondary"), spacing=8)))
        k.row("Open the command box", wrap(hbox(Keycap(self.m.open_shortcut or "None"), Button("Change", "secondary"), spacing=8)))
        k.row("Stop everything", Keycap("Esc Esc"))
        k.row("Also stop with", wrap(hbox(Text("None", T_CALLOUT, "regular", "ink3"), Button("Set", "secondary"), spacing=8)))
        k.row("Confirm / cancel", wrap(hbox(Keycap("Return"), Keycap("Esc"), spacing=6)))
        k.note("Esc twice always stops everything and cannot be changed. Shortcuts Windows already uses (Win+L, Alt+Tab, Print Screen and others) are refused.")
        return [k]

    def pane_about(self):
        a = Group()
        info = wrap(hbox(DropMark(36), wrap(vbox(Text("Divefall", T_TITLE, "semibold"), Text("Version 0.5.0. Open source, model-agnostic.", T_CALLOUT, "regular", "ink2"), spacing=2)), "stretch", spacing=12))
        a.add(padded(info))
        s = Group("Something not working?")
        s.row(None, Button("Copy a report", "secondary"))
        s.note("The report holds versions, the model name, permissions and timings. It never holds screenshots, typed text, keys or your requests.")
        return [a, s]


class _VLine(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedWidth(1)

    def paintEvent(self, _e) -> None:
        QPainter(self).fillRect(self.rect(), th.hairline)


class _DotLabel(QWidget):
    def __init__(self, text, color):
        super().__init__()
        from .widgets import Dot

        lay = hbox(Dot(color, 6), Text(text, T_CAPTION, "medium", "ink2"), spacing=5)
        self.setLayout(lay)


class _Perm(QWidget):
    def __init__(self, ok: bool, button: str = "Open"):
        super().__init__()
        parts = [Icon("circle_check" if ok else "warn_filled", "landed" if ok else "hold", 13),
                 Text("Allowed" if ok else "Not allowed", T_CALLOUT, "medium", "ink2")]
        if not ok:
            parts.append(Button(button, "secondary"))
        self.setLayout(hbox(*parts, spacing=6))
