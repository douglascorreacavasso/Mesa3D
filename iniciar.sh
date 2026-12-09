#!/bin/sh
set -eu
base=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
case "$(uname -s)" in
 Linux) if command -v apt-get >/dev/null 2>&1; then
   if [ "$(id -u)" = 0 ]; then apt-get install -y "$base/downloads/Mesa3D-Linux.deb"; else sudo apt-get install -y "$base/downloads/Mesa3D-Linux.deb"; fi
   echo 'Instalacao concluida. Abra Mesa 3D no menu de aplicativos.'
 else echo 'Distribuicao nao Debian/Ubuntu: use DISTRIBUICAO/unix-launch.sh apos instalar Python 3.10+.' >&2; exit 1; fi;;
 Darwin) stage=$(mktemp -d); trap 'rm -rf "$stage"' EXIT HUP INT TERM; /usr/bin/ditto -x -k "$base/downloads/Mesa3D-macOS.zip" "$stage"; /bin/bash "$stage/Instalar Mesa 3D.command";;
 *) echo 'Sistema nao suportado.' >&2; exit 1;;
esac
