"""Read-only diagnostic of the exact host-streamed job. No firmware writes."""
import re, math, hashlib
SYMPTOMS={
 'canto_sem_extrusao':('Movimenta somente no canto, sem material','Compare origem, dimensões físicas da mesa, limites XYZ e perfil; não tente corrigir por deslocamento às cegas.'),
 'alto_sem_extrusao':('Passa acima da mesa sem material','Verifique altura inicial, Z-offset, nivelamento e fluxo separadamente.'),
 'fluxo_interrompido':('Extrude no início e para de sair material','Verifique rolo, engrenagem, caminho de filamento, temperatura, obstrução e comandos E; não force a alimentação.'),
 'canto_volta_centro':('Move no canto e depois retorna ao centro','Verifique se era purga ou homing previsto e se o arquivo está dentro das dimensões reais.'),
 'sem_extrusao':('Não sai material','Verifique filamento, caminho de alimentação, temperatura e obstrução; não force extrusão a frio.'),
 'bico_alto':('Bico muito alto','Verifique nivelamento, Z-offset e altura inicial; não altere o firmware durante o teste.'),
 'bico_baixo':('Bico muito baixo / raspando','Interrompa se houver contato; verifique nivelamento e Z-offset.'),
 'motor_sem_fluxo':('Extrusor gira, mas nada sai','Verifique engrenagem, tensão, filamento e obstrução.'),
 'sem_movimento':('Eixos não se movem','Verifique mensagens de erro, conexão, limites e fim de curso.'),
 'descolamento':('Peça descola da mesa','Verifique limpeza, perfil de material, primeira camada e nivelamento.'),
 'subextrusao':('Linhas falhadas / finas','Verifique alimentação, perfil de fluxo e temperatura.'),
 'excesso':('Excesso de material','Verifique diâmetro do filamento e fluxo configurado.'),
 'deslocamento':('Camadas deslocadas','Verifique obstáculos, correias e fixação; não mova eixos energizados.'),
 'temperatura':('Temperatura não atinge alvo','Verifique telemetria e mensagens; interrompa se houver falha térmica.'),
 'travamento':('Ruído, colisão ou travamento','Interrompa se houver risco de dano; examine a mecânica antes de retomar.'),
 'falha_conexao':('Conexão interrompida','Verifique cabo, energia e respostas do firmware; não retome automaticamente.'),
 'detalhe':('Detalhe ou curva mal definida','Compare largura de linha, altura de camada e resolução do modelo.'),
 'pecas_fundidas':('Peças móveis ficaram grudadas','Verifique folgas, primeira camada, expansão horizontal e suportes; não force as peças.'),
 'outro':('Outro problema','Registre o que observou e compare arquivo, perfil e telemetria.')}

def inspect_gcode(text,limit=None):
 if not isinstance(text,str) or len(text)>20_000_000:raise ValueError('G-code inválido ou grande demais para diagnóstico')
 lines=[x.split(';',1)[0].strip() for x in text.splitlines()];lines=[x for x in lines if x]
 if limit is not None:lines=lines[:max(0,int(limit))]
 xyz=[0.,0.,0.];e=0.;rel=False;erel=None;unit=1.;dep=0;first=None;heat=None;bed=None;unsupported=set();moves=0;extr=0.;travel=0.;xy_deposition=0.;retraction=0.;prime=0.;debt=0.;net_deposition=0.;last_dep=None;bounds=None;invalid=0
 for line in lines:
  m=re.match(r'^(?:N\d+\s*)?([GMT]\d+)\b(.*)',line.upper());
  if not m:invalid+=1;continue
  cmd,tail=m.groups();a={k:float(v) for k,v in re.findall(r'([A-Z])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))',tail.split('*')[0])}
  if not all(math.isfinite(v) for v in a.values()):raise ValueError('Valor não finito')
  if cmd=='G20':unit=25.4
  elif cmd=='G21':unit=1.
  elif cmd in ('G90','G91'):rel=cmd=='G91';erel=None
  elif cmd in ('M82','M83'):erel=cmd=='M83'
  elif cmd=='G28':
   axes=[k for k in 'XYZ' if re.search(r'(?<![A-Z])'+k+r'(?![A-Z])',tail)]
   for i,k in enumerate('XYZ'):
    if not axes or k in axes:xyz[i]=0.
  elif cmd=='G92':
   for i,k in enumerate('XYZ'):
    if k in a:xyz[i]=a[k]*unit
   if 'E' in a:e=a['E']*unit
  elif cmd in ('M104','M109') and ('S' in a or 'R' in a):heat=a.get('S',a.get('R'))
  elif cmd in ('M140','M190') and ('S' in a or 'R' in a):bed=a.get('S',a.get('R'))
  elif cmd in ('G0','G1'):
   n=[(xyz[i]+a[k]*unit if rel else a[k]*unit) if k in a else xyz[i] for i,k in enumerate('XYZ')];delta=0
   if 'E' in a:
    ne=e+a['E']*unit if (rel if erel is None else erel) else a['E']*unit;delta=ne-e;e=ne
   if not all(math.isfinite(v) for v in n+[e,delta]):raise ValueError('Posição ou extrusão não finita')
   distance=math.dist(xyz,n);xy=math.dist(xyz[:2],n[:2])
   if distance>1e-8:moves+=1
   effective=0.
   if delta<0:
    retraction-=delta;debt-=delta
   elif delta>0:
    paid=min(delta,debt);debt-=paid;effective=delta-paid
   if delta>0 and xy>1e-8:
    dep+=1;extr+=delta;xy_deposition+=xy;net_deposition+=effective;last_dep=n[2]
    if first is None:first=n[2]
    if bounds is None:bounds=[list(xyz),list(xyz)]
    for i in range(3):bounds[0][i]=min(bounds[0][i],xyz[i],n[i]);bounds[1][i]=max(bounds[1][i],xyz[i],n[i])
   else:
    travel+=distance
    if delta>0:prime+=delta
   xyz=n
  elif cmd in ('G2','G3','G5','G10','G11','G53','G54','G55','G56','G57','G58','G59','M200','M600') or cmd.startswith('T'):unsupported.add(cmd)
 return dict(linhas=len(lines),movimentos=moves,depositos=dep,extrusao_comandada_mm=round(extr,4),primeiro_z_mm=first,alvo_bico=heat,alvo_mesa=bed,modos_nao_analisados=sorted(unsupported),linhas_nao_reconhecidas=invalid,distancia_deposicao_xy_mm=round(xy_deposition,4),distancia_sem_deposicao_mm=round(travel,4),retracao_comandada_mm=round(retraction,4),extrusao_sem_xy_mm=round(prime,4),extrusao_xy_descontada_retracao_mm=round(net_deposition,4),ultimo_z_deposicao_mm=last_dep,limites_deposicao_mm=bounds)

def diagnose(text,state,symptom,profile=None):
 if symptom not in SYMPTOMS:raise ValueError('Sintoma inválido')
 whole=inspect_gcode(text);prefix=inspect_gcode(text,state.get('linha',0));profile=profile or {};findings=[]
 def add(source,msg):findings.append({'origem':source,'descricao':msg})
 if not whole['depositos']:add('arquivo','Nenhuma deposição linear XY com E positivo identificada; examine modos não analisados antes de concluir.')
 elif not prefix['depositos']:add('arquivo / progresso','O trecho enviado ainda não contém deposição linear XY com E positivo.')
 else:add('arquivo','O trecho enviado contém comandos de deposição; isso não comprova saída física de material.')
 if whole['modos_nao_analisados']:add('limitação','Comandos não analisados integralmente: '+', '.join(whole['modos_nao_analisados']))
 if whole['linhas_nao_reconhecidas']:add('limitação',f"{whole['linhas_nao_reconhecidas']} linha(s) não reconhecida(s) pelo analisador.")
 if prefix['depositos'] and prefix['extrusao_xy_descontada_retracao_mm']<=0:add('arquivo / extrusão','O E positivo em XY no trecho pode corresponder somente à compensação de retração; não confirma deposição útil.')
 if prefix['distancia_sem_deposicao_mm']>0 and not prefix['depositos']:add('arquivo / movimento','Há deslocamento comandado sem deposição XY reconhecida; pode ser aproximação, homing ou deslocamento previsto.')
 if state.get('erro_diario'):add('recuperação',str(state['erro_diario']))
 h=profile.get('primeira_camada',profile.get('altura_camada'));z=whole['primeiro_z_mm']
 if isinstance(h,(int,float)) and not isinstance(h,bool) and math.isfinite(h) and h>0 and z is not None and abs(z-h)>max(.1,h*.75):add('arquivo / perfil',f'Primeira deposição em Z={z:.3f} mm difere da altura nominal {h:.3f} mm. Pode ser purga ou altura inicial específica.')
 t=re.fullmatch(r'(\d+(?:\.\d+)?)/(\d+(?:\.\d+)?)',str(state.get('bico','')))
 if t:
  actual,target=map(float,t.groups())
  if target>0 and actual<target-15:add('telemetria','Bico reportado mais de 15 °C abaixo do alvo; pode estar aquecendo ou apresentar falha.')
  else:add('telemetria','Temperatura reportada disponível; não demonstra fluxo de material.')
 else:add('telemetria','Temperatura do bico não disponível.')
 errors=[str(x) for x in state.get('log',[]) if '<< error' in str(x).lower() or 'parou:' in str(x).lower() or 'resend:' in str(x).lower()]
 if errors:add('firmware / transporte','Mensagens de erro recentes: '+' | '.join(errors[-3:]))
 if not state.get('conectado'):add('comunicação','Sem conexão atual com a impressora.')
 add('observação / hipótese',SYMPTOMS[symptom][1]);return {'sintoma':SYMPTOMS[symptom][0],'sha256':hashlib.sha256(text.encode()).hexdigest(),'arquivo':whole,'trecho_enviado':prefix,'achados':findings,'pausa_envio_confirmada':bool(state.get('pausa_confirmada')),'aviso':'Não confirma parada mecânica, causa ou segurança de retomada. Não modifica parâmetros.'}
