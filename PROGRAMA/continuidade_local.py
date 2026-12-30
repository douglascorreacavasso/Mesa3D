"""Independent auto-checkpoint and loopback-only pairing prototype."""
import hashlib, hmac, json, secrets, time, threading
from gerencia import atomic, load, LIMIT, checkpoint_summary

class Continuity:
    def __init__(self, root, clock=time.monotonic):
        from pathlib import Path
        self.root=Path(root); self.clock=clock; self.lock=threading.RLock(); self.pin=None; self.token=None; self.exp=0; self.token_exp=0; self.attempts=0
    def auto(self, d=None):
        with self.lock: return load(self.root/'auto.json', {'schema':1,'objetos':[], 'revision':0})
    def previous(self,d=None):
        with self.lock: return load(self.root/'auto.previous.json', {'schema':1,'objetos':[], 'revision':0})
    def checkpoints(self):
        with self.lock:
            return {'automatic':checkpoint_summary(self.root/'auto.json',True),
                    'automaticPrevious':checkpoint_summary(self.root/'auto.previous.json',True)}
    def save(self,d):
        if d.get('schema')!=1 or not isinstance(d.get('objetos'),list) or len(d['objetos'])>128 or type(d.get('revision')) is not int: raise ValueError('Checkpoint inválido.')
        raw=json.dumps(d['objetos'],ensure_ascii=False,sort_keys=True,allow_nan=False).encode()
        if len(raw)>LIMIT-4096: raise ValueError('Checkpoint excede 24 MiB.')
        digest=hashlib.sha256(raw).hexdigest()
        with self.lock:
            old=self.auto()
            if d['revision']!=old['revision']: return {'ok':False,'conflict':True,'revision':old['revision']}
            if old.get('digest')==digest: return {'ok':True,'revision':old['revision'],'unchanged':True}
            if old['revision']: atomic(self.root/'auto.previous.json',old)
            new=dict(schema=1,objetos=d['objetos'],revision=old['revision']+1,salvo=time.time(),digest=digest)
            atomic(self.root/'auto.json',new);return {'ok':True,'revision':new['revision']}
    def issue(self,d=None):
        with self.lock:
            self.pin=f'{secrets.randbelow(1000000):06d}'; self.exp=self.clock()+120; self.attempts=0;self.token=None
            return {'pin':self.pin,'expires_in':120,'scope':'status:read','transport':'loopback'}
    def exchange(self,d):
        with self.lock:
            if self.pin is None or self.clock()>=self.exp or self.attempts>=5: raise ValueError('PIN indisponível ou expirado.')
            self.attempts+=1
            p=d.get('pin')
            if not isinstance(p,str) or len(p)!=6 or not hmac.compare_digest(p,self.pin): raise ValueError('PIN inválido.')
            self.pin=None; self.token=secrets.token_urlsafe(32); self.token_exp=self.clock()+1800
            return {'token':self.token,'expires_in':1800,'scope':'status:read'}
    def status(self,d):
        with self.lock:
            t=d.get('token');
            if not self.token or self.clock()>=self.token_exp or not isinstance(t,str) or len(t)>128 or not hmac.compare_digest(t,self.token): raise ValueError('Sessão inválida ou expirada.')
            return {'ok':True,'version':'3.1B','scope':'status:read','transport':'loopback','checkpoint_revision':self.auto()['revision']}
    def revoke(self,d=None):
        with self.lock: self.pin=None;self.token=None;return {'ok':True}
