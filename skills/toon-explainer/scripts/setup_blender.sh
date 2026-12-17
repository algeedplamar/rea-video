#!/usr/bin/env bash
# Install Blender for toon-explainer (required) and check it can render the toon look.
# Uses an existing `blender` if there is one; otherwise installs Blender as a Python
# module (`bpy`, official Blender Foundation wheel on PyPI) into a venv.
#   bash setup_blender.sh [venv_dir]      (default: ~/.toon-blender)
set -euo pipefail
HERE="$(cd "$(dirname "$0")" && pwd)"
VENV="${1:-$HOME/.toon-blender}"
BPY_VERSION="${BPY_VERSION:-5.3.1}"

if command -v blender >/dev/null 2>&1; then
  echo "Found blender: $(blender -v 2>/dev/null | head -1)"
  blender -b --python "$HERE/check_blender.py"
  exit 0
fi

PY="${PYTHON_BIN:-python3}"
"$PY" -m venv "$VENV"
"$VENV/bin/pip" install -q --upgrade pip
"$VENV/bin/pip" install -q "bpy==$BPY_VERSION" numpy
echo "Installed bpy $BPY_VERSION in $VENV"
echo "Run build scripts with: $VENV/bin/python build.py"
"$VENV/bin/python" "$HERE/check_blender.py"
