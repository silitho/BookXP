#!/bin/sh
# Builds build/bkx, one file that runs without an installed Python.
# Run it after every version change. Working files stay in build/.work.
set -e
cd "$(dirname "$0")/.."
work="$(pwd)/build/.work"
[ -x "$work/venv/bin/python" ] || python3 -m venv "$work/venv"
"$work/venv/bin/pip" install -q -U pip
# editable: a normal install would leave a stale copy of the source in build/lib
"$work/venv/bin/pip" install -q -e ".[web,window]" pyinstaller
"$work/venv/bin/pyinstaller" --noconfirm --log-level WARN --onefile --name bkx \
    --collect-data bkx --collect-all textual --collect-all textual_serve \
    --specpath "$work" --workpath "$work/build" --distpath "$work/dist" tools/entry.py
"$work/dist/bkx" --version  # a broken build must not replace the last good one
mv -f "$work/dist/bkx" build/bkx
echo "Fertig: $(pwd)/build/bkx"
