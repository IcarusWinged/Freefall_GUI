"""The connector: a WebSocket client for the Freefall brain (protocol v1).

It is GUI only. It never acts on the computer: computer.commands are answered with
bad_command, and a confirm.request is shown to the user and answered from the UI.
The socket runs on its own thread; frames cross to the GUI thread as a Qt signal,
so the model is only ever touched on the GUI thread. Same code for PySide6 and PyQt6."""

from __future__ import annotations

import asyncio
import json
import threading

from . import model as M
from .protocol import DEFAULT_URL, MODE_WIRE, Effect, Reducer, envelope, session_create
from .qt import Signal, QObject


class BrainLink(QObject):
    frame = Signal(str)  # worker -> GUI thread
    changed = Signal()  # the model changed
    confirm_asked = Signal(str, str, float)  # confirm_id, summary, seconds
    drive_asked = Signal(str, str)  # request_id, summary
    sent = Signal(str)  # every frame we send (stress harness, logging)

    def __init__(self, url: str = DEFAULT_URL, mode: str = "dry-run", model: M.AppModel | None = None, reconnect: bool = True):
        super().__init__()
        self.url, self.mode, self.reconnect = url, mode, reconnect
        self.reducer = Reducer(model)
        self.reducer.model.mode = next((k for k, v in MODE_WIRE.items() if v == mode), "Dry-run")
        self.applied = 0
        self.bad_frames = 0
        self._loop: asyncio.AbstractEventLoop | None = None
        self._out: asyncio.Queue | None = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self.frame.connect(self._on_frame)

    @property
    def model(self) -> M.AppModel:
        return self.reducer.model

    # ---- lifecycle
    def start(self) -> None:
        self._thread = threading.Thread(target=self._run, name="brain-link", daemon=True)
        self._thread.start()

    def close(self) -> None:
        self._stop.set()
        if self._loop:
            try:
                self._loop.call_soon_threadsafe(lambda: self._out.put_nowait(None))
            except RuntimeError:
                pass
        if self._thread:
            self._thread.join(timeout=3)

    # ---- GUI -> brain
    def _post(self, text: str) -> None:
        self.sent.emit(text)
        if self._loop and self._out is not None:
            try:
                self._loop.call_soon_threadsafe(self._out.put_nowait, text)
            except RuntimeError:  # the socket thread is gone: drop, the reconnect sends a fresh session
                pass

    def send(self, type_: str, data: dict | None = None) -> None:
        self._post(envelope(type_, data, self.reducer.session))

    def ask(self, text: str) -> None:
        self.send("input.text.append", {"text": text})

    def answer_confirm(self, confirm_id: str, approved: bool) -> None:
        self.send("confirm.reply", {"confirm_id": confirm_id, "approved": approved})
        self.reducer.model.activity = "working" if approved else "idle"
        self.changed.emit()

    def answer_drive(self, request_id: str, approved: bool) -> None:
        self.send("drive.reply", {"request_id": request_id, "approved": approved})

    def stop_task(self) -> None:
        for key in list(self.reducer.tasks):
            self.send("task.finish", {"task_id": key})

    # ---- worker thread
    def _run(self) -> None:
        asyncio.run(self._main())

    async def _main(self) -> None:
        from websockets.asyncio.client import connect

        self._loop = asyncio.get_running_loop()
        self._out = asyncio.Queue()
        delay = 0.5
        while not self._stop.is_set():
            try:
                async with connect(self.url, max_size=None, open_timeout=5, ping_interval=20) as ws:
                    delay = 0.5
                    first = envelope("session.create", session_create(self.mode), None)
                    self.sent.emit(first)
                    await ws.send(first)
                    rx = asyncio.ensure_future(self._reader(ws))
                    tx = asyncio.ensure_future(self._writer(ws))
                    done, pending = await asyncio.wait({rx, tx}, return_when=asyncio.FIRST_COMPLETED)
                    for t in pending:
                        t.cancel()
                    for t in done:
                        t.result()
            except Exception as e:  # noqa: BLE001 - any socket error is a reconnect
                self.frame.emit(json.dumps({"type": "_link.down", "data": {"note": f"Divefall could not reach the Freefall brain at {self.url}. {type(e).__name__}"}}))
            if self._stop.is_set() or not self.reconnect:
                break
            await asyncio.sleep(delay)
            delay = min(delay * 2, 8)

    async def _reader(self, ws) -> None:
        async for msg in ws:
            if isinstance(msg, str):
                self.frame.emit(msg)

    async def _writer(self, ws) -> None:
        while True:
            text = await self._out.get()
            if text is None:
                await ws.close()
                return
            await ws.send(text)

    # ---- GUI thread
    def _on_frame(self, text: str) -> None:
        try:
            env = json.loads(text)
            type_, data = env["type"], env.get("data") or {}
        except (ValueError, KeyError, TypeError):
            self.bad_frames += 1
            return
        if type_ == "_link.down":
            self.reducer.disconnected(data.get("note", "Disconnected"))
            self.changed.emit()
            return
        self.applied += 1
        for fx in self.reducer.apply(type_, data, env.get("session")):
            self._effect(fx)
        self.changed.emit()

    def _effect(self, fx: Effect) -> None:
        if fx.kind == "reply":
            self.send(fx.type, fx.data)
        elif fx.kind == "confirm":
            self.confirm_asked.emit(fx.id, fx.summary, fx.seconds)
        elif fx.kind == "drive":
            self.drive_asked.emit(fx.id, fx.summary)
