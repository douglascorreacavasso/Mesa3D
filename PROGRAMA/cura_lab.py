"""Bancada isolada CuraEngine 5.14.1. Não acessa impressora nem perfil produtivo.
Apenas defaults oficiais herdados + parâmetros explícitos do cubo; não é o resolvedor de fórmulas do Cura.
Sem distribuição de binários/definições externas neste módulo.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import shutil
import sys
import struct
from pesquisa_fatiadores import inspect_candidate

PROFILE_HASHES = {
    "definitions/fdmprinter.def.json":"191e18a3a7cd27e4b7c74c2c66db9f44e3e0983f0e2d492fae32384e478f3b15",
    "definitions/two_trees_base.def.json":"b33b356778ac4d0461f43b72d20d94b90128db48e853acacfbae2afdd08cde65",
    "definitions/two_trees_bluer.def.json":"3b0e5c96030b2e4d042e3795d15c299b4cfee63ae13423245ac181c06c70d771",
    "definitions/fdmextruder.def.json":"e0b23f5b3c41e38cdccb3e6c003971207be166c538ed3ad5277bb84fab390af6",
    "extruders/two_trees_base_extruder_0.def.json":"1cc4c854577b09dbaca65c73d6991eb618571786deb808d93c4e920e763ba1b0",
}
ENGINE_HASH_LINUX = "20be72b568d2abbbe335c63e063ee68b0066843a802191042cb1b2cb76212f26"
LIB_HASHES_LINUX = {
    "libArcus.so":"f8a368d8ea23be345e11a9e70e98640db337db50fc126b2111a063ae701a3351",
    "libpolyclipping.so.22":"f0a0e3cb0fe30c0d69b25aaaa127c41d72dd9d7171fb1b36035438561df505e4",
    "libcura-formulae-engine.so":"db7ec3e4d35459c1ea629c25aa931d748deb21ad5c41149721c03c034268b073",
    "libtbbmalloc_proxy.so.2":"1b8e9fc1365b8e3d45579df4995183e944c2fbca8fee53fe91895be2e6227c02",
    "libtbb.so.12":"653ce862f4b4c43f4f8cfc6be2a078958af799eef2e8557277925fdfb11910c2",
    "libssl.so.3":"1e665313925e43503658e86579801cb21160dfb66bf5872a6a44a11633a88634",
    "libcrypto.so.3":"2697a7dadd681784a1b892e3d0607829cc7f418849256bc70ad4bcbea69f6eb7",
    "libtbbmalloc.so.2":"6999d3c43bda22b21a782c08bf53109f2750df9fd6d975df52a36984a04204cf",
}
FIXTURE_HASH = "896bdb8b218e48ad65e37084cce8f55d31eebb937b02c1240f0f42a7ab888fb8"

def cube_fixture():
    vertices=[(0,0,0),(20,20,0),(20,0,0),(0,20,0),(0,0,20),(20,0,20),(20,20,20),(0,20,20)]
    faces=[(0,1,2),(0,3,1),(4,5,6),(4,6,7),(0,2,5),(0,5,4),(2,1,6),(2,6,5),(1,3,7),(1,7,6),(3,0,4),(3,4,7)]
    return b"Mesa3D lab cube".ljust(80,b" ")+struct.pack("<I",len(faces))+b"".join(struct.pack("<12fH",0,0,0,*(n for i in face for n in vertices[i]),0) for face in faces)

def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()

def checked(root, rel, sha):
    p=(root/rel).resolve()
    if not p.is_relative_to(root.resolve()) or not p.is_file() or digest(p)!=sha:
        raise ValueError("Arquivo oficial ausente ou divergente: "+rel)
    return p

def defaults(tree):
    out={}
    for key,val in tree.items():
        if "default_value" in val:
            out[key]=val["default_value"]
        out.update(defaults(val.get("children",{})))
    return out

def resolve_profiles(root):
    by_name={Path(k).name.removesuffix(".def.json"):json.loads(checked(root,k,v).read_text(encoding="utf8")) for k,v in PROFILE_HASHES.items()}
    def resolve(name, seen=()):
        if name not in by_name or name in seen:
            raise ValueError("Herança não conhecida ou circular: "+name)
        j=by_name[name]
        out=resolve(j["inherits"],seen+(name,)) if j.get("inherits") else {}
        out.update(defaults(j.get("settings",{})))
        out.update({k:v["default_value"] for k,v in j.get("overrides",{}).items() if "default_value" in v})
        return out
    a=resolve("two_trees_bluer")
    b=resolve("two_trees_base_extruder_0")
    a.update(machine_width=235,machine_depth=235,machine_height=280,layer_height=.2,layer_height_0=.2,
             machine_start_gcode="G28",machine_end_gcode="M104 S0\nM140 S0\nM107",center_object=True,
             mesh_position_x=0,mesh_position_y=0,wall_line_count=2,infill_sparse_density=15,infill_pattern="lines",
             infill_line_width=.4,infill_line_distance=.4*100/15,top_layers=4,bottom_layers=3,roofing_layer_count=0,
             flooring_layer_count=0,adhesion_type="none",support_enable=False,relative_extrusion=False,
             wall_thickness=.8,top_bottom_thickness=.8,speed_print=50,speed_wall=30,speed_wall_0=25,
             speed_wall_x=35,speed_infill=50,speed_layer_0=20,speed_travel=100,acceleration_enabled=False,
             jerk_enabled=False,material_diameter=1.75,material_flow=100)
    b.update(machine_nozzle_size=.4,retraction_amount=1.5,retraction_speed=35,retraction_retract_speed=35,
             retraction_prime_speed=35,material_print_temperature=205,material_bed_temperature=60,
             material_print_temperature_layer_0=205,material_bed_temperature_layer_0=60,material_diameter=1.75,material_flow=100)
    return a,b

def run_linux(package, fixture):
    # Não executar outros arquivos/binários ou perfis escolhidos pela API. Somente bundle oficial já auditado.
    package=package.resolve(); fixture=fixture.resolve()
    engine=checked(package,"CuraEngine",ENGINE_HASH_LINUX)
    for rel,sha in LIB_HASHES_LINUX.items():
        checked(package,rel,sha)
    if not fixture.is_file() or digest(fixture)!=FIXTURE_HASH:
        raise ValueError("Bancada aceita somente o cubo sintético conhecido")
    resources=package/"share/cura/resources"
    a,b=resolve_profiles(resources)
    loader=package/"runtime/default/lib64/ld-linux-x86-64.so.2"
    if not loader.is_file() or not loader.resolve().is_relative_to(Path("/usr/lib").resolve()):
        raise ValueError("Runtime oficial Linux ausente")
    with tempfile.TemporaryDirectory(prefix="mesa-cura-lab-") as t:
        temp=Path(t)
        shutil.copyfile(fixture,temp/"cube.stl")
        # -r documentado no CommandLine.cpp: reduz argumentos, mas não resolve fórmulas.
        cfg=temp/"resolved.json"; cfg.write_text(json.dumps({"global":a,"extruder.0":b},ensure_ascii=True),encoding="utf8")
        out=temp/"cube.gcode"
        d=resources/"definitions"; e=resources/"extruders"
        command=[str(loader),"--library-path",os.pathsep.join(str(x) for x in (package,package/"runtime/default/lib/x86_64-linux-gnu",package/"runtime/default/lib64")),
                 str(engine),"slice","-m2","-v","-d",os.pathsep.join((str(d),str(e))),"-j",str(d/"two_trees_bluer.def.json"),
                 "-r",str(cfg),"-l",str(temp/"cube.stl"),"-o",str(out)]
        proc=subprocess.run(command,cwd=temp,env={k:v for k,v in os.environ.items() if not k.startswith("LD_")},stdin=subprocess.DEVNULL,capture_output=True,text=True,encoding="utf8",errors="replace",timeout=90)
        if proc.returncode or not out.is_file() or not out.stat().st_size:
            raise RuntimeError("Cura não gerou G-code válido: "+proc.stderr[-1000:])
        r=inspect_candidate("CuraEngine",out.read_text(encoding="utf8"),"Cura 5.14.1 official Linux, fixed synthetic nominal fixture")
        r["settings_sha256"]={k:hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":")).encode()).hexdigest() for k,x in (("machine",a),("extruder",b))}
        r["gcode_bytes"]=out.stat().st_size
        r["layers_reported"]=next((int(x.split(":")[1]) for x in out.read_text().splitlines() if x.startswith(";LAYER_COUNT:")),None)
        return r

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package",type=Path,required=True)
    parser.add_argument("--fixture",type=Path)
    args=parser.parse_args()
    if sys.platform!="linux":parser.error("Bancada atual somente Linux; pacote e execução Windows não homologados.")
    if args.fixture:
        result=run_linux(args.package,args.fixture)
    else:
        with tempfile.TemporaryDirectory(prefix="mesa-cube-fixture-") as t:
            fixture=Path(t)/"cube.stl"; fixture.write_bytes(cube_fixture())
            result=run_linux(args.package,fixture)
    print(json.dumps(result,ensure_ascii=False,indent=2))
    sys.exit(0 if result["candidato_estatico"] else 2)
