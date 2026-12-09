from pathlib import Path
import os,sys,json,time,tempfile,subprocess,urllib.request,urllib.error
R=Path(__file__).resolve().parents[1];url='http://127.0.0.1:8879'
with tempfile.TemporaryDirectory() as d:
 p=subprocess.Popen([sys.executable,'PROGRAMA/servidor.py'],cwd=R,env={**os.environ,'MESA3D_DATA':d,'IMP3D_PORTA':'8879'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 def get(path):return json.load(urllib.request.urlopen(url+path,timeout=5))
 def post(path,body):return json.load(urllib.request.urlopen(urllib.request.Request(url+path,data=json.dumps(body).encode(),headers={'Content-Type':'application/json','Origin':url}),timeout=10))
 try:
  for _ in range(60):
   try:get('/api/estado');break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('server unavailable')
  assert 'disponivel' in get('/api/prusa/status');print('PASS consulta Prusa')
  r=post('/api/teste/labirinto-gcode',{'ajustes':{}});assert r['preflight']['aprovado_estatico'] and r['resumo']['camadas']==8;print('PASS geração real do G-code')
  text=r['texto_gcode'];assert post('/api/gcode/preflight',{'gcode':text})['aprovado_estatico'];print('PASS pré-checagem HTTP')
  assert not post('/api/gcode/preflight',{'gcode':text+'M500\n'})['aprovado_estatico'];print('PASS rejeição estática EEPROM')
  post('/api/conectar',{'porta':'VIRTUAL','mesa':[235,235,280]});print('PASS conexão virtual')
  post('/api/teste/iniciar',{'modelo':'labirinto','gcode':text,'confirmado':True,'perfil':{'altura_camada':.2}});print('PASS envio do arquivo gerado')
  post('/api/pausar',{'sim':True})
  for _ in range(60):
   if get('/api/situacao')['pausa_confirmada']:break
   time.sleep(.05)
  else:raise AssertionError('pausa não confirmada')
  print('PASS pausa confirmada')
  report=post('/api/teste/diagnosticar',{'sintoma':'sem_extrusao'});assert report['arquivo']['depositos']>0;print('PASS diagnóstico do arquivo gerado')
  post('/api/pausar',{'sim':False})
  for _ in range(200):
   s=get('/api/situacao')
   if not s['imprimindo']:break
   time.sleep(.05)
  assert s['linha']==s['total'] and not s['erro_envio'],s;print('PASS conclusão do envio',s['total'],'comandos')
  post('/api/desconectar',{});print('PASS desconexão')
 finally:p.terminate();p.wait(timeout=5)
