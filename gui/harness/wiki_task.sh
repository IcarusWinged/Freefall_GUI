#!/usr/bin/env bash
# Divefall harness: the real Freefall brain on Gemini drives Firefox on a virtual display,
# while ffmpeg records the whole screen. Linux only (CI: ubuntu-latest).
#   gui/harness/wiki_task.sh OUT_DIR
# Env: GEMINI_API_KEY (required), MODEL (default gemini-3.5-flash-lite),
#      TASK, FREEFALL_CLIENT (path to the freefall-linux binary), LIMIT_S (default 240)
set -euo pipefail

if [ -z "${HARNESS_INNER:-}" ]; then
  exec env HARNESS_INNER=1 dbus-run-session -- "$0" "$@"
fi

OUT=$(realpath -m "${1:-out}")
MODEL=${MODEL:-gemini-3.5-flash-lite}
LIMIT_S=${LIMIT_S:-240}
CLIENT=${FREEFALL_CLIENT:-clients/target/release/freefall-linux}
TASK=${TASK:-"In the browser you see Wikipedia. Use the Wikipedia search box to search for Claude, press Enter, and open the article about Claude, the AI assistant made by Anthropic. Then scroll down once to show the article."}
mkdir -p "$OUT/frames"
SCRATCH=$(mktemp -d)
PIDS=()
cleanup() { for p in "${PIDS[@]}"; do kill "$p" 2>/dev/null || true; done; }
trap cleanup EXIT

Xvfb -displayfd 3 -screen 0 1280x800x24 -nolisten tcp +extension COMPOSITE +extension RANDR 3>"$SCRATCH/display" >"$SCRATCH/xvfb.log" 2>&1 &
PIDS+=($!)
for _ in $(seq 100); do [ -s "$SCRATCH/display" ] && break; sleep 0.05; done
export DISPLAY=":$(cat "$SCRATCH/display")"
unset AT_SPI_BUS_ADDRESS WAYLAND_DISPLAY
export XDG_SESSION_TYPE=x11 GDK_BACKEND=x11 NO_AT_BRIDGE=0 GTK_A11Y=atspi GNOME_ACCESSIBILITY=1
for c in /usr/libexec/at-spi-bus-launcher /usr/lib/at-spi2-core/at-spi-bus-launcher; do
  [ -x "$c" ] && { "$c" --launch-immediately >"$SCRATCH/atspi.log" 2>&1 & PIDS+=($!); break; }
done
sleep 1

# Record the whole virtual screen.
ffmpeg -y -loglevel error -f x11grab -video_size 1280x800 -framerate 10 -i "$DISPLAY" \
  -c:v libx264 -preset veryfast -pix_fmt yuv420p "$OUT/recording.mp4" >"$SCRATCH/ffmpeg.log" 2>&1 &
FFMPEG=$!

# A window manager, so the browser window has the usual properties (pid, client list).
openbox >"$SCRATCH/openbox.log" 2>&1 &
PIDS+=($!)
sleep 1

# The app under control: Firefox on Wikipedia (it implements the accessibility text interface the browser lacks).
mkdir -p "$SCRATCH/ff"
MOZ_ENABLE_WAYLAND=0 firefox --no-remote --profile "$SCRATCH/ff" --width 1280 --height 800 \
  https://en.wikipedia.org/wiki/Main_Page >"$SCRATCH/browser.log" 2>&1 &
CHROME=$!
PIDS+=($CHROME)
sleep 15
xdotool search --pid "$CHROME" 2>/dev/null | head -3 || true

# The real brain, on Gemini. Background mode acts only on the bound app (the browser).
(sleep $((LIMIT_S + 60)) | freefall serve --host 127.0.0.1 --port 8765 --provider "gemini:$MODEL" >"$OUT/brain.log" 2>&1) &
PIDS+=($!)
for _ in $(seq 60); do python3 -c "import socket;socket.create_connection(('127.0.0.1',8765),1)" 2>/dev/null && break; sleep 1; done

divefall check 8765 --mode background | tee "$OUT/divefall-check.json"

# The Divefall GUI itself (popover + the floating buddy), on the same screen as the agent.
QT_QPA_PLATFORM=xcb divefall connect 8765 --mode background --qt "${QT:-pyside6}" >"$OUT/divefall.log" 2>&1 &
PIDS+=($!)
sleep 6
xdotool search --name '^Divefall$' windowmove 880 40 2>/dev/null || true
# Sweep the pointer so the buddy visibly follows it.
for xy in "200 200" "600 300" "900 500" "400 650" "700 200" "300 400"; do
  xdotool mousemove $xy; sleep 0.6
done

set +e
timeout "$LIMIT_S" "$CLIENT" --brain ws://127.0.0.1:8765/v1/session --mode background \
  --private "${PRIVATE:-firefox}" --yes --text "$TASK" >"$OUT/client.log" 2>&1
STATUS=$?
set -e
echo "client exit: $STATUS" | tee "$OUT/result.txt"
sleep 3

kill -INT "$FFMPEG" 2>/dev/null || true
wait "$FFMPEG" 2>/dev/null || true
ffmpeg -y -loglevel error -i "$OUT/recording.mp4" -vf "fps=1,scale=960:-1" "$OUT/frames/f%03d.png" || true
N=$(ls "$OUT/frames" | wc -l)
echo "frames: $N" | tee -a "$OUT/result.txt"
if [ "$N" -gt 0 ]; then
  ffmpeg -y -loglevel error -framerate 1 -i "$OUT/frames/f%03d.png" -vf "tile=4x3:padding=4:color=white" -frames:v 1 "$OUT/contact-sheet.png" || true
fi
sed -i "s/${GEMINI_API_KEY:-__none__}/***/g" "$OUT"/*.log 2>/dev/null || true
exit 0
