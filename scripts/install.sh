#!/usr/bin/env bash
# Installs Jinn on Linux, or brings an installed one up to date. Needs no administrator and changes nothing outside
#   ~/.local/share/jinn     its Python, its models, what it learns
#   ~/.local/share/applications/jinn.desktop
# Usage: scripts/install.sh [--quiet]
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
data="${JINN_DATA:-$HOME/.local/share/jinn}"
mkdir -p "$data"
say() { printf '\n\033[1m%s\033[0m\n' "$*"; }

uv="$(command -v uv || true)"
if [ -z "$uv" ]; then
    uv="$data/bin/uv"
    if [ ! -x "$uv" ]; then
        say "Getting uv, a small free program that brings Python (astral.sh/uv)"
        curl -LsSf https://astral.sh/uv/install.sh | env UV_UNMANAGED_INSTALL="$data/bin" sh
    fi
fi
say "Python 3.12 and what Jinn needs, about 2 GB. This takes a few minutes"
[ -x "$data/venvs/jinn/bin/python" ] || "$uv" venv --python 3.12 "$data/venvs/jinn"
"$uv" pip install --python "$data/venvs/jinn/bin/python" -r requirements/linux.txt

export PYTHONPATH="$PWD/src"
"$data/venvs/jinn/bin/python" -m jinn --install

for program in ollama bwrap ffmpeg; do
    command -v "$program" >/dev/null || case "$program" in
        ollama) echo "Still missing: Ollama, for the brain on this computer. https://ollama.com/download" ;;
        bwrap) echo "Still missing: bubblewrap. Without it Jinn asks before it runs any program that it wrote." ;;
        ffmpeg) echo "Still missing: ffmpeg, for pictures of films." ;;
    esac
done
[ "${1:-}" = "--quiet" ] || "$data/venvs/jinn/bin/python" -m jinn.doctor || true
say "Done. Start Jinn from the application menu, or with scripts/jinn.sh"
echo "The first time: Settings, then “Models and set-up”, then “Get all of them”."
