"""Reduce only an isolated Orca candidate and compare native CLI against its full bundle.
No install, no printer, no binary publication. Eliminated resources are logged.
"""
import argparse
import json
from pathlib import Path
import shutil
import tempfile
import staged_slicer_lab as S
import windows_slicer_lab as W

REMOVE=("runtime/resources/hms","runtime/resources/tools","runtime/resources/web","runtime/resources/images","runtime/resources/fonts",
        "runtime/resources/textures","runtime/resources/handy_models","runtime/resources/calib","runtime/resources/tooltip","runtime/python")

def reduce_component(full,target):
    full=full.resolve();target=target.resolve()
    m=S.verify(full,"OrcaSlicer")
    if target.exists():raise ValueError("Reduced candidate must be new")
    removed=[]
    for rel in REMOVE:
        p=full/rel
        if p.is_dir():removed.append({"path":rel,"bytes":sum(x.stat().st_size for x in p.rglob("*") if x.is_file())})
    omit={x["path"] for x in removed}
    def ignore(directory,children):
        rel=Path(directory).relative_to(full)
        return [name for name in children if (rel/name).as_posix() in omit or (rel/name).as_posix()=="manifest.json"]
    shutil.copytree(full,target,ignore=ignore)
    notice=json.loads((target/"NOTICE.json").read_text(encoding="utf8"))
    notice.update(layout="experimental reduced Orca; permitted operations tested only in CLI",removed_gui_resources=removed)
    (target/"NOTICE.json").write_text(json.dumps(notice,indent=2,ensure_ascii=False),encoding="utf8")
    records={p.relative_to(target).as_posix():W.digest(p) for p in target.rglob("*") if p.is_file()}
    m.update(files=records,runtime_files=sum(k.startswith("runtime/") for k in records),
             runtime_bytes=sum((target/k).stat().st_size for k in records if k.startswith("runtime/")),removed_gui_resources=removed)
    (target/"manifest.json").write_text(json.dumps(m,sort_keys=True,indent=2),encoding="utf8")
    S.verify(target,"OrcaSlicer")
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--archives",type=Path,required=True);p.add_argument("--source-dir",type=Path,required=True);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
    result={"component":"OrcaSlicer","physical_validation":False,"production_available":False,"license_review_pending":True}
    try:
        with tempfile.TemporaryDirectory(prefix="mesa3d-orca-reduction-") as t:
            t=Path(t);full=t/"full";minimal=t/"reduced"
            orig=S.stage("OrcaSlicer",(a.archives/W.PACKAGES["OrcaSlicer"][0]).resolve(),a.source_dir.resolve(),full)
            before=S.run_candidate(full,"OrcaSlicer")
            reduced=reduce_component(full,minimal);after=S.run_candidate(minimal,"OrcaSlicer")
            b=before["attempts"][-1];c=after["attempts"][-1]
            keys=("depositos","extrusao_xy_descontada_retracao_mm","limites_deposicao_mm","primeiro_z_mm","ultimo_z_deposicao_mm",
                  "distancia_deposicao_xy_mm")
            matching=all(b["metricas"][k]==c["metricas"][k] for k in keys) and b["camadas_reportadas"]==c["camadas_reportadas"]
            result.update(full_runtime_files=orig["runtime_files"],full_runtime_bytes=orig["runtime_bytes"],
               runtime_files=reduced["runtime_files"],runtime_bytes=reduced["runtime_bytes"],removed_gui_resources=reduced["removed_gui_resources"],
               saved_runtime_bytes=orig["runtime_bytes"]-reduced["runtime_bytes"],before=before,after=after,
               same_geometry_metrics=matching,pass_=before["pass"] and after["pass"] and matching and reduced["runtime_bytes"]<orig["runtime_bytes"])
            result["pass"]=result.pop("pass_")
    except Exception as e:
        result.update(pass_=False,error=str(e)[:2000]);result["pass"]=result.pop("pass_")
    a.report.write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8");print(json.dumps(result,indent=2,ensure_ascii=True))
    return 0 if result["pass"] else 2
if __name__=="__main__":raise SystemExit(main())
