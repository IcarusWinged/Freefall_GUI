# Freefall: code mindmap

Freefall is an open-source voice-and-screen computer-use agent (macOS, plus Windows and Linux previews). You talk, it clicks.

**Big picture:** one **brain** (Python, `src/freefall`) plans; one **client per OS** (Swift on macOS in `app/`, Rust on Windows/Linux in `clients/`) captures the screen, reads accessibility, and acts. They talk over one WebSocket protocol (`protocol/`).

```
 voice + screen --> [ client ] --WebSocket (protocol v1)--> [ brain ] --> model providers
                       ^                                        |
                       +------------ command lines <------------+
```

Folders below go in alphabetical order, starting with the first one.

---

## `.github/` CI, security and repo hygiene
- `CODEOWNERS`: who must review changes
- `dependabot.yml`: automatic dependency update PRs
- `pull_request_template.md`: checklist shown on new PRs
- `ISSUE_TEMPLATE/sponsor.yml`: form for sponsorship requests
- `scripts/pr_quality.py`: checks PR quality rules
- `workflows/`
  - `ci.yml`: the merge gate (lint, tests, Rust, Swift, security)
  - `codeql.yml`: code security scanning
  - `pr-quality.yml`: runs the PR quality checks
  - `release.yml`: builds and publishes releases (DMG, MSI, AppImage, checksums)
  - `scorecard.yml`: OpenSSF supply-chain score

## `app/` macOS client (Swift package)
- `Package.swift`: defines the targets below
- `Resources/`: app icon, Info.plists and entitlements (app, brain, FixtureApp)
- `Sources/`
  - `FixtureApp/`
    - `main.swift`: tiny deterministic target app used by input tests
  - `FreefallCore/` pure logic, no UI, fully testable
    - `Protocol.swift`, `MediaFrame.swift`, `JSONValue.swift`: wire contract with the brain, binary frames, dynamic JSON
    - `Commands.swift`, `Draw.swift`, `DrawGeometry.swift`, `Keys.swift`, `Mapping.swift`, `EventPlan.swift`: command-line grammar, drawing, key codes, pixel-to-point math, OS input events
    - `Safety.swift`, `FocusGuard.swift`, `PasswordManagers.swift`, `ElementContext.swift`, `ElementTable.swift`, `SeenCommands.swift`: client-side safety, focus rules, password-window detection, element tables
    - `Onboarding.swift`, `FirstRun.swift`, `ControlPermission.swift`, `InputReadiness.swift`, `DriveDefault.swift`: first-run flow and permissions
    - `BrainLaunch.swift`, `BrainLogs.swift`, `AgentAccounts.swift`, `ChatGPTPlan.swift`, `ModelChoice.swift`, `ModelPicks.swift`, `KeyCheck.swift`: starting the brain, which model/provider to use, API key checks
    - `Companion.swift`, `CompanionNotice.swift`, `CommandBox.swift`, `Shortcuts.swift`, `Memory.swift`, `AppNotes.swift`, `CapturePlan.swift`: companion settings, command box, hotkeys, memory, per-app notes
    - `Disclosure.swift`, `DiagnosticReport.swift`, `SessionLog.swift`, `PipeRead.swift`, `OpenTarget.swift`, `SpeechInstall.swift`: privacy disclosure, copyable reports, logging, helpers
    - `UpdateCheck.swift`, `UpdateInstall.swift`: built-in updater
  - `FreefallClient/` talks to macOS and the brain
    - `ClientSession.swift`, `ClientSession+Activation.swift`, `BrainConnection.swift`, `BrainProcess.swift`: the session, WebSocket to the brain, starting the local brain
    - `Capture.swift`, `Displays.swift`, `FrameGate.swift`: screen capture, display list, change detection
    - `AX.swift`, `Elements.swift`, `WebAreaText.swift`, `MailBodyFocus.swift`, `MailComposeBody.swift`, `LiveSupport.swift`, `ApplicationNames.swift`: accessibility reading, element tables, Mail body quirks
    - `Executor.swift`, `EventPoster.swift`, `InjectedInput.swift`, `InputFocus.swift`, `InputTap.swift`, `KeyboardLayout.swift`, `CommandBoxKeyboard.swift`: runs commands as real input, watches user input
    - `SecureFieldMask.swift`, `OwnWindows.swift`, `ProcessIdentity+Darwin.swift`, `PermissionAdvance.swift`, `KeychainDraft.swift`, `KeychainWrite.swift`: masks password fields, own-window checks, process identity, Keychain key storage
    - `Audio.swift`, `Speech.swift`, `OnDeviceSpeech.swift`, `Companion.swift`: microphone, spoken replies, Apple on-device speech
    - `UI/`: on-screen companion ("the Drop"): `BuddyModel`, `BuddyViews`, `Flight`, `Overlay`, `PillPlacement`, `ActivityIndicator`, `DrawLayer`, `DrawOverlay`, `DrawShots`, `DemoStage`, `Theme`, `ViewState`
  - `FreefallApp/` the menu-bar app
    - `main.swift`, `AppState*.swift`: app entry point and shared state
    - `PopoverView.swift`, `CommandPanel.swift`, `CommandBoxFocus.swift`, `HistoryView.swift`, `ShareView.swift`, `Components.swift`: menu-bar popover, command box, history, sharing consent screen
    - `Onboarding*.swift`, `DriveStepView.swift`: first-run screens (Agent, Permissions, Voice)
    - `SettingsView.swift`, `ShortcutRecorder.swift`, `AppNotesModel.swift`, `SpeechModel.swift`, `ChatGPTPlanOption.swift`, `UpdateController.swift`: settings and update UI
    - `SelfTest.swift`, `Shots.swift`: built-in self-test and screenshot rendering
  - `freefall-client/`: headless client CLI (`main`, `Connect`, `Probe`, `Update`, `OverlayDemo`, `DrawShotsCommand`)
- `Tests/` 183 Swift tests
  - `FreefallAppTests/`: UI, onboarding, popover, settings, speech, task history
  - `FreefallClientTests/`: accessibility, input, capture, masking, overlay, background mode
  - `FreefallCoreTests/`: protocol, safety, parsers, onboarding, updates
- `scripts/` build, bench and end-to-end helpers
  - `bundle.sh`, `local-identity.sh`, `make_icon.swift`: build the .app, signing identity, icon
  - `test.sh`, `e2e_background.sh`, `e2e_guide.sh`, `e2e_update.sh`: run Swift tests and e2e flows
  - `ui-shots.sh`, `draw-shots.sh`, `compare_ui.py`: UI screenshots
  - `bench-idle.sh`, `IdleBench.swift`, `bench_pointer.py`, `hotkey_overlay_probe.swift`, `frame_guard.py`, `brain_ctl.py`: performance probes and brain control

## `assets/` images
- Logos, README hero images, app screenshots, feature graphics, a demo GIF, and `sponsors/` banners

## `benchmarks/` raw benchmark data
- `speed-*.json`, `endpoint-*.json`, `launch-baseline.json`: speed, endpointing and launch timings
- `latency/`: planner, route and model-call latency runs
- `models/partial.json`: per-model results
- Rendered into `BENCHMARKS.md` by `scripts/bench_report.py`

## `clients/` Rust clients and shared crates
- `Cargo.toml`, `Cargo.lock`, `deny.toml`, `rustfmt.toml`: workspace, pinned deps, license/advisory policy
- `MONOREPO.md`, `README.md`: how the repo fits together
- `protocol/`: Rust types for the wire contract (`brain.rs`, `lib.rs`)
- `core/`: shared client logic for Windows and Linux
  - `session.rs`, `transport.rs`, `media.rs`, `runner.rs`: session with the brain, WebSocket, frames, shared CLI
  - `plan.rs`, `lines.rs`, `backend.rs`, `fakes.rs`: turn command lines into events, OS seams, fake backends for tests
  - `safety.rs`, `privacy.rs`, `consent.rs`, `disclosure.rs`, `owner.rs`, `typed.rs`: Esc-twice stop, what may be captured, consent, owner proof, typed text kept out of logs
  - `fixtures/`, `tests/`: sample frames and trees, end-to-end tests against the brain
- `brain/` Rust port of parts of the brain
  - `pycompat/`: makes Rust read text and regex the way Python does
  - `gate/`: the safety gate (deny rules, key combos, agent commands, config)
  - `lines/`: command-line grammar, keys, draw lines, links, mapping
  - each has `tests/` with parity checks against the Python versions
- `windows/` Windows client
  - `src/`: `main`, `lib`, `brain`, `frame`, `hooks`, `keys`, `launch`, `background`, `uia`, `winlist`; `win/` holds real Windows capture, UI Automation, input, JPEG, monitor and probe; `bin/fixture.rs` is the test app
  - `packaging/`: MSI build (`Freefall.wxs`, `build-msi.ps1`, `check-msi.ps1`), launcher, bundled brain script
  - `tests/`: Windows end-to-end and typing tests
- `linux/` Linux client
  - `src/`: `main`, `lib`, X11 (`x11`, `windows`, `pixels`), Wayland (`portal`, `portal_dbus`, `pw`, `gpu`, `restore`), accessibility (`atspi`, `atspi_dbus`, `ax`), `input`, `keysyms`, `monitor`, `proc`, `target`, `stopfile`, `display`, `frames`
  - `packaging/`: AppImage build scripts, desktop file, icon
  - `fixtures/`, `scripts/`, `tests/`: GTK/Qt test apps, Xvfb end-to-end scripts and tests
- `scripts/fake_brain.py`: the real brain with a scripted fake model, for client tests

## `docs/` website (freefall.run, GitHub Pages)
- `index.html`, `style.css`, `404.html`, `favicon.svg`, `og.png`, `assets/`: the site
- Comparison and SEO pages: `freefall-vs-openai-skydive`, `freefall-vs-opensky`, `best-openai-skydive-alternatives`, and platform/region alternative pages
- `what-leaves-your-computer/`: privacy explainer
- `install.sh`: the one-line installer
- `release-notes/`: v0.2.0 to v0.5.0
- `llms.txt`, `robots.txt`, `sitemap.xml`, `.nojekyll`: crawler and Pages files

## `packaging/`
- `homebrew/freefall.rb`: Homebrew cask template

## `protocol/` the wire contract
- `freefall-protocol.v1.json`: JSON Schema of every event between client and brain
- `README.md`: how it works and which tests check each implementation

## `scripts/` repo-level tooling
- Build and release: `install.sh`, `build_dmg.sh`, `check_dmg.sh`, `dmg_brain.py`, `brain-lock.txt`, `brain-lock-windows.txt`, `prune_check_runs.sh`, `lookalikes.txt`
- `ci/`: `gate.py` (merge gate checks), `release_files.py`, `check_msi.py`, `fill_cask.py`, `tools.sh`, `test_tools.sh`, pinned tool requirements
- Benchmarks: `bench_speed.py`, `bench_gate.py`, `bench_wait.py`, `bench_report.py`, `latency_bench.py`, `route_probe.py`, `model_call_ab.py`, `planner_prompt_ab.py`, `score_addressed.py`
- `confirm_recall.py`: risky-command recall check required before merge
- End-to-end harness: `e2e_suite.py` (100-case macOS suite), `e2e_taxonomy.py`, `e2e_rescore_asks.py`, `e2e_web_report.py`, and `e2e/`
  - `runner`, `cases`, `vocab`, `outcome`, `record`: load cases, run them, classify failures
  - `sim`, `simui`, `agent_sim`, `wire`, `faults`: simulated macOS world and noise
  - `tart`, `local`, `host`, `video`: where cases run (Tart VM, this Mac, Windows/Linux box) and recordings
  - `scripted`, `keys`, `escalation`, `recall`, `recall_set`, `hard_words`, `real_words`, `web_words`: planners and word sets

## `src/freefall/` the Python brain
- Entry: `__main__.py`, `cli.py` (run, doctor, replay, bench, serve, mcp, update), `config.py`, `types.py`, `clock.py`, `datadir.py`, `private_dir.py`, `platforms.py`
- `brain/` the planner loop
  - `loop.py`, `prompt.py`: plan, stream command lines, dispatch
  - `settle.py`, `recover.py`, `readback.py`, `first_press.py`, `stream_guard.py`: act-or-wait, recover when stuck, read back results
  - `done_*.py`, `table_proof.py`, `setting_value.py`: prove a task is really done
  - `say_turn.py`, `mail_subject.py`, `planned_window.py`, `redraw.py`, `start_launch.py`: special cases
  - `tips/`: short per-app hints (Finder, Mail, Music, Notes, search)
- `providers/` model adapters: `anthropic`, `openai_responses`, `openai_realtime`, `openai_compatible` (Ollama, LM Studio, vLLM), `gemini`, `gemini_live`, `gemini_computer_use`, `openrouter`, `vercel`, `deepseek`, `chatgpt` (via Codex CLI), `fake`, `base`, `_http`, `winacl`
- `decide/` fast yes/no judges: `local` (offline), `addressed`, `structured`, `split`, `fake`, `failure`, plus Gemini, OpenAI, Liquid, Nemotron and JEV adapters
- `live/` always-on realtime voice+screen sessions: `agent`, `gemini`, `openai`, `qwen`, `interactions`, `echo`, `resolve`, `fake`, `base`
- `audio/`: voice pipeline (`voice`, `vad`, `stt`, `endpoint`, `early`, `utterance`, `local_speech`, `speech_worker`, `sources`, `languages`)
- `capture/`: change-gated screen capture (`capturer`, `backends`, `displays`, `gate`, `ring`, `errors`)
- `act/`: input injection (`executor`, `backend`, `quartz` for Mac, `windows` for Win32, `events`, `keys`, `mapping`, `ax`, `focus`, `interrupt`)
- `safety/`: `gate` (allow/confirm/deny), `killswitch` (Esc twice), `acting`, `egress`, `permission_prompts`, `system_items`, `terminal`
- `server/`: WebSocket sessions (`session`, `dispatch`, `routines`)
- `tasks/`: SQLite task store, task lists, routines
- `point/`: fast pointer lane (`dexter`, `gestures`, `wire`)
- `mcp/`: MCP tools
- Shared helpers: `commands.py` (line grammar), `instant.py` (no-model shortcuts), `draw.py`, `elements.py`, `named_press.py`, `open_links.py`, `open_sites.py`, `tlds.py`, `typed_text.py`, `redact.py`, `privacy.py`, `consent.py`, `console.py`, `catalog.py`, `accounts.py`, `app_notes.py`, `app_status.py`, `activity.py`, `telemetry.py`, `update.py`, `first_model.py`, `bench_live.py`, `_lazy.py`, `_win32.py`
- Data: `model_picks.json`, `tested_models.json`, `update_keys.json`

## `tests/` brain tests and end-to-end sets
- About 529 `test_*.py` files covering accounts, actions, audio, capture, deciders, providers, live mode, planner loop, safety gate, protocol, tasks, updates, benchmarks and packaging
- Helpers: `conftest.py`, `brain_host.py`, `coarse_clock.py`, `codex_stub.py`, `fake_github.py`, `hang_guard.py`, `loopback_http.py`, `loopback_pairs.py`, `owner_only.py`, `waits.py`, `ws_test_server.py`, `gate_replay_cases.py`, `gate_never_laxer_probe.py`
- `bench/everyday_requests/`: everyday-request benchmark
- `fixtures/`: gate replay data, addressed-speech sets, voice WAV files
- `e2e_macos/` 402 end-to-end files
  - `cases/`: 100 JSON cases by app (Calendar, Finder, Mail, Notes, Music, agents, ...)
  - `real/`, `hard/`, `site/`: real-task, hard-pack and live-site cases
  - `helpers/`: shell, Python and Windows scripts to set up apps and probe state
  - `stand_in/`: offline copies of web pages, `recall/`: recall baseline
  - `README.md`, `SCHEMA.md`: case format

## Root files
- `README.md`: overview, install, quickstart
- `pyproject.toml`: Python package, exact-pinned dependencies
- `Makefile`: one-word targets (`make app`, `make test`, `make ci`, `make dmg`, ...)
- `.env.example`, `.gitignore`: config template and ignores
- `BENCHMARKS.md`: rendered benchmark report
- `CONTRIBUTING.md`, `SECURITY.md`, `SPONSORS.md`, `LICENSE` (MIT)
