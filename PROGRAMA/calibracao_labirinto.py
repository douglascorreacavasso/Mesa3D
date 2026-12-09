"""Dedicated fixed-model postprocessor for the 10 mm maze. Candidate for supervised PLA test.
Does not remove the preview-only marker from arbitrary slicer outputs.
"""
import math,uuid
from pathlib import Path
from gcode_preflight import audit
# Same centerline as DISTRIBUICAO/generate_test_models.py, 0.5 mm grid.
MAZE=[(0,0),(19,0),(19,19),(0,19),(0,3),(16,3),(16,16),(3,16),(3,6),(13,6),(13,13),(6,13),(6,9),(10,9),(10,11)]

def generate(a,outdir):
    def num(key,default,low,high):
        v=float(a.get(key,default))
        if not math.isfinite(v) or not low<=v<=high:raise ValueError('Parâmetro incompatível: '+key)
        return v
    mesa=list(map(float,a.get('mesa',[235,235,280])))
    if len(mesa)!=3 or not all(math.isfinite(v) and 30<=v<=1000 for v in mesa):raise ValueError('Mesa inválida para o teste')
    nozzle=num('bico',.4,.399,.401);dia=num('filamento',1.75,1.74,1.76)
    temp=num('temp_bico',205,190,220);bed=num('temp_mesa',60,45,65)
    speed=num('vel_primeira',20,10,30);h=.2;w=.45;x0=mesa[0]/2-5;y0=mesa[1]/2-5
    G=['; Mesa3D — teste dedicado da placa labirinto 10 x 10 x 1.6 mm', '; CANDIDATO: revise impressora cartesiana Marlin, PLA, bico 0.4, filamento 1.75; supervisione a primeira camada.', 'G21','G90','M83',f'M140 S{bed:g}',f'M104 S{temp:g}','G28',f'M190 S{bed:g}',f'M109 S{temp:g}','G92 E0','G1 Z3 F600','M107']
    pos=(0.,0.);extr=0.;line_length=0.;travel_length=0.
    def travel(x,y,z):
        nonlocal pos,travel_length
        travel_length+=math.dist(pos,(x,y));G.append(f'G0 X{x:.3f} Y{y:.3f} Z{z:.3f} F3000');pos=(x,y)
    def extrude(x,y,width=w):
        nonlocal pos,extr,line_length
        dist=math.dist(pos,(x,y));area=(width-h)*h+math.pi*h*h/4;vol=dist*area;val=vol/(math.pi*dia*dia/4);extr+=val;line_length+=dist
        G.append(f'G1 X{x:.3f} Y{y:.3f} E{val:.5f} F{speed*60:.0f}');pos=(x,y)
    # short prime separate from model; approach with lift before lowering
    travel(x0-4,y0,3);G.append('G1 Z0.200 F300');extrude(x0-4,y0+10)
    for k in range(8):
        z=(k+1)*h;G.extend([';LAYER_CHANGE',f';Z:{z:.3f}',f'G1 Z{z:.3f} F300'])
        if k<5:
            G.append(';TYPE:External perimeter')
            for inset in (w/2,1.5*w):
                u,v=inset,10-inset;path=[(u,u),(v,u),(v,v),(u,v),(u,u)];travel(x0+u,y0+u,z)
                for x,y in path[1:]:extrude(x0+x,y0+y)
            G.append(';TYPE:Solid infill')
            # fill width spans exactly between the two inner perimeters, alternating axes.
            start,end=2*w,10-2*w;rows=math.ceil((end-start)/w);step=(end-start)/rows
            for j in range(rows):
                v=start+(j+.5)*step;ab=(start+w/2,end-w/2) if j%2==0 else (end-w/2,start+w/2)
                a,b=((ab[0],v),(ab[1],v)) if k%2==0 else ((v,ab[0]),(v,ab[1]));travel(x0+a[0],y0+a[1],z);extrude(x0+b[0],y0+b[1],step)
        else:
            G.append(';TYPE:External perimeter');pts=[(x0+(i+.5)*.5,y0+(j+.5)*.5) for i,j in MAZE];travel(*pts[0],z)
            for x,y in pts[1:]:extrude(x,y,.5)
    G.extend(['G1 Z4 F600','M104 S0','M140 S0','M107','M400','; Fim: não grava EEPROM, não altera firmware.'])
    text='\n'.join(G)+'\n';report=audit(text,mesa)
    if not report['aprovado_estatico']:raise ValueError('Falha na pré-checagem do teste: '+str(report['alertas']))
    path=Path(outdir)/('labirinto_'+uuid.uuid4().hex+'.gcode');path.write_text(text,encoding='utf8')
    return dict(gcode=str(path),texto_gcode=text,resumo=dict(camadas=8,filamento_m=extr/1000,gramas=round(extr*math.pi*(dia/2)**2*1.24/1000,3),tempo_s=round(line_length/speed+travel_length/50)),preflight=report,experimental=False,avisos=['Candidato específico PLA/Marlin cartesiano. Não homologado fisicamente. Tempo exclui aquecimento. Primeira camada requer supervisão. Não testa toda a área da mesa.'])
