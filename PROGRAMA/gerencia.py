"""Local engine inventory, declarative plugin manifests, atomic project checkpoints."""
import json, os, pathlib, tempfile, time, threading, re, hashlib
import fatiador_avancado
import prusa_local
import embedded_scan
LOCK=threading.RLock()
LIMIT=24*1024*1024
ENGINES=[('prusa','PrusaSlicer integrado (Windows)','componente CLI · revisão obrigatória'),('sensores','Telemetria e calibração','consulta de rede · sem gravação'),('knowledge','Diagnóstico e grafo local','consultivo · relatos não verificados'),('avancado','Fatiador avançado','experimental · requer Shapely'),('local','Fatiador geométrico','experimental · somente prévia'),('scan3d','SCAN3D integrado','motor próprio incorporado'),('radial','Radial','experimental'),('belt','Esteira','experimental'),('twin','Gêmeo digital','experimental'),('multiaxis','Cinemáticas multieixos','experimental · amostragem'),('frota','Frota','adaptadores de consulta'),('bancada','Mapa de bancada','experimental')]
def atomic(path,data):
    path=pathlib.Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    b=json.dumps(data,ensure_ascii=False,allow_nan=False).encode()
    if len(b)>LIMIT:raise ValueError('Limite de sessão: 24 MiB.')
    fd,tmp=tempfile.mkstemp(dir=path.parent,prefix='.mesa-')
    try:
        with os.fdopen(fd,'wb') as f:f.write(b);f.flush();os.fsync(f.fileno())
        os.replace(tmp,path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)
def load(path,default):
    path=pathlib.Path(path)
    if not path.exists():return default
    if path.stat().st_size>LIMIT:raise ValueError('Arquivo de estado acima do limite.')
    return json.loads(path.read_text(encoding='utf-8'))
class Manager:
    def __init__(self,root,scan):self.root=pathlib.Path(root);self.scan=scan
    def info(self,d=None):
        return {'engines':[dict(id=i,nome=n,estado=s,disponivel=((os.path.isfile(os.path.join(self.scan,'scan3d','fatiador.py')) and embedded_scan.status()['scan3d']) if i=='scan3d' else bool(prusa_local.executable()) if i=='prusa' else fatiador_avancado.AVAILABLE if i=='avancado' else True)) for i,n,s in ENGINES], 'plugins':load(self.root/'plugins.json',[]),'sessao':(self.root/'session.json').exists(),'version':'3.3B'}
    def save(self,d):
        if d.get('schema')!=1 or not isinstance(d.get('objetos'),list) or len(d['objetos'])>128:raise ValueError('Formato de sessão inválido.')
        with LOCK:
            p=self.root/'session.json';prev=self.root/'session.previous.json'
            if p.exists():atomic(prev,load(p,{}))
            atomic(p,dict(schema=1,objetos=d['objetos'],salvo=time.time()))
        return {'ok':True}
    def session(self,d=None):
        with LOCK:return load(self.root/'session.json',{'schema':1,'objetos':[]})
    def previous(self,d=None):
        with LOCK:return load(self.root/'session.previous.json',{'schema':1,'objetos':[]})
    def plugin(self,d):
        id=d.get('id','');name=d.get('nome','');version=d.get('versao','')
        if not isinstance(id,str) or not re.fullmatch(r'[a-z0-9][a-z0-9._-]{0,63}',id) or not all(isinstance(x,str) and 1<=len(x)<=100 for x in (name,version)):raise ValueError('Manifesto inválido.')
        with LOCK:
            p=self.root/'plugins.json';items=load(p,[]);items=[x for x in items if x['id']!=id];items.append({'id':id,'nome':name,'versao':version,'estado':'registrado · não executável'});atomic(p,items)
        return {'ok':True}
