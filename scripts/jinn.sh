#!/usr/bin/env bash
# Start Jinn in its own window. Closing the window stops it.
# Usage: scripts/jinn.sh             desktop window
#        scripts/jinn.sh --browser   in the web browser (Ctrl+C stops it)
#        scripts/jinn.sh --install   add Jinn to the application menu
set -euo pipefail

cd "$(dirname "$(readlink -f "$0")")/.."
PORT="${JINN_PORT:-8786}"
URL="http://127.0.0.1:$PORT"
PY="${JINN_PYTHON:-$HOME/.local/share/jinn/venvs/voice/bin/python}"
OLLAMA_URL="${JINN_OLLAMA:-http://127.0.0.1:11434}"

if [ "${1:-}" = "--install" ]; then
    apps="$HOME/.local/share/applications"
    icons="$HOME/.local/share/icons/hicolor/scalable/apps"
    mkdir -p "$apps" "$icons"
    cp src/freefall/jinn/jinn.svg "$icons/jinn.svg"
    cat > "$apps/jinn.desktop" <<ENTRY
[Desktop Entry]
Type=Application
Name=Jinn
Comment=Personal AI assistant
Exec="$PWD/scripts/jinn.sh"
Icon=jinn
Categories=Utility;
StartupWMClass=jinn
ENTRY
    echo "Jinn is in the application menu."
    exit 0
fi

window=""
if [ "${1:-}" != "--browser" ] && [ -z "${JINN_NO_BROWSER:-}" ] && /usr/bin/python3 -c "import PySide6.QtWebEngineWidgets" 2>/dev/null; then
    window=1
fi
open_window() { PYTHONPATH="$PWD/src" /usr/bin/python3 -m freefall.jinn.desktop "$URL/"; }
open_page() { [ -n "${JINN_NO_BROWSER:-}" ] || xdg-open "$URL" >/dev/null 2>&1 || echo "Open $URL in your browser."; }
healthy() { curl -fsS -m 4 "$URL/api/health" 2>/dev/null | grep -q '"model_ready"'; }

if healthy; then
    echo "Jinn is already running: $URL"
    if [ -n "$window" ]; then open_window; else open_page; fi
    exit 0
fi
[ -x "$PY" ] || { echo "Python environment not found: $PY" >&2; exit 1; }

pids=()
cleanup() { for pid in "${pids[@]}"; do kill "$pid" 2>/dev/null || true; done; }
trap cleanup EXIT
trap 'exit 130' INT TERM

if ! curl -fsS -m 3 "$OLLAMA_URL/api/tags" >/dev/null 2>&1; then
    echo "Starting Ollama..."
    ollama serve >/dev/null 2>&1 &
    pids+=($!)
    for _ in $(seq 20); do curl -fsS -m 1 "$OLLAMA_URL/api/tags" >/dev/null 2>&1 && break; sleep 0.5; done
fi

# When memory runs out, Linux may end the server to save the rest. It then comes back by itself,
# but a server that cannot even start is not tried for ever.
serve() {
    local child started keep=()
    # Its ears and voices must not be moved to the disk when memory is full: then every word he says has to wait for them.
    if systemd-run --user --scope -q -p MemorySwapMax=0 -p CPUWeight=400 true 2>/dev/null; then keep=(systemd-run --user --scope -q -p MemorySwapMax=0 -p CPUWeight=400 --); fi
    trap 'kill "$child" 2>/dev/null; exit 0' TERM INT
    while true; do
        started=$SECONDS
        JINN_PORT="$PORT" PYTHONPATH="$PWD/src" "${keep[@]}" "$PY" -m freefall.server.jinn_app &
        child=$!
        wait "$child" || true
        [ $((SECONDS - started)) -gt 20 ] || return 1
        echo "Jinn's server ended and is started again." >&2
        sleep 2
    done
}
serve &
server=$!
pids+=("$server")
for _ in $(seq 40); do
    healthy && break
    kill -0 "$server" 2>/dev/null || { echo "Jinn did not start (is port $PORT in use?)." >&2; exit 1; }
    sleep 0.25
done
healthy || { echo "Jinn did not become ready." >&2; exit 1; }
if [ -n "$window" ]; then
    open_window
    exit 0
fi
echo "Jinn is ready. Press Ctrl+C to stop."
open_page
wait "$server"
