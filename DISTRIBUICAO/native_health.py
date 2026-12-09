import json,urllib.request
u='http://127.0.0.1:8862'
with urllib.request.urlopen(u+'/api/estado',timeout=10) as f: assert json.load(f)['versao']=='3.3B'
with urllib.request.urlopen(u+'/api/perfis',timeout=10) as f: assert json.load(f)['impressoras']
r=urllib.request.Request(u+'/api/encerrar',data=b'{}',headers={'Origin':u,'Content-Type':'application/json'})
with urllib.request.urlopen(r,timeout=10) as f: assert json.load(f)['ok']
print('Health check e encerramento seguro OK')
