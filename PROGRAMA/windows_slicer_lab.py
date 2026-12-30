"""Bancada Windows isolada, motores upstream verificados por hash de pacote.
Não instala, não altera perfis/firmware, não publica G-code; usa STL sintético.
Não declara equivalência física ou integração no instalador.
"""
from pathlib import Path
import argparse, base64, hashlib, json, os, re, subprocess, sys, tempfile, zipfile, struct, shutil, time
from urllib.request import urlopen, Request
from urllib.parse import quote
from pesquisa_fatiadores import inspect_candidate
import cura_lab

ORCA_VERSION="2.5.5"
CURA_VERSION="5.14.1"
PACKAGES={
 "OrcaSlicer": ("OrcaSlicer_Windows_V2.5.5_x64_portable.zip","19c4abb7d29fc779bdd40c5cd3c2e2ec4b9f02dec4ca3f14325f6677e58a4a3e"),
 "CuraEngine": ("UltiMaker-Cura-5.14.1-win64-X64.exe","a81e9f821e798597922d451acff0e01ce8759141751893a3da2cfd6f135b9c66"),
}
def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
    return h.hexdigest()

def command(args, cwd, timeout=180):
    env=dict(os.environ); env.update(HOME=str(cwd/"home"),APPDATA=str(cwd/"appdata"),LOCALAPPDATA=str(cwd/"localappdata"),USERPROFILE=str(cwd/"user"))
    for key in ("HOME","APPDATA","LOCALAPPDATA","USERPROFILE"):Path(env[key]).mkdir(parents=True,exist_ok=True)
    return subprocess.run([str(x) for x in args],cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,errors="replace",timeout=timeout,
                          stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))

def extract(name,archive,folder,sevenzip=None):
    expected=PACKAGES[name]
    if archive.name!=expected[0] or digest(archive)!=expected[1]:raise ValueError("Arquivo upstream inválido.")
    folder.mkdir()
    if name=="OrcaSlicer":
        with zipfile.ZipFile(archive) as z:
            for entry in z.infolist():
                path=(folder/entry.filename).resolve()
                if not path.is_relative_to(folder.resolve()) or entry.external_attr>>16 & 0o170000 == 0o120000:raise ValueError("Entrada inválida.")
            z.extractall(folder)
    else:
        r=command([sevenzip or "7z","x","-y",f"-o{folder}",archive],folder,timeout=240)
        if r.returncode:raise RuntimeError("Não foi possível extrair pacote oficial sem instalar: "+r.stderr[-1000:])

def unique(root, pattern):
    xs=[p for p in root.rglob(pattern) if p.is_file()]
    if len(xs)!=1:raise ValueError(f"Esperado um {pattern}; total {len(xs)}")
    return xs[0]

def frame_mesh():
    # Union of two rings and 4 connecting ribs; all widths nominal 0.45 mm.
    # All grid edges tessellated identically across neighbouring faces.
    w=.45; h=5.; shift=107.5
    bounds=sorted({0,w,5-w/2,5+w/2,10-w/2,10+w/2,15-w/2,15+w/2,20-w,20})
    def fill(x,y):
        outer=min(x,y,20-x,20-y)<w
        inner=(5-w/2<x<15+w/2 and 5-w/2<y<15+w/2 and min(abs(x-5),abs(x-15),abs(y-5),abs(y-15))<w/2)
        ribs=(abs(x-10)<w/2 or abs(y-10)<w/2) and not (5<x<15 and 5<y<15)
        return outer or inner or ribs
    cells={(i,j) for i in range(len(bounds)-1) for j in range(len(bounds)-1)
           if fill((bounds[i]+bounds[i+1])/2,(bounds[j]+bounds[j+1])/2)}
    verts=[]; vi={}; faces=[]
    def v(t):
        if t not in vi: vi[t]=len(verts);verts.append(t)
        return vi[t]
    def quad(*a):
        ids=[v(p) for p in a];faces.extend([(ids[0],ids[1],ids[2]),(ids[0],ids[2],ids[3])])
    for i,j in sorted(cells):
        x0,x1=shift+bounds[i],shift+bounds[i+1];y0,y1=shift+bounds[j],shift+bounds[j+1]
        a,b,c,d=(x0,y0,0.),(x1,y0,0.),(x1,y1,0.),(x0,y1,0.)
        A,B,C,D=(x0,y0,h),(x1,y0,h),(x1,y1,h),(x0,y1,h)
        quad(a,d,c,b);quad(A,B,C,D)
        if (i-1,j) not in cells:quad(a,A,D,d)
        if (i+1,j) not in cells:quad(b,c,C,B)
        if (i,j-1) not in cells:quad(a,b,B,A)
        if (i,j+1) not in cells:quad(d,D,C,c)
    return verts,faces

def binary_stl(verts,faces):
    return b"Mesa3D lab frame 20".ljust(80,b" ")+struct.pack("<I",len(faces))+b"".join(struct.pack("<12fH",0,0,0,*(z for v in f for z in verts[v]),0) for f in faces)

ORCA_PROFILE_PINS={
    "resources/profiles/Creality/machine/Creality Ender-3 S1 0.4 nozzle.json": "c6366b740dd05cc6d85edf1522d19e943824ac35",
    "resources/profiles/Creality/machine/fdm_creality_common.json": "1defbe311ed5e15bc039218357cb74d9dbcb9fc1",
    "resources/profiles/Creality/machine/fdm_machine_common.json": "88b73d03e3e082d4a2e70ac53f8df67d612ee363",
    "resources/profiles/Creality/process/0.20mm Standard @Creality Ender3S1.json": "34670dbacf168a1caec6044f02c98f16b2e2b648",
    "resources/profiles/Creality/process/fdm_process_creality_common.json": "2fccc865d8b51f0af55b9a990b9724ef05036be5",
    "resources/profiles/Creality/process/fdm_process_common.json": "d7da41458a1a5a005e359a83bf006d3d4410f9ce",
    "resources/profiles/Creality/filament/CR-PLA @Ender-3 S1-all.json": "de69653dc1e819819f10921b28b51973c5e3810e",
    "resources/profiles/Creality/filament/fdm_filament_pla.json": "ef1a11694d9abf5c04df04dc4560a23b5800d586",
    "resources/profiles/Creality/filament/fdm_filament_common.json": "9294e67f0f86f7b241f74d6bf818dad0a916b2a7"
}

def fetch_orca_profiles(work):
    # Portable release may not include readable source profiles. Retrieve exact upstream blobs only,
    # verify Git content IDs, and keep only within the temporary laboratory.
    profiles=work/"profiles-source"
    for rel,pin in ORCA_PROFILE_PINS.items():
        url="https://raw.githubusercontent.com/OrcaSlicer/OrcaSlicer/v2.5.5/"+quote(rel,safe="/")
        with urlopen(Request(url,headers={"User-Agent":"Mesa3D-offline-lab"}),timeout=40) as r:
            data=r.read(2_000_001)
        if len(data)>2_000_000 or hashlib.sha1(b"blob "+str(len(data)).encode()+bytes([0])+data).hexdigest()!=pin:
            raise ValueError("Perfil fonte Orca divergente: "+rel)
        dst=profiles/rel.removeprefix("resources/profiles/");dst.parent.mkdir(parents=True,exist_ok=True);dst.write_bytes(data)
    return profiles

def flatten(path,seen=()):
    if path in seen or not path.is_file():raise ValueError("Herança upstream ausente/circular: "+path.name)
    j=json.loads(path.read_text(encoding="utf-8-sig")); parent=j.get("inherits")
    data=flatten(path.with_name(parent+".json"),seen+(path,)) if parent else {}
    data.update(j);data.pop("inherits",None)
    return data

def orca_configs(profiles,work,emit,settings=None):
    base=profiles/"Creality"
    m=flatten(base/"machine"/"Creality Ender-3 S1 0.4 nozzle.json")
    p=flatten(base/"process"/"0.20mm Standard @Creality Ender3S1.json")
    f=flatten(base/"filament"/"CR-PLA @Ender-3 S1-all.json")
    m.update(printable_area=["0x0","235x0","235x235","0x235"],printable_height="280",nozzle_diameter=["0.4"],
             retraction_length=["1.5"],retraction_speed=["35"],deretraction_speed=["35"],emit_machine_limits_to_gcode="1" if emit else "0",
             machine_start_gcode="G90\nM83\nM140 S60\nM104 S205\nG28\nM190 S60\nM109 S205",
             machine_end_gcode="M104 S0\nM140 S0\nM107",single_extruder_multi_material="0",z_hop=["0"])
    p.update(layer_height="0.2",initial_layer_print_height="0.2",wall_loops="1",line_width="0.45",outer_wall_line_width="0.45",
             inner_wall_line_width="0.45",initial_layer_line_width="0.45",sparse_infill_line_width="0.45",sparse_infill_density="0%",
             top_shell_layers="0",bottom_shell_layers="0",top_shell_thickness="0",bottom_shell_thickness="0",skirt_loops="0",
             enable_support="0",brim_type="no_brim",brim_width="0",enable_prime_tower="0",enable_arc_fitting="0",detect_thin_wall="1",
             elefant_foot_compensation="0",outer_wall_speed="25",inner_wall_speed="25",initial_layer_speed="20",travel_speed="100")
    f.update(filament_diameter=["1.75"],filament_flow_ratio=["1"],nozzle_temperature=["205"],nozzle_temperature_initial_layer=["205"],
             hot_plate_temp=["60"],hot_plate_temp_initial_layer=["60"],cool_plate_temp=["60"],cool_plate_temp_initial_layer=["60"],
             textured_plate_temp=["60"],textured_plate_temp_initial_layer=["60"],filament_retraction_length=["1.5"],filament_retraction_speed=["35"],
             filament_deretraction_speed=["35"],filament_start_gcode=[""],filament_end_gcode=[""])
    if settings:
        q=settings
        m.update(printable_area=["0x0",f'{q["mesa"][0]}x0',f'{q["mesa"][0]}x{q["mesa"][1]}',f'0x{q["mesa"][1]}'],
                 printable_height=str(q["mesa"][2]),nozzle_diameter=[str(q["bico"])],retraction_length=[str(q["retracao"])],
                 retraction_speed=[str(q["vel_retracao"])],deretraction_speed=[str(q["vel_retracao"])],
                 machine_start_gcode=f'G90\nM83\nM140 S{q["temp_mesa"]}\nM104 S{q["temp_bico_primeira"]}\nG28\nM190 S{q["temp_mesa"]}\nM109 S{q["temp_bico_primeira"]}')
        p.update(layer_height=str(q["altura_camada"]),initial_layer_print_height=str(q["primeira_camada"]),
                 wall_loops=str(q["paredes"]),line_width=str(q["largura_linha"]),outer_wall_line_width=str(q["largura_linha"]),
                 inner_wall_line_width=str(q["largura_linha"]),initial_layer_line_width=str(q["largura_linha"]),
                 sparse_infill_line_width=str(q["largura_linha"]),sparse_infill_density=str(q["preenchimento"])+"%",
                 sparse_infill_pattern={"grade":"grid","linhas":"rectilinear"}[q["padrao"]],
                 top_shell_layers=str(q["camadas_topo"]),bottom_shell_layers=str(q["camadas_base"]),
                 outer_wall_speed=str(q["vel_parede"]),inner_wall_speed=str(q["vel_parede"]),
                 sparse_infill_speed=str(q["vel_preenchimento"]),initial_layer_speed=str(q["vel_primeira"]),travel_speed=str(q["vel_viagem"]))
        f.update(filament_diameter=[str(q["filamento"])],nozzle_temperature=[str(q["temp_bico"])],
                 nozzle_temperature_initial_layer=[str(q["temp_bico_primeira"])],hot_plate_temp=[str(q["temp_mesa"])],
                 hot_plate_temp_initial_layer=[str(q["temp_mesa"])],cool_plate_temp=[str(q["temp_mesa"])],
                 cool_plate_temp_initial_layer=[str(q["temp_mesa"])],textured_plate_temp=[str(q["temp_mesa"])],
                 textured_plate_temp_initial_layer=[str(q["temp_mesa"])],filament_retraction_length=[str(q["retracao"])],
                 filament_retraction_speed=[str(q["vel_retracao"])],filament_deretraction_speed=[str(q["vel_retracao"])])
    paths=[]
    for name,data in (("machine",m),("process",p),("filament",f)):
        path=work/(name+".json");path.write_text(json.dumps(data,sort_keys=True,ensure_ascii=False),encoding="utf8");paths.append(path)
    return paths

def result_file(folder):
    files=list(folder.rglob("plate_1.gcode"))
    if len(files)==1:return files[0].read_text(encoding="utf8")
    zips=list(folder.glob("*.3mf"))
    if len(zips)==1:
        with zipfile.ZipFile(zips[0]) as z:
            members=[n for n in z.namelist() if n.endswith("plate_1.gcode")]
            if len(members)==1 and z.getinfo(members[0]).file_size<=3_000_000:return z.read(members[0]).decode("utf8")
    raise RuntimeError("Motor não produziu exatamente um G-code válido.")

def layer_count(text):
    matches=re.findall(r"(?m)^;\s*(?:LAYER_COUNT:|total layer number\s*[:=]\s*)(\d+)",text,re.I)
    return int(matches[-1]) if matches else len(re.findall(r"(?mi)^;\s*(?:LAYER_CHANGE|CHANGE_LAYER|LAYER:\d+)\s*$",text)) or None

def evaluate(name,text,provenance,expected_layers=25):
    r=inspect_candidate(name,text,provenance)
    r["camadas_reportadas"]=layer_count(text)
    if r["camadas_reportadas"]!=expected_layers:
        r["candidato_estatico"]=False;r["erro"]="Número de camadas diferente da geometria nominal"
    return r

def run_orca(root,work,fixture,profiles=None,settings=None,expected_layers=25):
    exe=unique(root,"orca-slicer.exe")
    profiles= profiles if profiles is not None else fetch_orca_profiles(work)
    attempts=[]
    for emit in (True,False):
        dest=work/("initial" if emit else "corrected");dest.mkdir()
        machine,process,filament=orca_configs(profiles,dest,emit,settings)
        r=command([exe,"--datadir",dest/"orca-data","--load-settings",f"{machine};{process}","--load-filaments",filament,
                   "--slice","0","--strict","--outputdir",dest,"--export-3mf","frame.3mf",fixture],dest)
        if r.returncode:raise RuntimeError("Orca retornou "+str(r.returncode)+": "+(r.stdout+r.stderr)[-2000:])
        out=result_file(dest);report=evaluate("OrcaSlicer",out,"Orca 2.5.5 Windows official portable, reference nominal",expected_layers)
        report["emit_machine_limits_to_gcode"]=emit
        attempts.append(report)
        if report["candidato_estatico"]:break
        issues=set(report["preflight"]["comandos_nao_analisados"])
        if not emit or not issues or not issues<={"M201","M203","M205"}:break
        if report["preflight"]["total_alertas"]!=len(report["preflight"]["alertas"]):break
        if any(not x["erro"].startswith("Comando não permitido neste perfil: M20") for x in report["preflight"]["alertas"]):break
    return {"exe_sha256":digest(exe),"attempts":attempts,"pass":attempts[-1]["candidato_estatico"]}

def run_cura(root,work,fixture,settings=None,expected_layers=25):
    exe=unique(root,"CuraEngine.exe")
    donor=unique(root,"two_trees_bluer.def.json")
    resources=donor.parent.parent
    # Windows release profile may differ from Linux; fail if not byte-exact.
    a,b=cura_lab.resolve_profiles(resources)
    a.update(wall_line_count=1,wall_thickness=.45,line_width=.45,wall_line_width_0=.45,wall_line_width_x=.45,
             layer_height=.2,layer_height_0=.2,top_layers=0,bottom_layers=0,top_bottom_thickness=0,
             infill_sparse_density=0,infill_line_distance=0,fill_outline_gaps=True)
    if settings:
        q=settings;density=q["preenchimento"];width=q["largura_linha"];pattern={"grade":"grid","linhas":"lines"}[q["padrao"]]
        a.update(machine_width=q["mesa"][0],machine_depth=q["mesa"][1],machine_height=q["mesa"][2],
                 machine_start_gcode="G28",wall_line_count=q["paredes"],wall_thickness=width*q["paredes"],line_width=width,
                 wall_line_width_0=width,wall_line_width_x=width,skin_line_width=width,infill_line_width=width,
                 layer_height=q["altura_camada"],layer_height_0=q["primeira_camada"],top_layers=q["camadas_topo"],bottom_layers=q["camadas_base"],
                 top_bottom_thickness=max(q["camadas_topo"],q["camadas_base"])*q["altura_camada"],infill_sparse_density=density,
                 infill_pattern=pattern,infill_line_distance=(width*100/density*(2 if pattern=="grid" else 1) if density else 0),
                 speed_print=q["vel_parede"],speed_wall=q["vel_parede"],speed_wall_0=q["vel_parede"],speed_wall_x=q["vel_parede"],
                 speed_infill=q["vel_preenchimento"],speed_layer_0=q["vel_primeira"],speed_travel=q["vel_viagem"],material_diameter=q["filamento"])
        b.update(machine_nozzle_size=q["bico"],retraction_amount=q["retracao"],retraction_speed=q["vel_retracao"],
                 retraction_retract_speed=q["vel_retracao"],retraction_prime_speed=q["vel_retracao"],material_print_temperature=q["temp_bico"],
                 material_bed_temperature=q["temp_mesa"],material_print_temperature_layer_0=q["temp_bico_primeira"],
                 material_bed_temperature_layer_0=q["temp_mesa"],material_diameter=q["filamento"])
    cfg=work/"resolved.json";cfg.write_text(json.dumps({"global":a,"extruder.0":b}),encoding="utf8")
    output=work/"frame.gcode";d=resources/"definitions";e=resources/"extruders"
    num=command([exe,"slice","-m2","-v","-d",os.pathsep.join((str(d),str(e))),"-j",d/"two_trees_bluer.def.json",
                 "-r",cfg,"-l",fixture,"-o",output],work)
    if num.returncode or not output.is_file() or not output.stat().st_size:raise RuntimeError("Cura falhou: "+(num.stderr+num.stdout)[-2000:])
    report=evaluate("CuraEngine",output.read_text(encoding="utf8"),"Cura 5.14.1 Windows release, nominal synthetic",expected_layers)
    return {"exe_sha256":digest(exe),"attempts":[report],"pass":report["candidato_estatico"]}

def run_internal(verts,faces,work):
    import embedded_scan,prusa_local
    pack=lambda fmt,seq:base64.b64encode(struct.pack("<"+fmt*len(seq),*seq)).decode()
    p=[{"posicoes":pack("f",[t for x,y,z in verts for t in (x,z,-y)]),
        "indices":pack("I",[i for face in faces for i in (face[0],face[2],face[1])])}]
    a=dict(mesa=[235,235,280],bico=.4,filamento=1.75,altura_camada=.2,primeira_camada=.2,largura_linha=.45,
           paredes=1,camadas_topo=0,camadas_base=0,preenchimento=0,padrao="linhas",retracao=1.5,vel_retracao=35,
           temp_bico=205,temp_bico_primeira=205,temp_mesa=60,vel_parede=25,vel_preenchimento=50,
           vel_viagem=100,vel_primeira=20,suporte=False,saia=False,manter_posicao=True)
    out={}
    for name,fn in (("SCAN3D",lambda:embedded_scan.slicer().fatiar(p,a)["gcode"]),
                    ("PrusaSlicer",lambda:prusa_local.slice_model(p,a,work)["texto_gcode"])):
        try:
            report=evaluate(name,fn(),"internal candidate motor; same synthetic geometry")
            out[name]={"pass":report["candidato_estatico"],"attempts":[report]}
        except Exception as exc:out[name]={"pass":False,"error":str(exc)[:1500]}
    return out

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument("--archives",type=Path,required=True);parser.add_argument("--report",type=Path,required=True)
    parser.add_argument("--compare-internal",action="store_true");parser.add_argument("--engine",choices=tuple(PACKAGES)+("both",),default="both");args=parser.parse_args()
    if sys.platform!="win32":parser.error("Windows candidate only")
    result={"schema":"mesa3d.windows-isolated-slicer-lab.v1","physical_validation":False,"allow_dispatch":False,"engines":{}}
    with tempfile.TemporaryDirectory(prefix="mesa3d-external-slicers-") as td:
        work=Path(td);v,f=frame_mesh();fixture=work/"frame.stl";fixture.write_bytes(binary_stl(v,f))
        result["fixture_sha256"]=digest(fixture);result["geometry"]={"vertices":len(v),"faces":len(f),"size":[20,20,5],"nominal_layer_mm":.2}
        if args.compare_internal:result["internal_comparison"]=run_internal(v,f,work)
        for name,fn in (("OrcaSlicer",run_orca),("CuraEngine",run_cura)):
            if args.engine not in ("both",name):continue
            try:
                folder=work/name;folder.mkdir();pkg=folder/"package";extract(name,(args.archives/PACKAGES[name][0]).resolve(),pkg)
                result["engines"][name]=fn(pkg,folder,fixture)
            except Exception as exc:
                result["engines"][name]={"pass":False,"error":str(exc)[:2000],"physical_validation":False}
    args.report.write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
    print(json.dumps(result,ensure_ascii=True,indent=2))
    return 0 if all(x["pass"] for x in (*result["engines"].values(),*result.get("internal_comparison",{}).values())) else 2

if __name__=="__main__":raise SystemExit(main())
