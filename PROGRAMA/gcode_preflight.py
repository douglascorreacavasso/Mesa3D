"""Conservative preflight for Cartesian Marlin linear G-code. Not a physical certification."""
import math,re,hashlib
from fatiador_local import MARKER
from dimensional_receipt import Geometry
ALLOWED={'G0','G1','G4','G21','G28','G90','G91','G92','M82','M83','M104','M105','M106','M107','M109','M140','M190','M73','M84','M117','M118','M400','M204','M220','M221','M107','M486','M862'}
# Last two commands are firmware-specific; explicitly excluded for generic Marlin.
ALLOWED-= {'M486','M862'}

PARAMETERS={
 'G0':'XYZEF','G1':'XYZEF','G4':'PS','G92':'E',
 'M104':'S','M109':'SR','M140':'S','M190':'SR',
 'M106':'SP','M107':'P','M73':'PR','M84':'S',
 'M204':'SPRT','M220':'S','M221':'S',
}
TOKEN=re.compile(r'([A-Z])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))',re.ASCII)

def parse_parameters(cmd,tail):
 """Consume every character; never silently discard ambiguous machine instructions."""
 a={};pos=0;allowed=PARAMETERS.get(cmd,'')
 while pos<len(tail):
  if tail[pos] in ' \t':pos+=1;continue
  m=TOKEN.match(tail,pos)
  if not m:raise ValueError('Parâmetro malformado ou sintaxe não analisada')
  k,v=m.groups();pos=m.end()
  if k not in allowed or k in a:raise ValueError('Parâmetro não permitido ou repetido: '+k)
  a[k]=float(v)
  if not math.isfinite(a[k]):raise ValueError('Valor não finito')
 if cmd in ('M109','M190','G4') and len(a)>1:raise ValueError('Parâmetros mutuamente exclusivos')
 if 'F' in a and a['F']<=0:raise ValueError('Avanço deve ser positivo')
 if cmd in ('M106','M107') and (a.get('P',0)!=0 or not 0<=a.get('S',255)<=255):raise ValueError('Ventilador ou velocidade fora do perfil')
 if cmd in ('G4','M84','M73','M204','M220','M221') and any(v<0 for v in a.values()):raise ValueError('Parâmetro negativo não permitido')
 return a

def audit(text,mesa=(235,235,280),max_nozzle=250,max_bed=100):
 if not isinstance(text,str) or len(text)>20_000_000:raise ValueError('G-code inválido ou acima do limite')
 if len(mesa)!=3 or any(not math.isfinite(x) or x<=0 for x in mesa):raise ValueError('Mesa inválida')
 if any(type(x) not in (int,float) or not math.isfinite(x) or x<=0 for x in (max_nozzle,max_bed)):raise ValueError('Limite térmico inválido')
 geometry=Geometry()
 errors=[];count=0;unsupported=set();xyz=[None]*3;e=0.;rel=False;erel=None;nt=bt=0.;wait=False;home=False;dep=0;first=None;lo=[math.inf]*3;hi=[-math.inf]*3;peak_n=peak_b=0.
 def flag(n,s):
  nonlocal count
  count+=1
  if len(errors)<30:errors.append({'linha':n,'erro':s})
 if MARKER in text:flag(0,'Prévia experimental não imprimível')
 for n,line in enumerate(text.splitlines(),1):
  raw,sep,comment=line.partition(';')
  if sep and not raw.strip():geometry.comment(comment)
  line=raw.strip().upper()
  if not line:continue
  m=re.fullmatch(r'([GMT]\d+)\b(.*)',line)
  if not m:flag(n,'Sintaxe não analisada');continue
  cmd,tail=m.groups()
  if cmd not in ALLOWED:unsupported.add(cmd);flag(n,'Comando não permitido neste perfil: '+cmd);continue
  if cmd in ('M117','M118'):continue
  try:a=parse_parameters(cmd,tail)
  except ValueError as exc:flag(n,str(exc));continue
  if cmd=='G28':
   if tail.strip():flag(n,'Homing parcial não analisado')
   else:xyz=[0.,0.,0.];home=True
  elif cmd in ('G90','G91'):rel=cmd=='G91';erel=None
  elif cmd in ('M82','M83'):erel=cmd=='M83'
  elif cmd=='M84' and not a:
   home=False;xyz=[None]*3
  elif cmd=='G92':
   if any(k in a for k in 'XYZ'):flag(n,'Mudança de origem XYZ não analisada')
   if 'E' in a:e=a['E']
  elif cmd in ('M104','M109'):
   target=a.get('S',a.get('R'))
   if target is None:flag(n,'Alvo térmico ausente');continue
   if not 0<=target<=max_nozzle:flag(n,'Temperatura de bico fora do limite')
   if cmd=='M109':wait=target>=170
   elif target!=nt:wait=False
   nt=target;peak_n=max(peak_n,nt)
  elif cmd in ('M140','M190'):
   target=a.get('S',a.get('R'))
   if target is None:flag(n,'Alvo térmico ausente');continue
   if not 0<=target<=max_bed:flag(n,'Temperatura da mesa fora do limite')
   bt=target;peak_b=max(peak_b,bt)
  elif cmd in ('G0','G1'):
   if any(k in a for k in 'XYZE') and not home:flag(n,'Movimento sem homing válido no arquivo')
   old=xyz[:]
   for i,k in enumerate('XYZ'):
    if k in a:
     if rel and xyz[i] is None:flag(n,'Movimento relativo sem posição conhecida');continue
     xyz[i]=xyz[i]+a[k] if rel else a[k]
    if xyz[i] is not None:
     lo[i]=min(lo[i],xyz[i]);hi[i]=max(hi[i],xyz[i]);
     if not -.001<=xyz[i]<=mesa[i]+.001:flag(n,k+' fora da bancada')
   de=0.
   if 'E' in a:
    ne=e+a['E'] if (rel if erel is None else erel) else a['E'];de=ne-e;e=ne
   if de>0:
    if not home or not wait or nt<170:flag(n,'Extrusão sem homing/aquecimento confirmado no arquivo')
    if all(x is not None for x in old+xyz) and math.dist(old[:2],xyz[:2])>1e-7:
     dep+=1
     geometry.deposit(old,xyz)
     if first is None:first=xyz[2]
     if xyz[2]<=0:flag(n,'Deposição no plano Z=0 ou abaixo')
 if not dep:flag(0,'Nenhuma deposição linear XY reconhecida')
 if nt or bt:flag(0,'Arquivo não termina com alvos térmicos desligados')
 return dict(geometria_nominal=geometry.receipt(count==0),aprovado_estatico=count==0,total_alertas=count,alertas=errors,comandos_nao_analisados=sorted(unsupported),depositos=dep,primeiro_z_mm=first,limites_mm=[[None if not math.isfinite(x) else x for x in lo],[None if not math.isfinite(x) else x for x in hi]],pico_bico=peak_n,pico_mesa=peak_b,sha256=hashlib.sha256(text.encode()).hexdigest(),aviso='Análise estática de subconjunto linear Marlin; não certifica a máquina, firmware, material ou movimentos físicos.')
