"""Stage an experimental self-contained engine component (no installation).
Only approved release archives, corresponding upstream source ZIPs, and immutable manifest.
Do not distribute before the licensing/source review is completed.
"""
import argparse, hashlib, json, os, shutil, stat, sys, tempfile, zipfile
from pathlib import Path
from urllib.parse import quote
import windows_slicer_lab as W
import cura_lab

SOURCES={
 "OrcaSlicer":[("OrcaSlicer-3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a-source.zip",
    "https://codeload.github.com/OrcaSlicer/OrcaSlicer/zip/3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a",
    "f09374d8d4f0704022cc36bb5d45d98ea464bbc145976e4433f12a7d8888c617",
    "OrcaSlicer-3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a","LICENSE.txt","AGPL-3.0")],
 "CuraEngine":[
    ("CuraEngine-189a22b361aebdd9b9ff0925546e910814eb3ce4-source.zip",
     "https://codeload.github.com/Ultimaker/CuraEngine/zip/189a22b361aebdd9b9ff0925546e910814eb3ce4",
     "d125e66f161b139dbddc0c8ccf3ea6fcadfab5c0643dd5eb9984e5a342b917cc",
     "CuraEngine-189a22b361aebdd9b9ff0925546e910814eb3ce4","LICENSE","AGPL-3.0"),
    ("Cura-961c1c244f9f67790bdb3fe9b72ec5328a5d7e42-source.zip",
     "https://codeload.github.com/Ultimaker/Cura/zip/961c1c244f9f67790bdb3fe9b72ec5328a5d7e42",
     "b7707cbca81a5dacdb433e27dd74c04c3c99cad63fa3f79b8520aa475a91b393",
     "Cura-961c1c244f9f67790bdb3fe9b72ec5328a5d7e42","LICENSE","LGPL-3.0"),
 ],
}
EXE_HASHES={
 "OrcaSlicer":"0445ab805be9f4bf1de1efac6429286d41d1e4c455eb81e7f5eaec5941c1ae67",
 "CuraEngine":"ae8714e029d88da96f3e4fdf76620b1eec88c0ccbfc28e2a285bd6c8fd670466"
}

def write_profiles_orca(source,destination,prefix):
    with zipfile.ZipFile(source) as z:
        for rel,pin in W.ORCA_PROFILE_PINS.items():
            data=z.read(prefix+"/"+rel)
            if hashlib.sha1(b"blob "+str(len(data)).encode()+bytes([0])+data).hexdigest()!=pin:
                raise ValueError("Source Orca profile mismatch: "+rel)
            p=destination/rel.removeprefix("resources/profiles/")
            p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(data)

def copy_cura_minimal(package,target):
    # Import closure of the official native engine. No GUI executables/resources are staged.
    import pefile
    exe=W.unique(package,"CuraEngine.exe");bindir=exe.parent
    target.mkdir(parents=True,exist_ok=False)
    files={p.name.lower():p for p in bindir.iterdir() if p.is_file()}
    queue=[exe];copied=set();system=set()
    while queue:
        p=queue.pop(); key=p.name.lower()
        if key in copied:continue
        pe=pefile.PE(str(p),fast_load=True)
        try:
            pe.parse_data_directories(directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"],pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_DELAY_IMPORT"]])
            dlls=[x.dll.decode("ascii").lower() for attr in ("DIRECTORY_ENTRY_IMPORT","DIRECTORY_ENTRY_DELAY_IMPORT") for x in getattr(pe,attr,[])]
        finally:pe.close()
        for dll in dlls:
            if dll in files:queue.append(files[dll])
            elif dll.startswith(("api-ms-win-","ext-ms-win-")) or (Path(os.environ.get("SystemRoot","C:/Windows"))/"System32"/dll).is_file():system.add(dll)
            else:raise ValueError("Cura dependency not found: "+dll)
        shutil.copyfile(p,target/p.name);copied.add(key)
    resources=W.unique(package,"two_trees_bluer.def.json").parent.parent
    dest=target/"resources"
    for rel,sha in cura_lab.PROFILE_HASHES.items():
        src=cura_lab.checked(resources,rel,sha)
        dst=dest/rel;dst.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(src,dst)
    return sorted(copied),sorted(system)

def stage(engine,archive,source_dir,target,sevenzip=None,work_parent=None):
    if engine not in SOURCES or not SOURCES[engine]:raise ValueError("Source pins not complete")
    if target.exists():raise ValueError("Candidate destination must be new")
    with tempfile.TemporaryDirectory(prefix="mesa3d-stage-",dir=work_parent) as td:
        p=Path(td);raw=p/"trusted-package"
        W.extract(engine,archive,raw,sevenzip)
        exe=W.unique(raw,"orca-slicer.exe" if engine=="OrcaSlicer" else "CuraEngine.exe")
        if W.digest(exe)!=EXE_HASHES[engine]:raise ValueError("Native executable hash mismatch")
        target.mkdir()
        runtime=target/"runtime";corresponding=target/"corresponding-source";corresponding.mkdir()
        source_meta=[]
        for filename,url,sha,prefix,license_name,license_id in SOURCES[engine]:
            src=source_dir/filename
            if not src.is_file() or W.digest(src)!=sha:raise ValueError("Missing or mismatched source archive: "+filename)
            shutil.copyfile(src,corresponding/filename)
            with zipfile.ZipFile(src) as z:
                license=z.read(prefix+"/"+license_name)
                if not license.strip():raise ValueError("Source licence missing")
                (corresponding/(filename+".LICENSE.txt")).write_bytes(license)
            source_meta.append({"file":filename,"url":url,"sha256":sha,"license":license_id})
        if engine=="OrcaSlicer":
            shutil.move(str(raw),runtime)
            write_profiles_orca(source_dir/SOURCES[engine][0][0],target/"profiles-source",SOURCES[engine][0][3])
            if not (runtime/"LICENSE.txt").is_file():raise ValueError("Orca binary licence missing")
            extra={"layout":"full official portable; subprocess CLI"}
        else:
            libs,system=copy_cura_minimal(raw,runtime)
            extra={"layout":"engine PE import closure; subprocess CLI","native_files":libs,"system_imports":system}
        notice={"component":engine,"status":"EXPERIMENTAL; no physical approval; no distribution authorization","upstream_sources":source_meta,
                "upstream_binary_sha256":W.PACKAGES[engine][1],"corresponding_sources_included":True,
                "remaining_distribution_review":["Third-party dependency notices and source obligations of shipped DLLs","Host/AGPL boundary legal review; no code fusion claimed"],
                **extra}
        (target/"NOTICE.json").write_text(json.dumps(notice,indent=2,ensure_ascii=False),encoding="utf8")
        records={x.relative_to(target).as_posix():W.digest(x) for x in target.rglob("*") if x.is_file()}
        manifest={"schema":"mesa3d.engine-component-candidate.v1","component":engine,"archive_sha256":W.PACKAGES[engine][1],
                  "exe_sha256":EXE_HASHES[engine],"files":records,"source_meta":source_meta,"runtime_files":sum(k.startswith("runtime/") for k in records),
                  "runtime_bytes":sum((target/k).stat().st_size for k in records if k.startswith("runtime/")),
                  "license_review_pending":True,"physical_validation":False}
        (target/"manifest.json").write_text(json.dumps(manifest,indent=2,sort_keys=True),encoding="utf8")
        return manifest

def verify(root,engine):
    root=root.resolve();manifest=json.loads((root/"manifest.json").read_text(encoding="utf8"))
    if manifest.get("schema")!="mesa3d.engine-component-candidate.v1" or manifest.get("component")!=engine or manifest.get("archive_sha256")!=W.PACKAGES[engine][1] or manifest.get("exe_sha256")!=EXE_HASHES[engine] or manifest.get("physical_validation") is not False:
        raise ValueError("Component manifest mismatch")
    for name,url,sha,_,_,_ in SOURCES[engine]:
        p=root/"corresponding-source"/name
        if not p.is_file() or W.digest(p)!=sha:raise ValueError("Corresponding source changed: "+name)
    expected=manifest["files"]
    actual={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file() and p.relative_to(root).as_posix()!="manifest.json"}
    if set(expected)!=actual:raise ValueError("Candidate file inventory differs")
    for rel,sha in expected.items():
        x=(root/rel)
        if not x.resolve().is_relative_to(root) or x.is_symlink() or W.digest(x)!=sha:raise ValueError("Candidate content mismatch: "+rel)
    exe=W.unique(root/"runtime","orca-slicer.exe" if engine=="OrcaSlicer" else "CuraEngine.exe")
    if W.digest(exe)!=EXE_HASHES[engine]:raise ValueError("Native executable hash mismatch")
    return manifest

def run_candidate(root,engine,work_parent=None):
    "No upstream download in runtime; exact component verified, then same synthetic frame."
    verify(root,engine)
    with tempfile.TemporaryDirectory(prefix="mesa3d-component-lab-",dir=work_parent) as td:
        work=Path(td);fixture=work/"frame.stl"
        fixture.write_bytes(W.binary_stl(*W.frame_mesh()))
        if engine=="OrcaSlicer":
            return W.run_orca(root/"runtime",work,fixture,profiles=root/"profiles-source")
        else:
            return W.run_cura(root/"runtime",work,fixture)

def component_root(engine):
    names={"OrcaSlicer":"experimental-orca-win64","CuraEngine":"experimental-cura-win64"}
    if engine not in names:raise ValueError("Unknown experimental motor")
    return Path(__file__).resolve().parent/"motores_embutidos"/names[engine]

def run_benchmark_candidate(engine,parts,settings,expected_layers):
    """Only laboratory endpoint. No production route or dispatch support."""
    if sys.platform!="win32":raise ValueError("Experimental candidate only Windows")
    root=component_root(engine)
    verify(root,engine)
    import prusa_local
    prusa_local.config(settings) # validate same bounds/settings shared with Prusa
    if settings["padrao"] not in ("grade","linhas") or settings.get("suporte") or settings.get("saia"):
        raise ValueError("Unsupported experimental settings")
    with tempfile.TemporaryDirectory(prefix="mesa3d-component-benchmark-") as td:
        work=Path(td);fixture=work/"benchmark.stl"
        prusa_local.stl(parts,settings["mesa"],fixture)
        if engine=="OrcaSlicer":
            record=W.run_orca(root/"runtime",work,fixture,profiles=root/"profiles-source",settings=settings,expected_layers=expected_layers)
        else:
            record=W.run_cura(root/"runtime",work,fixture,settings=settings,expected_layers=expected_layers)
        result=dict(record["attempts"][-1])
        result["tentativas"]=[{"sha256":x["sha256"],"alertas":x["preflight"]["total_alertas"],"candidato_estatico":x["candidato_estatico"]} for x in record["attempts"]]
        result["experimental"]=True;result["perfis_locais"]=True;result["permitir_envio"]=False;result["validacao_fisica"]=False
        return result

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--engine",choices=SOURCES,required=True);p.add_argument("--archives",type=Path,required=True);p.add_argument("--source-dir",type=Path,required=True);p.add_argument("--target",type=Path,required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    try:
        target=a.target.resolve();m=stage(a.engine,(a.archives/W.PACKAGES[a.engine][0]).resolve(),a.source_dir.resolve(),target)
        evidence=run_candidate(target,a.engine)
        report={"component":a.engine,"runtime_files":m["runtime_files"],"runtime_bytes":m["runtime_bytes"],"file_count":len(m["files"]),"source_meta":m["source_meta"],"evidence":evidence,"pass":evidence["pass"],"physical_validation":False,"production_available":False,"license_review_pending":True}
    except Exception as exc:
        report={"component":a.engine,"pass":False,"error":str(exc)[:1500],"physical_validation":False}
    a.report.write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps(report,indent=2,ensure_ascii=True));return 0 if report["pass"] else 2
if __name__=="__main__":raise SystemExit(main())
