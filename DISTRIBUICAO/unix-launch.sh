#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
if [ ! -d "$base/PROGRAMA" ] && [ -d "$base/../PROGRAMA" ]; then base=$(CDPATH= cd -- "$base/.." && pwd); fi
case "$(uname -s)" in Darwin) data="$HOME/Library/Application Support/Mesa3D";; *) data="${XDG_DATA_HOME:-$HOME/.local/share}/Mesa3D";; esac
mkdir -p "$data"
export MESA3D_DATA="$data"
if [ "$(uname -s)" = Darwin ]; then export PATH="/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"; fi
py=python3
if [ -x "$data/geom-env/bin/python" ] && "$data/geom-env/bin/python" -c 'import sys,ssl,sqlite3;assert sys.version_info >= (3,10)' 2>/dev/null; then py="$data/geom-env/bin/python"; fi
if ! "$py" -c 'import sys,ssl,sqlite3;assert sys.version_info >= (3,10)' 2>/dev/null; then echo 'Python 3.10+ necessário.' >&2; exit 1; fi
exec "$py" -X utf8 "$base/PROGRAMA/startup.py" "$@"
