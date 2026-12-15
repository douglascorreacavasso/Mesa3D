from build import R,D,O,files

def payload_files():
 yield from files()
 for name in ('Mesa3D.ico','docs/DOCUMENTACAO_COMPLETA.md'):
  yield R/name,Path(name)

import shutil,tempfile,subprocess,zipfile,os
from pathlib import Path
from PIL import Image
with tempfile.TemporaryDirectory() as td:
 t=Path(td); deb=t/'deb'; root=deb/'opt/mesa3d';root.mkdir(parents=True)
 for p,n in payload_files():q=root/n;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
 shutil.copy2(D/'unix-launch.sh',root/'launch.sh');(root/'launch.sh').chmod(0o755)
 ctrl=deb/'DEBIAN';ctrl.mkdir();(ctrl/'control').write_text('Package: mesa3d\nVersion: 3.3.1\nArchitecture: all\nMaintainer: Douglas\nDepends: python3 (>= 3.10), curl, xdg-utils\nRecommends: python3-shapely\nDescription: Mesa 3D - engenharia de impressao 3D\n Aplicacao local e interface web.\n')
 pre=ctrl/'preinst';pre.write_text('''#!/bin/sh
set -eu
if awk '$2 ~ /:229E$/ && $4 == "0A" {found=1} END {exit !found}' /proc/net/tcp /proc/net/tcp6 2>/dev/null; then
 echo 'Porta 8862 ocupada. Encerre o Mesa 3D com seguranca antes de atualizar.' >&2; exit 1
fi
''');pre.chmod(0o755)
 desktop=deb/'usr/share/applications';desktop.mkdir(parents=True);(desktop/'mesa3d.desktop').write_text('[Desktop Entry]\nName=Mesa 3D\nExec=/opt/mesa3d/launch.sh\nIcon=/opt/mesa3d/PROGRAMA/web/mesa3d.png\nType=Application\nTerminal=false\nCategories=Graphics;Engineering;\n')
 subprocess.run(['dpkg-deb','--root-owner-group','--build',str(deb),str(O/'Mesa3D-Linux.deb')],check=True)
 mac=t/'mac';app=mac/'Mesa 3D.app/Contents';exe=app/'MacOS';res=app/'Resources';exe.mkdir(parents=True);res.mkdir()
 for p,n in payload_files():q=exe/n;q.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(p,q)
 shutil.copy2(D/'unix-launch.sh',exe/'Mesa3D');(exe/'Mesa3D').chmod(0o755);Image.open(R/'PROGRAMA/web/mesa3d.png').save(res/'Mesa3D.icns')
 import plistlib
 with (app/'Info.plist').open('wb') as f:plistlib.dump({'CFBundleName':'Mesa 3D','CFBundleExecutable':'Mesa3D','CFBundleIdentifier':'local.mesa3d.app','CFBundlePackageType':'APPL','CFBundleVersion':'3.3.1','CFBundleShortVersionString':'3.3.1','CFBundleIconFile':'Mesa3D.icns'},f)
 shutil.copy2(D/'mac-install.command',mac/'Instalar Mesa 3D.command');(mac/'Instalar Mesa 3D.command').chmod(0o755)
 with zipfile.ZipFile(O/'Mesa3D-macOS.zip','w',zipfile.ZIP_DEFLATED) as z:
  for p in mac.rglob('*'):
   if p.is_file():z.write(p,p.relative_to(mac))
