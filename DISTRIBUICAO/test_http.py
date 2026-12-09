from pathlib import Path
import subprocess,sys,time,urllib.request,urllib.error,json,tempfile,os,zipfile
R=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as d:
 procs=[subprocess.Popen([sys.executable,'-m','http.server','8765','--bind','127.0.0.1'],cwd=R,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL),subprocess.Popen([sys.executable,'PROGRAMA/servidor.py'],cwd=R,env={**os.environ,'MESA3D_DATA':d},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)]
 try:
  for _ in range(30):
   try:
    urllib.request.urlopen('http://127.0.0.1:8765/',timeout=1).close();urllib.request.urlopen('http://127.0.0.1:8862/api/estado',timeout=1).close();break
   except Exception:time.sleep(.2)
  else:raise RuntimeError('Servidores locais indisponíveis no ambiente')
  def get(port,path):return urllib.request.urlopen(f'http://127.0.0.1:{port}'+path,timeout=5).read()
  assert b'id="mobile"' in get(8765,'/');print('PASS index estático')
  assert b'MESA_LOCAL_SERVER' not in get(8765,'/PROGRAMA/web/index.html');print('PASS HTML público sem marcador local')
  assert b'window.MESA_LOCAL_SERVER=true' in get(8862,'/');print('PASS marcador local')
  assert json.loads(get(8862,'/api/estado'))['versao']=='3.3B';print('PASS versão API')
  assert json.loads(get(8862,'/api/perfis'))['impressoras'];print('PASS perfis locais')
  assert json.loads(get(8765,'/PROGRAMA/web/preview-data.json'))['adjustments'];print('PASS perfis estáticos')
  for f in (R/'downloads').glob('Mesa3D-*'):
   assert len(get(8765,'/downloads/'+f.name))==f.stat().st_size;print('PASS download '+f.name)
  assert b'twin-lab' in get(8862,'/central.html');print('PASS gêmeo digital local')
  assert b'Twin' in get(8765,'/PROGRAMA/web/twin-core.js');print('PASS motor gêmeo digital público')
  assert b'multi-lab' in get(8862,'/central.html') and b'multi-lab' in get(8765,'/PROGRAMA/web/central.html');print('PASS laboratório multieixos local e público')
  assert b'MultiAxis' in get(8862,'/multiaxis-core.js') and b'MultiAxis' in get(8765,'/PROGRAMA/web/multiaxis-core.js');print('PASS motor multieixos servido')
  assert b'0x123e60' in get(8862,'/app.js') and b'0x38ff9c' in get(8862,'/app.js');print('PASS cores da geometria 3D')
  assert get(8765,'/Mesa3D.exe')==get(8765,'/downloads/Mesa3D-Setup-Windows-x64.exe');print('PASS executável raiz igual instalador')
  assert b'/api/encerrar' in get(8862,'/distribuicao/');print('PASS painel instalação local')
  assert b'reparoAvancado' in get(8862,'/') and b'regionShape' in get(8862,'/');print('PASS controles reparo e forma regional')
  for module in ('mesh-repair-core.mjs','mesh-repair-ui.mjs'):
   with urllib.request.urlopen('http://127.0.0.1:8862/'+module) as response:
    assert 'javascript' in response.headers.get('Content-Type') and len(response.read())>100;print('PASS módulo e MIME '+module)
  assert b'export function repair' in get(8765,'/PROGRAMA/web/mesh-repair-core.mjs');print('PASS reparo público')
  assert b'Central de motores'  in get(8862,'/gerencia.html');print('PASS central motores')
  assert json.loads(get(8862,'/api/gerencia'))['engines'];print('PASS inventário')
  def post(path,data):
   req=urllib.request.Request('http://127.0.0.1:8862'+path,data=json.dumps(data).encode(),headers={'Origin':'http://127.0.0.1:8862','Content-Type':'application/json'});return json.load(urllib.request.urlopen(req))
  assert b'Diagn' in get(8862,'/conhecimento.html');print('PASS interface conhecimento')
  assert len(json.loads(get(8862,'/api/conhecimento/catalogo'))['symptoms'])==5;print('PASS catálogo diagnóstico')
  sys.path.insert(0,str(R/'PROGRAMA'))
  from test_autonomia import cube
  import fatiador_avancado as A
  if A.AVAILABLE:
   sliced=post('/api/fatiar',{'motor':'avancado','pecas':[cube()],'ajustes':{'paredes':2,'camadas_topo':1,'camadas_base':1}})
   assert sliced['experimental'] and sliced['gcode'] is None and 'Perimeter' in sliced['resumo']['comprimento_por_tipo_mm'];print('PASS fatiador avançado HTTP')
   try:post('/api/imprimir',{'gcode':sliced['texto_gcode']});raise AssertionError('prévia aceita')
   except urllib.error.HTTPError as e:assert e.code==400;print('PASS bloqueio prévia avançada HTTP')
   support=post('/api/fatiar',{'motor':'avancado','pecas':[cube((10,10,3),(20,20,5))],'ajustes':{'suporte':True,'tipo_suporte_local':'ramificado','altura_camada':.5}})
   assert support['experimental'] and support['gcode'] is None and support['resumo']['suportes']['camadas_suporte']>0 and 'Support material' in support['texto_gcode'];print('PASS suportes HTTP')
   assert b'id="supportMode"' in get(8862,'/');print('PASS controles de suporte HTTP')
   assert b'id="infillPattern"' in get(8862,'/');print('PASS controles preenchimento HTTP')
   for pat in ('giroide','colmeia','voronoi'):
    res=post('/api/fatiar',{'motor':'avancado','pecas':[cube(hi=(30,30,3))],'ajustes':{'padrao_local':pat,'altura_camada':.5,'camadas_topo':0,'camadas_base':0,'preenchimento':25}})
    assert res['experimental'] and res['gcode'] is None and res['resumo']['preenchimento_local']['efetivo']==pat and 'Internal infill' in res['texto_gcode'];print('PASS preenchimento HTTP '+pat)
   assert b'id="infillDesigner"' in get(8862,'/') and b'tileCanvas' in get(8862,'/regioes-ui.js');print('PASS editor regional HTTP')
   tile={'id':'custom:test','nome':'X','passo':8,'tracos':[[[0,0],[1,1]],[[0,1],[1,0]]]}
   regional=post('/api/fatiar',{'motor':'avancado','pecas':[cube(hi=(30,30,3))],'ajustes':{'altura_camada':.5,'camadas_topo':0,'camadas_base':0,'padroes_personalizados':[tile],'regioes_infill':[{'limites':[0,0,0,15,30,3],'padrao':'custom:test','densidade':20,'angulo':0},{'limites':[15,0,0,30,30,3],'padrao':'direcional','densidade':30,'angulo':45}],'direcao_carga':45}})
   assert regional['experimental'] and regional['gcode'] is None and {r['padrao'] for r in regional['resumo']['regioes_infill']}=={'custom:test','direcional'};print('PASS desenho e regiões HTTP')
   shape=post('/api/fatiar',{'motor':'avancado','pecas':[cube(hi=(30,30,3))],'ajustes':{'altura_camada':.5,'camadas_topo':0,'camadas_base':0,'regioes_infill':[{'limites':[0,0,0,15,30,3],'forma':'elipse','padrao':'grade','densidade':20},{'limites':[15,0,0,30,30,3],'forma':'poligono','pontos':[[15,0],[30,0],[15,30]],'padrao':'direcional','densidade':30}]}})
   assert shape['experimental'] and shape['gcode'] is None and {'grade','direcional'}<={v['padrao'] for v in shape['resumo']['regioes_infill']};print('PASS regiões elípticas e poligonais HTTP')
   assert 0<=regional['resumo']['analise_direcional']['alinhamento']<=1;print('PASS análise direcional HTTP')
   try:post('/api/imprimir',{'gcode':regional['texto_gcode']});raise AssertionError('regional experimental aceito')
   except urllib.error.HTTPError as e:assert e.code==400;print('PASS bloqueio regional experimental HTTP')
   try:post('/api/imprimir',{'gcode':res['texto_gcode']});raise AssertionError('preenchimento experimental aceito')
   except urllib.error.HTTPError as e:assert e.code==400;print('PASS bloqueio preenchimento experimental HTTP')
   try:post('/api/imprimir',{'gcode':support['texto_gcode']});raise AssertionError('suporte experimental aceito')
   except urllib.error.HTTPError as e:assert e.code==400;print('PASS bloqueio suporte experimental HTTP')
  assert b'id="sensor-lab"' in get(8862,'/central.html') and b'id="sensor-lab"' in get(8765,'/PROGRAMA/web/central.html');print('PASS painel sensores local e público')
  assert b'/api/sensores/consulta' in get(8862,'/sensores-ui.js');print('PASS script sensores servido')
  cal=post('/api/sensores/calibracao',{'eixo':'X','nominal_mm':100,'medidas_mm':[99,99,99],'passos_atuais':80});assert cal['aplicado'] is False and abs(cal['passos_hipoteticos']-80*100/99)<1e-8;print('PASS calibração HTTP')
  try:post('/api/sensores/consulta',{'proto':'OctoPrint','endereco':'http://8.8.8.8'});raise AssertionError('IP público aceito')
  except urllib.error.HTTPError as e:assert e.code==400;print('PASS consulta de sensor IP público recusada')
  case=dict(sintoma='aderencia',hipotese='mesa_suja',evidencias=['superficie_suja'],impressora='teste',material='PLA',observacao='falha',resultado='melhorou',correcao='limpeza',observado='aderiu')
  assert post('/api/conhecimento/diagnostico',case)['hipoteses'][0]['id']=='mesa_suja';print('PASS diagnóstico HTTP')
  assert post('/api/conhecimento/caso',case)['ok'];print('PASS relato HTTP')
  assert json.loads(get(8862,'/api/conhecimento'))['casos']==1;print('PASS contagem conhecimento')
  assert post('/api/conhecimento/exportar',{})['schema']=='mesa3d.knowledge.v1';print('PASS exportação HTTP')
  assert json.loads(get(8862,'/api/grafo'))['arestas'];print('PASS grafo local HTTP')
  assert post('/api/sessao',{'schema':1,'objetos':[]})['ok'];assert json.loads(get(8862,'/api/sessao'))['salvo'];print('PASS sessão HTTP')
  assert post('/api/plugins/registrar',{'id':'teste','nome':'Teste','versao':'1'})['ok'];assert json.loads(get(8862,'/api/gerencia'))['plugins'];print('PASS catálogo plugin HTTP')
  try:post('/api/imprimir',{'gcode':'; MESA3D_SIMULACAO_NAO_IMPRIMIR\nG0 X1'});raise AssertionError('simulação aceita')
  except urllib.error.HTTPError as e:assert e.code==400;print('PASS recusa impressão experimental')
  assert post('/api/autosave',{'schema':1,'objetos':[],'revision':0})['revision']==1;print('PASS autosave HTTP')
  assert post('/api/autosave',{'schema':1,'objetos':[{'nome':'x'}],'revision':0})['conflict'];print('PASS conflito autosave HTTP')
  pin=post('/api/vinculo/novo',{})['pin']; token=post('/api/vinculo/entrar',{'pin':pin})['token']; assert post('/api/vinculo/status',{'token':token})['scope']=='status:read';print('PASS vínculo leitura HTTP')
  assert post('/api/vinculo/revogar',{})['ok'];print('PASS revogação HTTP')
  try:post('/api/vinculo/status',{'token':token});raise AssertionError('token revogado aceito')
  except urllib.error.HTTPError as e:assert e.code==400;print('PASS token revogado bloqueado')
  req=urllib.request.Request('http://127.0.0.1:8862/api/estado',headers={'Host':'external.example'})
  try:urllib.request.urlopen(req);raise AssertionError('Host externo aceito')
  except urllib.error.HTTPError as e:assert e.code==403;print('PASS host externo bloqueado')
  req=urllib.request.Request('http://127.0.0.1:8862/api/encerrar',data=b'{}',headers={'Origin':'https://example.org','Content-Type':'application/json'})
  try:urllib.request.urlopen(req);raise AssertionError('origem externa aceita')
  except urllib.error.HTTPError as e:assert e.code==403;print('PASS bloqueio origem externa')
  req=urllib.request.Request('http://127.0.0.1:8862/api/encerrar',data=b'{}',headers={'Origin':'http://127.0.0.1:8862','Content-Type':'application/json'});assert json.load(urllib.request.urlopen(req))['ok'];print('PASS encerramento autorizado')
 finally:
  for p in procs:
   if p.poll() is None:p.terminate()
   p.wait(timeout=5)
