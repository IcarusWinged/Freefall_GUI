# Divefall

A Windows GUI for [Freefall](https://github.com/walidboulanouar/freefall), the voice-and-screen agent. One code base for **PySide6** and **PyQt6**. It is only the GUI layer: the brain is the original Freefall, reached over its WebSocket (protocol v1).

- **Popover**, history, settings and onboarding, all custom-painted so both Qt bindings look identical.
- **The buddy**: a small rounded cursor that follows your mouse, click-through and always on top. Its colour and a label pill show what the agent is doing (listening, thinking, working, waiting, paused, cannot reach the brain).
- **Safe by default**: dry-run mode. Divefall never acts on your computer itself; it refuses every `computer.commands` with `bad_command`, and shows every confirm request to you.

## Install

```
pip install "./gui[pyside6]"     # or: pip install "./gui[pyqt6]"
pip install freefall             # the brain, separate install
```

## Use

```
divefall connect               # GUI + buddy on a running brain (ws://127.0.0.1:8765)
divefall connect 9000          # a port, host:port or ws:// URL also work
divefall start                 # start `freefall serve` for you, then connect
divefall check [URL]           # no GUI: open a session, print the brain's hello, exit 0 or 1
divefall check --ask "open calculator"
divefall demo                  # the GUI with sample data, no brain
divefall stress                # stress harness against an in-process fake brain
```

Flags: `--mode dry-run|background|drive|guide`, `--qt pyside6|pyqt6`, `--dark`, `--no-buddy`.

## Layout

| Path | What |
|---|---|
| `gui/divefall_gui/` | the GUI (`cli.py`, `link.py` connector, `protocol.py`, widgets, `buddy_window.py`, `cursor.py`, `icon.py`) |
| `gui/harness/wiki_task.sh` | Gemini drives Chrome on a virtual display while ffmpeg records it |
| `.github/workflows/` | screenshots + stress (Windows), brain integration, Gemini test, Wikipedia task |
| `mindmap.md` | map of the whole code base |
| `docs/FREEFALL-README.md` | the original Freefall README |

## Tests (all run in GitHub Actions)

- `gui-screenshots.yml`: renders every window in light and dark on Windows for both bindings, then stress-tests the connector with 20,000 events.
- `divefall-integration.yml`: `divefall check` against the real Freefall brain.
- `divefall-gemini-test.yml`, `divefall-wikipedia.yml`: need the repository secret `GEMINI_API`.

## Credits

Freefall is by walidboulanouar and is MIT licensed. Divefall is the GUI layer on top of it.
