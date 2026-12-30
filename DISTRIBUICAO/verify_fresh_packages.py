"""Verify rebuilt distributions against the exact checkout, then write checksums.

Run on Linux after building Windows, Linux and macOS packages.
"""
from pathlib import Path
import hashlib
import io
import json
import os
import struct
import subprocess
import tempfile
import zipfile
from build import R, D, O, files, powershell_bytes, install_script_bytes
from prepare_prusa import verify_payload, SOURCE_NAME

NAMES=('Mesa3D-Setup-Windows-x64.exe','Mesa3D-Linux.deb','Mesa3D-macOS.zip')


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def expected_files():
    expected={name.as_posix():path for path,name in files()}
    for name in ('Mesa3D.ico','docs/DOCUMENTACAO_COMPLETA.md'):
        expected[name]=R/name
    return expected


def check_contents(read, expected, label):
    for name,path in expected.items():
        require(read(name)==path.read_bytes(), f'{label}: conteúdo divergente: {name}')
    print(f'PASS {label}: {len(expected)} arquivos conferidos contra o commit')


def windows_payload(binary):
    offset=len(binary)
    while True:
        offset=binary.rfind(b'PK\x05\x06',0,offset)
        if offset<0:break
        if offset+22>len(binary):continue
        fields=struct.unpack_from('<4s4H2LH',binary,offset)
        size,relative,comment=fields[-3:]
        start=offset-size-relative
        if start<0 or binary[start:start+4]!=b'PK\x03\x04':continue
        try:
            archive=zipfile.ZipFile(io.BytesIO(binary[start:offset+22+comment]))
        except zipfile.BadZipFile:
            continue
        if 'PROGRAMA/virtual_planner.py' in archive.namelist():return archive
        archive.close()
    raise RuntimeError('Payload Windows atualizado não localizado.')


def main():
    expected=expected_files()
    exe=(O/NAMES[0]).read_bytes()
    require(exe[:2]==b'MZ' and exe==(R/'Mesa3D.exe').read_bytes(),'EXE raiz divergente')
    script=install_script_bytes((D/'install.ps1').read_bytes(),os.environ.get('MESA3D_BUNDLE_CANDIDATE_SLICERS')=='1')
    require(script.startswith(b'\xef\xbb\xbfparam('),'Cabeçalho PowerShell inválido')
    require(script in exe,'Script de instalação atualizado não encontrado no EXE')
    with windows_payload(exe) as z:
        require(z.testzip() is None,'ZIP Windows corrompido')
        check_contents(z.read,expected,'Windows')
        print('PASS Prusa incorporado:',verify_payload(z.read,z.namelist(),O/SOURCE_NAME),'arquivos e fonte correspondente')
        require(z.read('uninstall.ps1')==powershell_bytes((D/'uninstall.ps1').read_bytes()),'Script de desinstalação divergente')
        require(z.read('Mesa3D.exe')[:2]==b'MZ' and z.read('Mesa3D.exe')!=exe,'Inicializador Windows inválido')
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        subprocess.run(['dpkg-deb','-x',str(O/NAMES[1]),str(root)],check=True)
        app=root/'opt/mesa3d'
        check_contents(lambda n:(app/n).read_bytes(),expected,'Linux')
        require((app/'launch.sh').stat().st_mode & 0o111,'Launcher Linux não executável')
    prefix='Mesa 3D.app/Contents/MacOS/'
    with zipfile.ZipFile(O/NAMES[2]) as z:
        require(z.testzip() is None,'ZIP macOS corrompido')
        check_contents(lambda n:z.read(prefix+n),expected,'macOS')
        for name in (prefix+'Mesa3D','Instalar Mesa 3D.command'):
            require((z.getinfo(name).external_attr >> 16)&0o111,'Launcher macOS não executável: '+name)
    lines=[hashlib.sha256((O/name).read_bytes()).hexdigest()+'  '+name for name in (*NAMES,SOURCE_NAME)]
    (O/'SHA256SUMS.txt').write_text('\n'.join(lines)+'\n',encoding='ascii')
    print('PASS SHA256 atualizado para os três pacotes e fonte Prusa')


if __name__=='__main__':main()
