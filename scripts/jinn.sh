#!/usr/bin/env bash
# Start Jinn on Linux. All the work is done by "python -m jinn"; this only finds its Python.
# Usage: scripts/jinn.sh [--browser | --install]
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/.."
export PYTHONPATH="$PWD/src"
for python in "${JINN_PYTHON:-}" "$PWD/.venv/bin/python" "$HOME/.local/share/jinn/venvs/voice/bin/python"; do
    if [ -n "$python" ] && [ -x "$python" ]; then exec "$python" -m jinn "$@"; fi
done
echo "Jinn is not installed yet. Run scripts/install.sh first." >&2
exit 1
