#!/bin/bash
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
app="$HOME/Applications/Mesa 3D.app"
if /usr/bin/nc -z -w 1 127.0.0.1 8862 >/dev/null 2>&1; then echo 'Encerre o servidor Mesa 3D antes de atualizar.'; exit 1; fi
export PATH="/Library/Frameworks/Python.framework/Versions/3.13/bin:/opt/homebrew/bin:/usr/local/bin:$PATH"
if ! python3 -c 'import sys,ssl,sqlite3;assert sys.version_info >= (3,10)' 2>/dev/null; then
 echo 'Python 3.10+ necessario; instalacao oficial requer autorizacao administrativa.'
 read -r -p 'Instalar Python oficial agora? [s/N] ' r; [[ "$r" == s || "$r" == S ]] || exit 1
 pytemp=$(mktemp -d); trap 'rm -rf "$pytemp"' EXIT
 pkg="$pytemp/python.pkg"
 if [[ -f "$here/python-3.13.17-macos11.pkg" ]]; then cp "$here/python-3.13.17-macos11.pkg" "$pkg"; else curl -fL --connect-timeout 15 --max-time 240 'https://www.python.org/ftp/python/3.13.17/python-3.13.17-macos11.pkg' -o "$pkg"; fi
 printf '%s  %s\n' '3053592af66128269efab37fe7851a4894920b27c442aeec99ce4d34d17c07e3' "$pkg" | shasum -a 256 -c -
 pkgutil --check-signature "$pkg"
 sudo /usr/sbin/installer -pkg "$pkg" -target /
 python3 -c 'import sys,ssl,sqlite3;assert sys.version_info >= (3,10)'
 rm -rf "$pytemp"; trap - EXIT
fi
mkdir -p "$HOME/Applications"
if [[ -e "$app" ]]; then read -r -p 'Atualizar Mesa 3D preservando os dados? [s/N] ' r; [[ "$r" == s || "$r" == S ]] || exit 0; fi
stage=$(mktemp -d "$HOME/Applications/.mesa3d.XXXXXX"); trap 'rm -rf "$stage"' EXIT
cp -R "$here/Mesa 3D.app" "$stage/"
MESA3D_DATA="$stage/preflight" python3 "$stage/Mesa 3D.app/Contents/MacOS/PROGRAMA/startup.py" --check
previous="$HOME/Applications/Mesa 3D.previous-$(date +%Y%m%d-%H%M%S)-$$.app"
if [[ -e "$app" ]]; then mv "$app" "$previous"; fi
if ! mv "$stage/Mesa 3D.app" "$app"; then [[ ! -e "$previous" ]] || mv "$previous" "$app"; exit 1; fi
if [[ -d "$HOME/Desktop" ]]; then ln -sfn "$app" "$HOME/Desktop/Mesa 3D.app" || echo "Atalho nao criado."; fi
data="$HOME/Library/Application Support/Mesa3D"; mkdir -p "$data"
if ! python3 -c 'import shapely' 2>/dev/null; then
 if python3 -m venv "$data/geom-env" && "$data/geom-env/bin/python" -m pip --disable-pip-version-check --timeout 15 --retries 1 install --only-binary=:all: 'shapely==2.1.2'; then echo 'Motor avançado disponível.'; else echo 'Motor simples disponível; Shapely opcional não instalado.'; fi
fi
if [[ "${MESA3D_NO_UI:-0}" != 1 ]]; then open "$app"; fi
echo 'Mesa 3D instalado em Applications do usuário.'
