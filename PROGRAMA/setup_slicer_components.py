"""Mesa3D candidate setup: materialize independent upstream native engines under staged application only.
No separate app instalation, no printer interaction, no serial, no external executable registration.
Downloads only during setup; runtime uses verified local components.
"""
import argparse, hashlib, json, os, shutil, sys, tempfile, time, uuid
from pathlib import Path
from urllib.request import Request, urlopen
import windows_slicer_lab as W
import staged_slicer_lab as S
import orca_minimal_lab as M

ENGINES={"OrcaSlicer":"experimental-orca-win64","CuraEngine":"experimental-cura-win64"}
RELEASES={
 "OrcaSlicer":"https://github.com/OrcaSlicer/OrcaSlicer/releases/download/v2.5.5/",
 "CuraEngine":"https://github.com/Ultimaker/Cura/releases/download/5.14.1/",
}
EXTRACTORS={
 "7zr.exe":("https://github.com/ip7z/7zip/releases/download/26.06/7zr.exe","e80db2dad715a6c5adabe292d31ed54e11f4e9b99ca349827b50573b175891bc"),
 "7z2606-x64.exe":("https://github.com/ip7z/7zip/releases/download/26.06/7z2606-x64.exe","9b697f65ecc2d9b0152f5ee96d72dde522a7827690349d9307935dacf40f42ec")
}
MARKER=".mesa3d-candidate-setup-stage"
TOKEN="Mesa3D candidate setup stage v1"
GIB=1024**3

def fetch(url,target,sha):
    if not url.startswith(("https://github.com/","https://codeload.github.com/")):raise ValueError("Unapproved source")
    if target.exists():
        if W.digest(target)==sha:return target
        raise ValueError("Cached download differs: "+target.name)
    part=target.with_name(target.name+".part")
    try:
        h=hashlib.sha256();size=0
        with urlopen(Request(url,headers={"User-Agent":"Mesa3D-component-setup"}),timeout=120) as inp,part.open("xb") as out:
            while True:
                b=inp.read(1024*1024)
                if not b:break
                size+=len(b)
                if size>600_000_000:raise ValueError("Archive exceeded bounded size")
                h.update(b);out.write(b)
        if h.hexdigest()!=sha:raise ValueError("Official download hash differs: "+target.name)
        part.replace(target);return target
    finally:
        if part.exists():part.unlink()

def bootstrap_extractor(work):
    # 7zr reads the official SFX as an archive; the 7-Zip installer is NEVER run.
    paths={name:fetch(url,work/name,sha) for name,(url,sha) in EXTRACTORS.items()}
    dest=work/"portable-extraction-tool";dest.mkdir()
    r=W.command([paths["7zr.exe"],"x","-y",f"-o{dest}",paths["7z2606-x64.exe"]],work,timeout=120)
    if r.returncode:raise RuntimeError("Could not unpack verified 7-Zip tool: "+(r.stdout+r.stderr)[-1000:])
    tool=W.unique(dest,"7z.exe");dll=W.unique(dest,"7z.dll")
    if tool.parent!=dll.parent:raise ValueError("Portable extractor incomplete")
    return tool

def require_stage(program):
    program=program.resolve();marker=program/MARKER
    if not marker.is_file() or marker.is_symlink() or marker.read_text(encoding="utf-8-sig").strip()!=TOKEN:
        raise ValueError("Refuse active/non-staged installation; run through Mesa3D candidate installer only.")
    components=program/"motores_embutidos";components.mkdir(exist_ok=True)
    return components

def work_base(explicit):
    if explicit:
        d=Path(explicit).resolve()
        if not d.is_dir():raise ValueError("Explicit work root missing")
    else:
        e=Path("E:/")
        d=e if e.is_dir() and shutil.disk_usage(e).free>=3*GIB else Path(tempfile.gettempdir()).resolve()
    if shutil.disk_usage(d).free<3*GIB:raise ValueError("Need at least 3 GiB free for verified temporary materialization")
    return d

def verify_pair(components):
    return {engine:S.verify(components/name,engine) for engine,name in ENGINES.items()}

def commit_pair(components,prepared,validate=S.verify,hook=None):
    """All candidates checked before any replacement; rollback original directories on any failure."""
    tx=components/(".candidate-slicer-tx-"+uuid.uuid4().hex);tx.mkdir()
    pending={};backups={};installed=[]
    try:
        for engine,name in ENGINES.items():
            new=tx/("new-"+name);shutil.copytree(prepared[engine],new);validate(new,engine);pending[engine]=new
        if hook:hook("prepared",None)
        for engine,name in ENGINES.items():
            target=components/name
            if target.exists():
                if target.is_symlink() or not target.is_dir():raise ValueError("Existing component is not a normal directory")
                backup=tx/("old-"+name);target.rename(backup);backups[engine]=backup
            pending[engine].rename(target);installed.append(engine)
            if hook:hook("installed",engine)
        verify={engine:validate(components/name,engine) for engine,name in ENGINES.items()}
    except BaseException:
        try:
            for engine in reversed(installed):
                target=components/ENGINES[engine]
                if target.exists():target.rename(tx/("failed-"+ENGINES[engine]))
            for engine,b in backups.items():
                if b.exists():b.rename(components/ENGINES[engine])
        except Exception as rollback_error:
            raise RuntimeError("Rollback incomplete; preserve transaction at "+str(tx)) from rollback_error
        shutil.rmtree(tx)
        raise
    else:
        try:shutil.rmtree(tx)
        except OSError as e:print("Verified commit; cleanup pending at",tx,repr(e),flush=True)
        return verify

def matching(full,reduced):
    a=full["attempts"][-1];b=reduced["attempts"][-1]
    keys=("depositos","extrusao_xy_descontada_retracao_mm","limites_deposicao_mm","primeiro_z_mm","ultimo_z_deposicao_mm","distancia_deposicao_xy_mm")
    return full["pass"] and reduced["pass"] and a["camadas_reportadas"]==b["camadas_reportadas"] and all(a["metricas"][k]==b["metricas"][k] for k in keys)

def setup(program,prefer_work=None):
    if sys.platform!="win32":raise ValueError("Windows x64 candidate only")
    components=require_stage(program)
    if shutil.disk_usage(components).free<GIB:raise ValueError("Need at least 1 GiB free at staged Mesa3D destination")
    base=work_base(prefer_work)
    print("Component source/staging volume:",base.anchor,flush=True)
    with tempfile.TemporaryDirectory(prefix="Mesa3D-slicer-setup-",dir=base) as td:
        work=Path(td);archives=work/"archives";source=work/"sources";archives.mkdir();source.mkdir()
        print("Downloading and checking official archives only...",flush=True)
        for engine,(name,sha) in W.PACKAGES.items():
            fetch(RELEASES[engine]+name,archives/name,sha)
            for filename,url,src_sha,*_ in S.SOURCES[engine]:fetch(url,source/filename,src_sha)
        sevenzip=bootstrap_extractor(work)
        print("Preparing verified native components and corresponding source...",flush=True)
        full=work/"orca-full";cura=work/"cura";mini=work/"orca-reduced"
        S.stage("OrcaSlicer",archives/W.PACKAGES["OrcaSlicer"][0],source,full,work_parent=work)
        S.stage("CuraEngine",archives/W.PACKAGES["CuraEngine"][0],source,cura,sevenzip=sevenzip,work_parent=work)
        full_test=S.run_candidate(full,"OrcaSlicer",work_parent=work)
        cura_test=S.run_candidate(cura,"CuraEngine",work_parent=work)
        if not full_test["pass"] or not cura_test["pass"]:raise RuntimeError("Internal native engines failed static fixture test; preserving previous installation.")
        try:
            M.reduce_component(full,mini);mini_test=S.run_candidate(mini,"OrcaSlicer",work_parent=work)
            if not matching(full_test,mini_test):raise RuntimeError("Reduced Orca differs from verified full geometry")
            choice,reason=mini,"reduced Orca verified on this machine"
        except (ValueError,OSError,RuntimeError) as e:
            choice,reason=full,"full Orca verified; reduced variant not accepted: "+str(e)[:300]
            mini_test=None
        print("Materializing both internal components; no separate app installation.",flush=True)
        summary={"schema":"mesa3d.component-setup.v1","status":"candidate","orca_variant":reason,"physical_validation":False,"production_dispatch":False,
                 "source_cache_volume":base.anchor,"orca_fixture":mini_test if choice==mini else full_test,"cura_fixture":cura_test,
                 "third_party_source_review":"Official direct downloads; no binary redistribution by Mesa3D repo; preserved corresponding source/notice"}
        manifest=commit_pair(components,{"OrcaSlicer":choice,"CuraEngine":cura})
        summary["components"]={k:{"runtime_files":v["runtime_files"],"runtime_bytes":v["runtime_bytes"],"exe_sha256":v["exe_sha256"],"source_meta":v["source_meta"]} for k,v in manifest.items()}
        # Receipt is outside component manifests. Old installed app still untouched by stage.
        receipt=components/"SLICER-COMPONENTS.json";tmp=receipt.with_name(receipt.name+".tmp")
        tmp.write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf8");tmp.replace(receipt)
        return summary

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--program-root",required=True,type=Path);p.add_argument("--work-root",type=Path);p.add_argument("--verify-only",action="store_true");p.add_argument("--report",type=Path)
    a=p.parse_args()
    if a.verify_only:
        root=a.program_root.resolve()/"motores_embutidos";m=verify_pair(root)
        summary={"verified":True,"components":{k:{"runtime_bytes":v["runtime_bytes"],"runtime_files":v["runtime_files"]} for k,v in m.items()},"physical_validation":False}
    else:summary=setup(a.program_root,a.work_root)
    if a.report:a.report.write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps(summary,indent=2,ensure_ascii=True))
    return 0

if __name__=="__main__":raise SystemExit(main())
