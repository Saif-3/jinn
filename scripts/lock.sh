#!/usr/bin/env bash
# Writes the exact versions for both systems again, from requirements/jinn.in. Run the tests afterwards.
set -euo pipefail
cd "$(dirname "$(readlink -f "$0")")/../requirements"
rm -f linux.txt windows.txt
uv pip compile -q --python-version 3.12 --python-platform x86_64-manylinux_2_39 jinn.in -o linux.txt
uv pip compile -q --python-version 3.12 --python-platform windows jinn.in -o windows.txt
