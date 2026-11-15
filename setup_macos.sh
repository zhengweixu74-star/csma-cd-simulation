#!/bin/bash
set -euo pipefail

project_dir="$(dirname "${BASH_SOURCE[0]}")"
expected_python="$(tr -d '\r\n' < "$project_dir/.python-version")"
probe="import sys, struct, sysconfig; sys.exit(0 if sys.implementation.name == 'cpython' and '.'.join(map(str, sys.version_info[:3])) == '$expected_python' and sys.version_info.releaselevel == 'final' and struct.calcsize('P') == 8 and not sysconfig.get_config_var('Py_GIL_DISABLED') else 1)"

if [[ "$(uname -s)" != "Darwin" ]]; then
    echo "This script requires macOS. Use setup_windows.cmd on Windows." >&2
    exit 1
fi

if ! command -v python3.14 >/dev/null 2>&1; then
    echo "Install standard 64-bit CPython $expected_python before running this script." >&2
    exit 1
fi
if ! python3.14 -c "$probe"; then
    echo "python3.14 must be standard 64-bit CPython $expected_python." >&2
    exit 1
fi

if [[ -e "$project_dir/.venv" ]]; then
    if [[ ! -x "$project_dir/.venv/bin/python" ]] || ! "$project_dir/.venv/bin/python" -c "$probe"; then
        echo "Existing .venv is incompatible. Rename it before running setup again." >&2
        exit 1
    fi
else
    python3.14 -m venv "$project_dir/.venv"
fi

"$project_dir/.venv/bin/python" -m pip install --only-binary=:all: --no-compile --no-cache-dir -r "$project_dir/requirements.txt"
"$project_dir/.venv/bin/python" "$project_dir/check_environment.py"
echo "Setup passed. Select .venv/bin/python in your editor."
