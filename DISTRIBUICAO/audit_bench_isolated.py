"""Auditoria independente do SHA candidato 56540a4. Sem servidor físico, USB, projetos particulares ou envio.
Os únicos modelos utilizados são três primitivas e dois tetraedros sintéticos.
Uma falha de expectativa não interrompe os casos seguintes.
"""
import json,threading,base64,math,time,traceback,os
from functools import partial
from http.server import ThreadingHTTPServer,SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright,expect

R=Path(__file__).resolve().parents[1]
OUT=R/'docs'/'browser-results'/'bench-audit'
OUT.mkdir(parents=True,exist_ok=True)
results=[]
class Quiet(SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
srv=ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(R/'PROGRAMA'/'web')))
thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
url=f'http://127.0.0.1:{srv.server_port}/index.html?preview=1'

def stl():
 vertices=[(0,0,0),(8,0,0),(0,8,0),(0,0,8)]
 faces=[(0,2,1),(0,1,3),(1,2,3),(2,0,3)]
 lines=['solid synthetic']
 for offset in (0,15):
  for f in faces:
   lines+=['facet normal 0 0 0','outer loop']+['vertex '+' '.join(str(n) for n in (vertices[i][0]+offset,*vertices[i][1:])) for i in f]+['endloop','endfacet']
 return ('\n'.join(lines+['endsolid synthetic'])).encode()

with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.environ.get('MESA3D_CHROMIUM_PATH') or None,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':1440,'height':900},accept_downloads=True)
 errs=[];posts=[];p.on('pageerror',lambda e:errs.append(str(e)));p.on('request',lambda r:posts.append(r.url) if r.method=='POST' else None)
 p.add_init_script("try{localStorage.setItem('imp3d_tour_visto','1')}catch{}")
 p.set_default_timeout(3000)
 def reload():
  p.goto(url,wait_until='domcontentloaded')
  p.wait_for_function("window.IMP3D && IMP3D.S.perfis && IMP3D.S.aj.altura_camada!==undefined",timeout=20000)
  p.wait_for_function("window.MESA3D_READY && window.MESA_PREVIEW",timeout=10000)
  # R4 approved simple mode hides advanced commands; expand through the control users see.
  if p.evaluate("document.body.classList.contains('practice-compact')"):
   expect(p.locator('#practiceMore')).to_be_visible()
   p.locator('#practiceMore').click()
   p.wait_for_function("!document.body.classList.contains('practice-compact')")
 def state():
  return p.evaluate("""()=>IMP3D.S.objetos.map(o=>({id:o.id,nome:o.nome,faces:o.geo.index.count/3,inst:o.inst.map(m=>({p:m.position.toArray(),q:m.quaternion.toArray(),s:m.scale.toArray(),sel:m===IMP3D.S.sel3d,wire:m.material.wireframe,id:m.uuid}))}))""")
 def sel():
  a=[x for o in state() for x in o['inst'] if x['sel']]
  assert len(a)==1, ('seleção',a)
  return a[0]
 def n():return sum(len(o['inst']) for o in state())
 def tool(x):p.locator('[data-tool="'+x+'"]').click()
 def act(x):p.locator('[data-acao="'+x+'"]').click()
 def view(x):p.locator('[data-view="'+x+'"]').click()
 def giz(x):p.locator('[data-gizmo="'+x+'"]').click()
 def field(k,v):
  f=p.locator('[data-m="'+k+'"]');f.fill(str(v));f.press('Enter')
 def reset():
  if p.locator('#infillDesigner').is_visible():p.locator('#designerClose').click()
  if p.locator('#modal').is_visible():p.locator('#modal .fechar').click()
  if p.evaluate("IMP3D.S.aba!=='preparar'"):p.locator('[data-aba="preparar"]').click()
  if p.evaluate("!!IMP3D.S.gizmo"):
   giz(p.evaluate('IMP3D.S.gizmo'))
  if n():
   act('excluirTodos');p.locator('#modal [data-r="1"]').click()
  assert n()==0
 def fresh(*items):
  reset()
  for x in items:tool(x)
 def verify(c,msg='estado divergente'):
  assert c,msg
 def case(name,fn):
  before=len(errs)
  try:
   data=fn()
   if len(errs)>before:raise AssertionError('pageerror: '+str(errs[before:]))
   res={'tool':name,'status':'PASS','detail':data or 'efeito observado'}
  except Exception as e:
   res={'tool':name,'status':'FAIL','detail':str(e)[:1200]}
   try:p.screenshot(path=OUT/('falha-'+str(len(results)).zfill(2)+'.png'))
   except Exception:pass
  results.append(res);print(json.dumps(res,ensure_ascii=False),flush=True)
 def approx(a,c,t=.06):return abs(a-c)<t

 reload()
 def primitives():
  fresh()
  for i,(x,name) in enumerate([('cube','Cubo 20 mm'),('sphere','Esfera 20 mm'),('cylinder','Cilindro 20 mm')]):
   tool(x);verify(n()==i+1 and state()[-1]['nome']==name)
  return [(o['nome'],o['faces']) for o in state()]
 case('primitivas: cubo, esfera, cilindro',primitives)
 def importfile():
  fresh()
  with p.expect_file_chooser() as e:act('adicionar')
  e.value.set_files({'name':'dois-tetraedros.stl','mimeType':'model/stl','buffer':stl()})
  p.wait_for_function('IMP3D.S.objetos.length===1')
  verify(state()[0]['faces']==8);return state()[0]['nome']
 case('adicionar STL via seletor real',importfile)
 def split():
  importfile();act('dividirObjetos');verify(len(state())==2 and all(o['faces']==4 for o in state()))
 case('dividir componentes STL',split)
 def copy():
  fresh('cube');act('copiar');act('colar');verify(len(state())==2 and n()==2 and state()[1]['nome'].endswith('(cópia)'))
 case('copiar/colar',copy)
 def duplicate():
  fresh('cube');tool('duplicate');verify(len(state())==2 and n()==2)
 case('duplicar selecionada',duplicate)
 def instances():
  fresh('cube');act('instMais');verify(n()==2 and len(state())==1);act('instMenos');verify(n()==1)
 case('adicionar/remover última instância',instances)
 def selected_instance():
  fresh('cube');act('instMais');old=state()[0]['inst'];p.locator('#listaObj tbody tr.inst').first.click();verify(sel()['id']==old[0]['id'])
  act('instMenos');verify(n()==1 and state()[0]['inst'][0]['id']==old[1]['id'],'Removida a última, não a selecionada')
 case('remover exatamente instância selecionada',selected_instance)
 def selection():
  fresh('cube','sphere');last=sel()['id'];tool('next');verify(sel()['id']!=last)
  p.locator('#listaObj tbody tr').nth(1).click();verify(sel()['id']==state()[1]['inst'][0]['id'])
 case('seleção por próximo e lista',selection)
 def deletion():
  fresh('cube','sphere');act('excluir');verify(n()==1)
  act('excluirTodos');p.locator('#modal [data-r="1"]').click();verify(n()==0)
 case('deletar única e todos (confirmado)',deletion)
 def undo():
  fresh('cube');tool('sphere');act('desfazer');verify(n()==1);act('refazer');verify(n()==2)
 case('desfazer/refazer adição',undo)
 def arrange():
  fresh('cube','sphere');p.locator('#listaObj tbody tr').first.click();field('px','100,00');field('py','100,00')
  p.locator('#listaObj tbody tr').last.click();field('px','100,00');field('py','100,00')
  act('arranjar');x,y=[o['inst'][0]['p'] for o in state()];verify(math.hypot(x[0]-y[0],x[1]-y[1])>20)
 case('arranjar peças sobrepostas',arrange)
 def search():
  fresh('cube');act('buscar');verify(p.evaluate("IMP3D.S.aba==='cfg-impressao' && document.activeElement.id==='cfgBusca'"))
 case('buscar ajuste',search)
 def numeric_xy():
  fresh('cube');field('px','100,25');field('py','83,50');verify(approx(sel()['p'][0],100.25) and approx(sel()['p'][1],83.5),str(sel()['p']))
 case('posição X/Y com vírgula',numeric_xy)
 def numeric_z():
  fresh('cube');z=sel()['p'][2];field('pz',str(z+10).replace('.',','));verify(approx(sel()['p'][2],z+10),f"Z esperado {z+10}, observado {sel()['p'][2]}")
 case('posição Z numérica',numeric_z)
 def numeric_dot():
  fresh('cube');field('px','100.25');verify(approx(sel()['p'][0],100.25),f'100.25 -> {sel()["p"][0]}')
 case('ponto decimal aceito',numeric_dot)
 def scales():
  fresh('cube');field('ex','150,00');verify(all(approx(x,1.5) for x in sel()['s']))
  p.locator('#escalaUniforme').uncheck();field('ey','80,00');verify(approx(sel()['s'][0],1.5) and approx(sel()['s'][1],.8))
  field('tz','30,00');verify(approx(sel()['s'][2],1.5))
 case('escala uniforme/independente/tamanho',scales)
 def rotations():
  fresh('cube');field('rz','90,00');verify(approx(abs(sel()['q'][2]),math.sqrt(.5)))
  p.locator('#btDeitar').click();verify(abs(sel()['q'][3])>.999)
 case('rotação numérica e zerar',rotations)
 def nudge():
  fresh('cube');a=sel()['p'];tool('nudgeLeft');verify(approx(sel()['p'][0],a[0]-1));tool('nudgeRight');verify(approx(sel()['p'][0],a[0]));tool('nudgeUp');verify(approx(sel()['p'][1],a[1]+1));tool('nudgeDown');verify(approx(sel()['p'][1],a[1]))
 case('mover quatro direções 1 mm',nudge)
 def centering():
  fresh('cube');a=sel()['p'];field('px','22,00');field('py','25,00');tool('center');verify(approx(sel()['p'][0],a[0]) and approx(sel()['p'][1],a[1]));tool('drop');verify(approx(sel()['p'][2],10))
 case('centralizar e assentar peça',centering)
 def fit():
  fresh('cube');field('ex','2000,00');tool('fitBed');verify(all(x<20 for x in sel()['s']));verify('fora' not in p.locator('#listaObj tbody').inner_text())
 case('ajustar peça grande à mesa',fit)
 def resettransform():
  fresh('cube');field('ex','150,00');tool('rotX');tool('reset');verify(all(approx(x,1) for x in sel()['s']) and abs(sel()['q'][3])>.999)
 case('restaurar escala e rotação',resettransform)
 for ax,idx in [('X',0),('Y',1),('Z',2)]:
  def rot(axis=ax,k=idx):
   fresh('cube');tool('rot'+axis);verify(approx(abs(sel()['q'][k]),math.sqrt(.5)))
  case('girar 90 '+ax,rot)
 def ref():
  fresh('cube','sphere');tool('referenceScale');p.locator('#refAxis').select_option('x');p.locator('#refCm').fill('1');p.locator('#refUnit').select_option('cm');p.locator('#refScope').select_option('all');p.locator('#refApply').click()
  verify(all(all(approx(v,.5) for v in m['s']) for o in state() for m in o['inst']))
 case('redimensionar todas por referência',ref)
 def delparts():
  fresh('cube','sphere');tool('deleteParts');p.locator('#partsList input').first.check();p.locator('#partsDelete').click();verify(n()==1 and state()[0]['nome'].startswith('Esfera'))
 case('selecionar/excluir partes',delparts)
 def pattern():
  fresh('cube');tool('patterns');verify(p.locator('#motorFatiar').input_value()=='avancado');verify(p.locator('#infillDesigner').is_visible())
  tile=p.locator('#tileCanvas');tile.scroll_into_view_if_needed();bb=tile.bounding_box();x=bb['x']+bb['width']*.25;y=bb['y']+bb['height']*.25
  p.mouse.move(x,y);p.mouse.down();p.mouse.move(x+bb['width']*.4,y+bb['height']*.4,steps=5);p.mouse.up()
  p.locator('#tileName').fill('QA synthetic line');p.locator('#tilePitch').fill('10');p.locator('#tileSave').click()
  verify('QA synthetic line' in p.locator('#tileList').inner_text())
  for k,v in [('rx0','0'),('ry0','0'),('rz0','0'),('rx1','20'),('ry1','20'),('rz1','10')]:p.locator('#'+k).fill(v)
  p.locator('#regionSave').click();verify('1.' in p.locator('#regionList').inner_text())
  p.locator('#regionList button').last.click();verify(p.locator('#regionList').inner_text().strip()=='')
  p.locator('#tileList').select_option(label='QA synthetic line');p.locator('#tileDelete').click();verify('QA synthetic line' not in p.locator('#tileList').inner_text())
  p.locator('#designerClose').click()
 case('desenhar padrão, salvar região e excluir (isolado)',pattern)
 def connect():
  fresh('cube','cube');tool('connectParts');verify(p.locator('#epA').is_visible() and p.locator('#epB').is_visible());p.locator('#epGo').click();verify(p.locator('#modal').is_visible())
 case('conectar duas peças: configuração',connect)
 def assembly_empty():
  fresh('cube');tool('assembly');verify('Crie um par' in p.locator('#aviso').inner_text())
 case('mapa montagem: pré-requisito sem par',assembly_empty)
 def cain():
  fresh('cube');tool('cainAssembly');p.wait_for_function('document.querySelector("#cainMesaHost") && !document.querySelector("#cainMesaHost").textContent.includes("Carregando")',timeout=10000)
  verify(p.locator('#cainMesaHost').is_visible());p.locator('#cmRun').click();p.wait_for_function('document.querySelectorAll("#cmResults .cm-card").length>0',timeout=12000);return p.locator('#cmStatus').inner_text()
 case('CAIN montagem: inicializa laboratório',cain)
 def scale_gizmo():
  fresh('cube');giz('escala');p.locator('#gzEscala').fill('130');p.locator('#gzEscalaOk').click();verify(all(approx(x,1.3) for x in sel()['s']))
 case('gizmo escala e aplicar',scale_gizmo)
 def rotate_gizmo():
  fresh('cube');giz('rotacionar');p.locator('#painelGizmo [data-rot=x]').click();verify(approx(abs(sel()['q'][0]),math.sqrt(.5)))
 case('gizmo rotação botão 90°',rotate_gizmo)
 def mover_panel():
  fresh('cube');giz('mover');verify(p.locator('#painelGizmo').is_visible() and p.evaluate("IMP3D.S.gizmo==='mover'"))
 case('gizmo mover: painel e estado',mover_panel)
 def proj(coords):
  return p.evaluate("""async xyz=>{const T=await import('./vendor/three/three.module.min.js');const c=document.querySelector('#tela3d').getBoundingClientRect();const q=new T.Vector3(...xyz).project(IMP3D.camera);return {x:c.left+(q.x+1)*c.width/2,y:c.top+(1-q.y)*c.height/2}}""",coords)
 def face():
  fresh('cube');view('topo');view('frame');giz('face');x,y,z=sel()['p'];pt=proj([x,y,z+10]);p.mouse.click(pt['x'],pt['y']);verify(abs(sel()['q'][3])<.1,'Top face should become downward')
 case('gizmo face: clique na face superior',face)
 def move_piece():
  fresh('cube');view('topo');view('frame');x,y,z=sel()['p'];a=proj([x,y,z+10]);q=proj([x+3,y,z+10]);p.mouse.move(a['x'],a['y']);p.mouse.down();p.mouse.move(q['x'],q['y'],steps=5);p.mouse.up();verify(abs(sel()['p'][0]-x)>1,'não deslocou')
 case('arraste real da peça no plano',move_piece)

 def real_connect():
  fresh('cube','cube');tool('connectParts');p.locator('#epGo').click();p.locator('#cxCheck').click();verify(p.locator('#cxApply').is_enabled(),p.locator('#cxResult').inner_text());p.locator('#cxApply').click()
  verify(p.evaluate('IMP3D.S.objetos.length===2 && IMP3D.S.objetos.every(o=>o.assembly && o.assembly.links.length && o.geo.index.count/3>12)'))
  tool('assembly');verify(p.locator('#amGroup').is_visible());p.locator('#amPlan').click();p.wait_for_function("document.querySelector('#amPlanResult')?.textContent.includes('Ordem estrutural sugerida')",timeout=5000)
  verify(p.locator('#amStep').is_enabled())
  return 'encaixe benigno de dois cubos, metadados de vínculo, plano estrutural e passo'
 case('conectar dois cubos e planejar montagem',real_connect)
 def drag_world(a,b):
  x=proj(a);y=proj(b);p.mouse.move(x['x'],x['y']);p.mouse.down();p.mouse.move(y['x'],y['y'],steps=8);p.mouse.up()
 def frame_handles():
  fresh('cube');view('iso');view('frame');view('zoomOut');view('zoomOut')
 def giz_moveZ():
  frame_handles();giz('mover');x,y,z=sel()['p'];drag_world([x,y,z+21.5],[x,y,z+26.5]);verify(sel()['p'][2]>z+1,'alça Z não alterou elevação: '+str(sel()['p']))
 case('alça Z com arraste real',giz_moveZ)
 def giz_scaleX():
  frame_handles();giz('escala');x,y,z=sel()['p'];drag_world([x+18,y,z],[x+23,y,z]);verify(sel()['s'][0]>1.05,'alça X não alterou escala: '+str(sel()['s']))
 case('alça escala X com arraste real',giz_scaleX)
 def giz_ringZ():
  fresh('cube');view('topo');view('frame');view('zoomOut');view('zoomOut');giz('rotacionar');x,y,z=sel()['p'];r=18;a=.65;c=1.17;drag_world([x+r*math.cos(a),y+r*math.sin(a),z],[x+r*math.cos(c),y+r*math.sin(c),z]);verify(abs(sel()['q'][2])>.05,'anel Z não alterou quaternão: '+str(sel()['q']))
 case('anel rotação Z com arraste real',giz_ringZ)

 def cut():
  fresh('cube');giz('cortar');p.locator('#gzCorteN').fill('10');p.locator('#gzCorteN').press('Tab');p.locator('#gzCortar').click();verify(n()==2 and all(o['faces']>0 for o in state()))
 case('gizmo corte em duas partes',cut)
 def measure():
  fresh('cube');view('topo');view('frame');giz('medir');x,y,z=sel()['p'];a=proj([x+5,y-5,z+10]);q=proj([x+5,y+5,z+10]);p.mouse.click(a['x'],a['y']);p.mouse.click(q['x'],q['y']);s=p.locator('#gzMedida').inner_text();verify('mm' in s and '10,00' in s,s)
  p.locator('#gzReal').fill('20');p.locator('#gzAplicaReal').click();verify(all(approx(v,2,.2) for v in sel()['s']),str(sel()['s']))
 case('medir dois pontos e escalar pela régua',measure)
 def measure_zero():
  fresh('cube');view('topo');view('frame');giz('medir');x,y,z=sel()['p'];a=proj([x,y,z+10]);p.mouse.click(a['x'],a['y']);p.mouse.click(a['x'],a['y']);verify('0,00 mm' in p.locator('#gzMedida').inner_text(),'pontos iguais não registrados');p.locator('#gzReal').fill('20');p.locator('#gzAplicaReal').click()
  verify(all(v is not None and math.isfinite(v) and v==1 for v in sel()['s']),'escala inválida após medida zero: '+str(sel()['s']))
 case('medir ponto repetido deve bloquear escala inválida',measure_zero)
 reload()

 def pointer_cancel():
  fresh('cube');view('topo');view('frame');x,y,z=sel()['p'];a=proj([x,y,z+10]);q=proj([x+3,y,z+10]);p.mouse.move(a['x'],a['y']);p.mouse.down();p.mouse.move(q['x'],q['y'],steps=5)
  verify(p.evaluate('!IMP3D.controles.enabled'),'arraste não desativou OrbitControls')
  p.locator('#tela3d').dispatch_event('pointercancel',{'pointerId':1,'pointerType':'mouse','bubbles':True})
  ok=p.evaluate('IMP3D.controles.enabled');p.mouse.up();verify(ok,'pointercancel deixou OrbitControls travado')
 case('pointercancel libera arraste',pointer_cancel)
 def measure_cross():
  fresh('cube','cube');view('topo');objs=state();a=objs[0]['inst'][0]['p'];z=objs[1]['inst'][0]['p'];pt1=proj([a[0],a[1],a[2]+10]);pt2=proj([z[0],z[1],z[2]+10]);giz('medir');p.mouse.click(pt1['x'],pt1['y']);p.mouse.click(pt2['x'],pt2['y'])
  verify('Medida geral' in p.locator('#gzMedida').inner_text() and 'mm' in p.locator('#gzMedida').inner_text(),'medição entre peças não registrada');p.locator('#gzReal').fill('40');p.locator('#gzAplicaReal').click();verify(all(all(v==1 for v in m['s']) for o in state() for m in o['inst']),'medida entre peças escalou uma peça indevidamente')
 case('medida entre peças não deve alterar escala',measure_cross)
 def elevated_xy():
  fresh('cube');field('pz','28,00');field('px','60,00');verify(approx(sel()['p'][2],28),'mover XY perdeu elevação')
 case('mover XY mantém elevação Z',elevated_xy)

 # destructive synthetic invalid state isolated page is discarded before later cases.
 reload()
 def camera_axis(name,axis,sign):
  fresh('cube');view(name);d=p.evaluate('IMP3D.camera.position.clone().sub(IMP3D.controles.target).toArray()')
  verify(d[axis]*sign>max(abs(v) for i,v in enumerate(d) if i!=axis),str(d))
 for name,axis,sign in [('topo',2,1),('base',2,-1),('frente',1,-1),('tras',1,1),('esquerda',0,-1),('direita',0,1)]:
  case('vista '+name,lambda n=name,a=axis,s=sign:camera_axis(n,a,s))
 def iso():
  fresh('cube');view('iso');d=p.evaluate('IMP3D.camera.position.clone().sub(IMP3D.controles.target).toArray()');verify(d[0]<0 and d[1]<0 and d[2]>0,str(d))
 case('vista iso',iso)
 def zoom():
  fresh('cube');view('iso');dist=lambda:p.evaluate('IMP3D.camera.position.distanceTo(IMP3D.controles.target)')
  x=dist();view('zoomIn');verify(dist()<x);view('zoomOut');verify(approx(dist(),x))
  view('frame');verify(dist()<x)
 case('zoom entrada/saída/enquadrar',zoom)
 def wire():
  fresh('cube');view('wire');verify(sel()['wire']);view('wire');verify(not sel()['wire'])
 case('vista em arame',wire)
 def grid():
  fresh('cube');view('iso');p.wait_for_timeout(150);a=p.locator('#tela3d').screenshot();view('grid');p.wait_for_timeout(150);d=p.locator('#tela3d').screenshot();verify(a!=d,'render não mudou');view('grid')
 case('grade efetivamente muda render',grid)
 def panel():
  fresh('cube');before=p.locator('#btPainel').get_attribute('aria-expanded');view('panel');after=p.locator('#btPainel').get_attribute('aria-expanded');verify(before!=after);view('panel');verify(p.locator('#btPainel').get_attribute('aria-expanded')==before)
 case('recolher/abrir painel',panel)
 def full():
  fresh('cube');view('fullscreen');p.wait_for_function('!!document.fullscreenElement',timeout=3000);view('fullscreen');p.wait_for_function('!document.fullscreenElement',timeout=3000)
 case('fullscreen web (host-dependent)',full)
 def slice_ui():
  fresh('cube')
  # Mock explicitly in static demo: never invokes a physical API or an actual slicing executable.
  p.evaluate("""()=>{const original=window.fetch;window.__auditSlice=null;window.fetch=(input,opts={})=>{if(input==='/api/fatiar'){window.__auditSlice=JSON.parse(opts.body);return Promise.resolve(new Response(JSON.stringify({texto_gcode:'; MESA3D_SIMULACAO_NAO_IMPRIMIR\\nG90\\nM82\\nG1 Z0.2 F600\\nG1 X90 Y90 F3000\\nG1 X110 Y90 E1 F1200\\nG1 X110 Y110 E2\\n',gcode:'synthetic.gcode',experimental:true,resumo:{},avisos:['fixture isolada']}),{status:200,headers:{'Content-Type':'application/json'}}));}return original(input,opts)}}""")
  p.locator('#motorFatiar').select_option('local')
  p.locator('#btFatiar').click();p.wait_for_function("IMP3D.S.aba==='visualizar' && !!IMP3D.S.fatiado",timeout=6000)
  r=p.evaluate('window.__auditSlice');verify(r['motor']=='local' and len(r['pecas'])==1 and r['ajustes']['manter_posicao']==True)
  verify(p.locator('#btExportar').is_disabled() and p.locator('#btCartao').is_disabled() and p.locator('#btEnviar').is_disabled())
  return 'payload 1 peça, motor local; marcador experimental bloqueia saída; mock (motor real não testado)'
 case('fatiamento: interface, payload, preview e bloqueio experimental',slice_ui)
 p.screenshot(path=OUT/'final-auditoria.png')
 b.close()
srv.shutdown();thread.join()
summary={'sha':'56540a4aadb760927a633ff5273d77bcf03ba567','mode':'browser preview static offline; synthetic models; slice response mock','results':results,'pageerrors':errs,'posts':posts}
(OUT/'audit.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
print('SUMMARY',sum(x['status']=='PASS' for x in results),sum(x['status']=='FAIL' for x in results),'network_POST',len(posts),flush=True)

target={'remover exatamente instância selecionada','posição Z numérica','ponto decimal aceito','medir ponto repetido deve bloquear escala inválida','pointercancel libera arraste','medida entre peças não deve alterar escala','mover XY mantém elevação Z'}
failures=[x for x in results if x['tool'] in target and x['status']!='PASS']
assert not failures, failures
assert target=={x['tool'] for x in results if x['tool'] in target}
