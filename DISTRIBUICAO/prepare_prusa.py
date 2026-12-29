"""Construir pacote Win64 PrusaSlicer oficial, sem instalar nem executar.
Código-fonte correspondente é distribuído separadamente no mesmo artefato de build.
"""
from pathlib import Path, PurePosixPath
import hashlib, json, os, shutil, stat, urllib.request, zipfile

VERSION="2.9.5"
COMMIT="9a583bd438b195856f3bcf7ea99b69ba4003a961"
BINARY_NAME="PrusaSlicer-2.9.5.zip"
BINARY_URL="https://github.com/prusa3d/PrusaSlicer/releases/download/version_2.9.5/"+BINARY_NAME
BINARY_SHA="6ead72ccb6798533ec3eddec3737a5a332fa3e9b8b1331f9df53ee1d939b5377"
SOURCE_NAME="PrusaSlicer-2.9.5-source.zip"
SOURCE_URL="https://codeload.github.com/prusa3d/PrusaSlicer/zip/"+COMMIT
SOURCE_SHA="604ede8b5b704cba249483f69b9ac002decffb9f119c8b47415b70dcc7697efb"
PREFIX="PROGRAMA/motores_embutidos/prusa-win64/"
PACK_ROOT="PrusaSlicer-"+VERSION

def sha(path):
    h=hashlib.sha256()
    with Path(path).open("rb") as fh:
        for data in iter(lambda:fh.read(1024**2),b""):h.update(data)
    return h.hexdigest()

def fetch(url,target,expected,cache=None):
    target=Path(target)
    if cache and (Path(cache)/target.name).is_file():
        shutil.copyfile(Path(cache)/target.name,target)
    else:
        request=urllib.request.Request(url,headers={"User-Agent":"Mesa3D-build","Accept":"application/octet-stream"})
        with urllib.request.urlopen(request,timeout=90) as r,target.open("wb") as out:
            shutil.copyfileobj(r,out,1024**2)
    if sha(target)!=expected:raise ValueError("Hash de origem divergente: "+target.name)
    return target

def stage(binary,source,root):
    binary,source,root=Path(binary),Path(source),Path(root)
    if sha(binary)!=BINARY_SHA or sha(source)!=SOURCE_SHA:
        raise ValueError("PrusaSlicer: pacote ou fonte não corresponde ao manifesto.")
    root.mkdir(parents=True,exist_ok=False)
    records={}
    with zipfile.ZipFile(binary) as z:
        if sum(x.file_size for x in z.infolist())>350_000_000:
            raise ValueError("Pacote expandido excede limite.")
        for e in z.infolist():
            name=PurePosixPath(e.filename)
            if (name.is_absolute() or ".." in name.parts or not name.parts or name.parts[0]!=PACK_ROOT or
                    any("\\" in p or ":" in p for p in name.parts) or stat.S_ISLNK(e.external_attr>>16)):
                raise ValueError("Entrada ZIP recusada.")
            dest=root.joinpath(*name.parts)
            if e.is_dir():continue
            dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open("xb") as out,z.open(e) as inp:
                shutil.copyfileobj(inp,out,1024**2)
            records[name.as_posix()]=sha(dest)
    required=(PACK_ROOT+"/prusa-slicer-console.exe", PACK_ROOT+"/PrusaSlicer.dll")
    if not all(x in records for x in required):raise ValueError("CLI ou biblioteca ausente.")
    with zipfile.ZipFile(source) as z:
        prefix="PrusaSlicer-"+COMMIT+"/"
        # Preserve AGPL license and upstream README in the installed package.
        for src,dest in (("LICENSE","LICENSE-AGPL3.txt"),("README.md","UPSTREAM-README.md")):
            content=z.read(prefix+src)
            (root/dest).write_bytes(content)
            records[dest]=sha(root/dest)
        if prefix+"CMakeLists.txt" not in z.namelist():raise ValueError("Fonte sem build.")
    notice=("PrusaSlicer "+VERSION+" — binário oficial não modificado. Licença: GNU AGPL v3.\n"
            "Inclui distribuição portátil completa, invocada somente por CLI dentro do Mesa3D.\n"
            "Código-fonte correspondente (ZIP distribuído junto ao instalador): "+SOURCE_NAME+"\n"
            "SHA256: "+SOURCE_SHA+"\n"
            "Fonte imutável: "+SOURCE_URL+"\n"
            "Binário original: "+BINARY_URL+"\n"
            "Instruções de build e avisos: arquivos do código-fonte e UPSTREAM-README.md.\n")
    (root/"NOTICE.txt").write_text(notice,encoding="utf8")
    records["NOTICE.txt"]=sha(root/"NOTICE.txt")
    manifest=dict(version=VERSION,source_commit=COMMIT,binary_sha256=BINARY_SHA,source_sha256=SOURCE_SHA,files=records)
    (root/"manifest.json").write_text(json.dumps(manifest,sort_keys=True,indent=2),encoding="utf8")
    return manifest

def prepare(temp,downloads):
    temp,downloads=Path(temp),Path(downloads)
    cache=os.environ.get("MESA3D_PRUSA_BUILD_CACHE")
    binary=fetch(BINARY_URL,temp/BINARY_NAME,BINARY_SHA,cache)
    source=fetch(SOURCE_URL,temp/SOURCE_NAME,SOURCE_SHA,cache)
    stage(binary,source,temp/"prusa-win64")
    shutil.copyfile(source,downloads/SOURCE_NAME)
    return temp/"prusa-win64"

def verify_payload(read,names,source):
    m=json.loads(read(PREFIX+"manifest.json"))
    if m.get("version")!=VERSION or m.get("source_commit")!=COMMIT or m.get("binary_sha256")!=BINARY_SHA or m.get("source_sha256")!=SOURCE_SHA:
        raise ValueError("Manifesto Prusa inválido.")
    if sha(source)!=SOURCE_SHA:raise ValueError("Fonte correspondente ausente ou inválida.")
    actual={n[len(PREFIX):] for n in names if n.startswith(PREFIX) and not n.endswith("/") and n!=PREFIX+"manifest.json"}
    if actual!=set(m["files"]):raise ValueError("Lista de arquivos Prusa divergente.")
    for name,digest in m["files"].items():
        if hashlib.sha256(read(PREFIX+name)).hexdigest()!=digest:raise ValueError("Arquivo Prusa divergente: "+name)
    if not {PACK_ROOT+"/prusa-slicer-console.exe",PACK_ROOT+"/PrusaSlicer.dll","LICENSE-AGPL3.txt","NOTICE.txt"}<=actual:
        raise ValueError("Motor ou licença ausente.")
    return len(actual)
