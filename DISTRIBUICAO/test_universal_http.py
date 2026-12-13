from pathlib import Path
import os,sys,json,time,tempfile,subprocess,urllib.request,urllib.error
R=Path(__file__).resolve().parents[1]
G='G21\nG90\nM82\nG92 E0\nM109 S200\nG1 Z0.2\nG1 X1 Y2 E0.5\nG1 X2 Y3 E0.8\n'+'G1 X3 E1\n'*120
with tempfile.TemporaryDirectory() as d:
 p=subprocess.Popen([sys.executable,'PROGRAMA/servidor.py'],cwd=R,env={**os.environ,'MESA3D_DATA':d,'IMP3D_PORTA':'8878'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 def get(path):return urllib.request.urlopen('http://127.0.0.1:8878'+path,timeout=5).read()
 def call(path,body,code=200):
  try:
   with urllib.request.urlopen(urllib.request.Request('http://127.0.0.1:8878'+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json'}),timeout=8) as r:assert r.status==code;return json.load(r)
  except urllib.error.HTTPError as e:assert e.code==code,(e.code,e.read());return json.load(e)
 try:
  for _ in range(50):
   try:get('/api/estado');break
   except OSError:time.sleep(.1)
  cat=json.loads(get('/testes-universais/catalogo.json'));assert len(cat)==4;print('PASS catálogo')
  for m in cat:
   b=get('/testes-universais/'+m['arquivo']);assert b==(R/'PROGRAMA/web/testes-universais'/m['arquivo']).read_bytes();print('PASS STL',m['id'])
  assert b'btReferenceScale' in get('/') and b'btUniversal' in get('/');print('PASS controles servidos')
  symptoms={x['id'] for x in json.loads(get('/api/teste/sintomas'))};assert {'sem_extrusao','bico_alto','sem_movimento','canto_sem_extrusao','alto_sem_extrusao','fluxo_interrompido','canto_volta_centro'}<=symptoms;print('PASS sintomas essenciais')
  call('/api/teste/iniciar',{'modelo':'labirinto','gcode':G,'confirmado':False},400);print('PASS exige confirmação')
  call('/api/conectar',{'porta':'VIRTUAL','baud':115200,'mesa':[235,235,280]});print('PASS conexão virtual')
  call('/api/teste/iniciar',{'modelo':'labirinto','gcode':'; MESA3D_SIMULACAO_NAO_IMPRIMIR\n'+G,'confirmado':True},400);print('PASS bloqueio experimental')
  call('/api/teste/iniciar',{'modelo':'labirinto','gcode':G,'confirmado':True,'perfil':{'altura_camada':.2}});print('PASS iniciar virtual')
  call('/api/pausar',{'sim':True});
  for _ in range(50):
   s=json.loads(get('/api/situacao'))
   if s.get('pausa_confirmada'):break
   time.sleep(.03)
  assert s['pausa_confirmada'];print('PASS pausa confirmada de envio')
  report=call('/api/teste/diagnosticar',{'sintoma':'sem_extrusao','observacao':'bico sem fluxo'});assert report['arquivo']['depositos']>0 and report['pausa_envio_confirmada'];assert report['observacao']=='bico sem fluxo' and (Path(d)/'DADOS/testes_guiados'/(report['registro']+'.json')).is_file();print('PASS diagnóstico de arquivo e telemetria')
  call('/api/pausar',{'sim':False});print('PASS retomada autorizada')
  for _ in range(150):
   if not json.loads(get('/api/situacao'))['imprimindo']:break
   time.sleep(.03)
  assert json.loads(get('/api/situacao'))['linha']==128;print('PASS envio virtual concluído')
  call('/api/desconectar',{});print('PASS desconectar')
 finally:p.terminate();p.wait(timeout=5)
