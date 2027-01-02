"""The hands: Divefall is only the GUI, so a request from the buddy or the popover is run by the
Freefall client for this OS (freefall-windows / freefall-linux) as a child process. Its output
drives the buddy: blue idle, working while it runs, amber if it needs you, red on an error."""

from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import sys
import threading

from . import model as M
from .qt import QObject, Signal

DEFAULT_CMD = "freefall-windows" if sys.platform == "win32" else "freefall-linux"


class Hands(QObject):
    line = Signal(str)
    finished = Signal(int, str)

    def __init__(self, cmd: str | None, brain_url: str, mode: str = "dry-run", private: str | None = None, accept_hosted: bool = False):
        super().__init__()
        self.cmd = shlex.split(cmd or DEFAULT_CMD, posix=os.name != "nt")
        self.brain_url, self.mode, self.private, self.accept = brain_url, mode, private, accept_hosted
        self.proc: subprocess.Popen | None = None
        self.last = ""

    def available(self) -> bool:
        return bool(self.cmd) and (shutil.which(self.cmd[0]) is not None or os.path.exists(self.cmd[0]))

    @property
    def running(self) -> bool:
        return self.proc is not None and self.proc.poll() is None

    def run(self, text: str) -> bool:
        if self.running or not text.strip():
            return False
        args = [*self.cmd, "--brain", self.brain_url, "--mode", self.mode]
        if self.private:
            args += ["--private", self.private]
        if self.accept:
            args += ["--yes"]  # the user accepted the hosted recipients with --accept-hosted
        args += ["--text", text]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        self.proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf-8", errors="replace", creationflags=flags)
        threading.Thread(target=self._pump, args=(self.proc,), daemon=True, name="hands").start()
        return True

    def stop(self) -> None:
        if self.running:
            self.proc.terminate()  # only the client this object started

    def _pump(self, proc: subprocess.Popen) -> None:
        for raw in proc.stdout:
            line = raw.rstrip()
            if line:
                self.last = line
                self.line.emit(line)
        self.finished.emit(proc.wait(), self.last)


def begin(model: M.AppModel, text: str) -> None:
    task = M.Task(text, status="active", mode=model.mode)
    task.steps.append(M.Step(text, "active"))
    model.current, model.activity, model.answer, model.answer_is_problem = task, "working", "", False


def progress(model: M.AppModel, line: str) -> None:
    low = line.lower()
    if "confirm" in low and ("needed your confirmation" in low or "confirm false" in low or "waiting" in low):
        model.activity = "waiting"
    elif model.activity == "waiting" and low.startswith("c_"):
        model.activity = "working"


def end(model: M.AppModel, code: int, last: str) -> None:
    task = model.current
    if task is not None:
        task.status = "done" if code == 0 else "stopped"
        task.ago = "now"
        for s in task.steps:
            s.status = "done" if code == 0 else "failed"
        model.recent = [task, *model.recent][:20]
        model.tasks = [task, *model.tasks][:200]
    model.current, model.activity = None, "idle"
    if code == 0:
        model.answer, model.answer_is_problem = "Done.", False
    else:
        model.answer, model.answer_is_problem = last.replace("error: ", "", 1) or f"The Freefall client stopped (exit {code}).", True
