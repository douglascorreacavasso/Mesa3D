"""Adaptador CLI para o componente portátil PrusaSlicer; sem janela externa."""
import math, os, sys, shutil, struct, subprocess, tempfile, uuid, re
from pathlib import Path
from fatiador_local import decode, MARKER
from teste_guiado import inspect_gcode
from gcode_preflight import audit
from prusa_metadata import metadata_summary


def bundled_executable():
    native=Path(__file__).resolve().parent/"motores_embutidos"/"prusa-win64"/"PrusaSlicer-2.9.5"/"prusa-slicer-console.exe"
    return str(native) if native.is_file() and not native.is_symlink() else None

def executable():
    if sys.platform == "win32":
        # Never resolve PATH, IMP3D_PRUSA or another installed GUI on Windows.
        return bundled_executable()
    # Earlier Unix package still has an explicitly external reference engine.
    explicit=os.environ.get('IMP3D_PRUSA')
    if explicit:
        return shutil.which(explicit) or (explicit if Path(explicit).is_file() else None)
    candidates=['prusa-slicer','PrusaSlicer','/Applications/PrusaSlicer.app/Contents/MacOS/PrusaSlicer']
    return next((p for c in candidates if (p:=shutil.which(c))),None)

def engine_info():
    exe=executable()
    return {"disponivel":bool(exe), "embutido":bool(exe and sys.platform=="win32"), "motor":"PrusaSlicer 2.9.5 integrado (CLI)" if sys.platform=="win32" else "PrusaSlicer referência externa (Unix)",
            "observacao":"G-code revisável; nenhuma impressão automática." if exe else "Motor ausente: repare a instalação Mesa3D."}


def stl(pecas,mesa,path):
    if not 1<=len(pecas)<=32:raise ValueError('Use de 1 a 32 peças.')
    meshes=[decode(p) for p in pecas];vertices=[p for v,f in meshes for p in v]
    if any(x<-.0001 or x>mesa[i]+.0001 for p in vertices for i,x in enumerate(p)):raise ValueError('Peça fora da bancada.')
    total=sum(len(f) for v,f in meshes)
    if total>500000:raise ValueError('Limite de triângulos excedido.')
    with open(path,'wb') as out:
        out.write(b'Mesa3D export'.ljust(80,b' ')+struct.pack('<I',total))
        for v,faces in meshes:
            for face in faces:
                # Frontend swaps Y/Z and reverses winding; decode restores coordinates.
                a,b,c=[v[i] for i in (face[0],face[2],face[1])]
                u=[b[i]-a[i] for i in range(3)];w=[c[i]-a[i] for i in range(3)]
                n=[u[1]*w[2]-u[2]*w[1],u[2]*w[0]-u[0]*w[2],u[0]*w[1]-u[1]*w[0]];l=math.sqrt(sum(x*x for x in n)) or 1
                out.write(struct.pack('<12fH',*(x/l for x in n),*a,*b,*c,0))
    return tuple((min(p[i] for p in vertices)+max(p[i] for p in vertices))/2 for i in (0,1))


def config(a):
    def n(k,d,lo,hi):
        v=float(a.get(k,d))
        if not math.isfinite(v) or not lo<=v<=hi:raise ValueError('Parâmetro inválido: '+k)
        return v
    mesa=list(map(float,a.get('mesa',[235,235,280])))
    if len(mesa)!=3 or not all(math.isfinite(x) and 10<=x<=1000 for x in mesa):raise ValueError('Mesa inválida.')
    b=n('bico',.4,.2,1);h=n('altura_camada',.2,.06,b*.8);first=n('primeira_camada',h,.06,b*.8)
    t=n('temp_bico',205,170,250);tf=n('temp_bico_primeira',t,170,250);bed=n('temp_mesa',60,0,100)
    pattern={'grade':'grid','linhas':'rectilinear','giroide':'gyroid','colmeia':'honeycomb','triangulos':'triangles','concentrico':'concentric','cubico':'cubic'}.get(a.get('padrao','grade'))
    if pattern is None or a.get('regioes_infill') or a.get('padroes_personalizados'):raise ValueError('Padrão/região não suportado pelo adaptador Prusa.')
    # Conservative generic Cartesian Marlin profile; no EEPROM or firmware writes.
    start=f'G21\\nG90\\nM83\\nM140 S{bed:g}\\nM104 S{tf:g}\\nG28\\nM190 S{bed:g}\\nM109 S{tf:g}\\nG92 E0'
    end='M104 S0\\nM140 S0\\nM107'
    vals=dict(bed_shape=f'0x0,{mesa[0]:g}x0,{mesa[0]:g}x{mesa[1]:g},0x{mesa[1]:g}',max_print_height=mesa[2],gcode_flavor='marlin',nozzle_diameter=b,filament_diameter=n('filamento',1.75,1,3),layer_height=h,first_layer_height=first,extrusion_width=n('largura_linha',b*1.125,b*.7,b*1.8),perimeters=int(n('paredes',3,1,12)),top_solid_layers=int(n('camadas_topo',4,0,30)),bottom_solid_layers=int(n('camadas_base',4,0,30)),fill_density=f"{n('preenchimento',15,0,100):g}%",fill_pattern=pattern,perimeter_speed=n('vel_parede',30,5,100),infill_speed=n('vel_preenchimento',40,5,120),travel_speed=n('vel_viagem',100,10,180),first_layer_speed=n('vel_primeira',20,5,40),temperature=t,first_layer_temperature=tf,bed_temperature=bed,first_layer_bed_temperature=bed,retract_length=n('retracao',1.5,0,8),retract_speed=n('vel_retracao',30,5,60),support_material=int(bool(a.get('suporte',False))),skirts=int(bool(a.get('saia',True))),brim_width=n('aba',0,0,10),use_relative_e_distances=1,machine_limits_usage='ignore',start_gcode=start,end_gcode=end,layer_gcode='G92 E0',output_filename_format='mesa.gcode',gcode_comments=1)
    # Metadata only: pass material density/cost explicitly; zero means unknown, not PLA.
    vals['filament_density']=n('densidade_material',0,0,25)
    vals['filament_cost']=n('custo_kg',0,0,1000000)
    return mesa,'\n'.join(f'{k} = {v}' for k,v in vals.items())+'\n'


def slice_model(pecas,a,outdir):
    exe=executable()
    if not exe:raise ValueError('PrusaSlicer não encontrado no pacote. Repare a instalação Mesa3D; outro programa não será usado automaticamente.')
    mesa,ini=config(a)
    with tempfile.TemporaryDirectory(prefix='mesa-prusa-') as d:
        p=Path(d);center=stl(pecas,mesa,p/'mesa.stl');(p/'perfil.ini').write_text(ini,encoding='utf8')
        output=p/'mesa.gcode'
        r=subprocess.run([exe,'--export-gcode','--datadir',str(p/'prusa-data'),'--load',str(p/'perfil.ini'),'--center',','.join(f'{x:.5f}' for x in center),'--output',str(output),str(p/'mesa.stl')],capture_output=True,text=True,errors='replace',timeout=180, cwd=str(p), creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0) if sys.platform=='win32' else 0)
        if r.returncode or not output.is_file():raise ValueError('PrusaSlicer não fatiou: '+(r.stderr or r.stdout)[-800:])
        if output.stat().st_size>20_000_000:raise ValueError('G-code excede limite de 20 MB.')
        text=output.read_text(encoding='utf8',errors='strict');report=inspect_gcode(text)
        if MARKER in text or not report['depositos']:raise ValueError('G-code não contém deposição reconhecida.')
        preflight=audit(text,mesa)
        if not preflight['aprovado_estatico']:raise ValueError('G-code não passou na pré-checagem: '+str(preflight['alertas'][:3]))
        # No automatic send. External output must be reviewed, machine confirmed.
        text='; Mesa3D: PrusaSlicer via CLI. Revise perfil, temperatura e nivelamento antes de imprimir.\n'+text
        gc=Path(outdir)/('Prusa_'+uuid.uuid4().hex+'.gcode');gc.write_text(text,encoding='utf8')
        layers=len(re.findall(r'^;LAYER_CHANGE\s*$',text,re.M));length=report['extrusao_comandada_mm']
        estimate=metadata_summary(text,length,float(a.get('filamento',1.75)),float(a.get('densidade_material',0)),float(a.get('custo_kg',0)))
        return dict(resumo=dict(camadas=layers,filamento_m=length/1000,gramas=estimate['massa_calculada_g'],tempo_s=estimate['tempo_normal_s'],estimativas_prusa=estimate),ajustes=a,previa=None,previa_cortada=False,gcode=str(gc),texto_gcode=text,experimental=False,preflight=preflight,avisos=['Motor PrusaSlicer via CLI; perfil cartesiano nominal, exige revisão da máquina e do material. Estimativas não medem a impressão física.'])
