"""Local job cancellation; no serial start, no remote destinations, no key exposure."""
import base64, ctypes, json, os, threading, time
from ctypes import wintypes
from pathlib import Path
from urllib.request import Request, build_opener, ProxyHandler, HTTPRedirectHandler

class Blob(ctypes.Structure):
    _fields_=[("cbData",wintypes.DWORD),("pbData",ctypes.POINTER(ctypes.c_ubyte))]

def load_key(dados):
    override=os.environ.get("MESA3D_OCTOPRINT_KEY_DPAPI")
    path=Path(override) if override else Path(dados)/"octoprint-key.dpapi"
    if not path.is_file():
        return None
    data=base64.b64decode(path.read_bytes().strip(),validate=True)
    buf=(ctypes.c_ubyte*len(data)).from_buffer_copy(data)
    source=Blob(len(data),ctypes.cast(buf,ctypes.POINTER(ctypes.c_ubyte)))
    target=Blob()
    unprotect=ctypes.windll.crypt32.CryptUnprotectData
    unprotect.argtypes=[ctypes.POINTER(Blob),ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,ctypes.c_void_p,wintypes.DWORD,ctypes.POINTER(Blob)]
    unprotect.restype=wintypes.BOOL
    free=ctypes.windll.kernel32.LocalFree
    free.argtypes=[ctypes.c_void_p];free.restype=ctypes.c_void_p
    if not unprotect(ctypes.byref(source),None,None,None,None,1,ctypes.byref(target)):
        raise ValueError("Credencial OctoPrint indisponivel")
    try:
        value=ctypes.string_at(target.pbData,target.cbData).decode("utf-8").strip()
    finally:
        ctypes.memset(target.pbData,0,target.cbData)
        free(ctypes.cast(target.pbData,ctypes.c_void_p))
    if not value or len(value)>512 or any(c.isspace() or ord(c)<33 or ord(c)>126 for c in value):
        raise ValueError("Credencial OctoPrint invalida")
    return value

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs): return None

class Octo:
    def __init__(self,dados, opener=None, key_loader=None):
        self.dados=dados
        self.opener=opener or build_opener(ProxyHandler({}),NoRedirect())
        self.key_loader=key_loader or load_key
    def _req(self,key,data=None):
        q=Request("http://127.0.0.1:5000/api/job",data=data,headers={"X-Api-Key":key,"Content-Type":"application/json","Accept":"application/json"},method="POST" if data is not None else "GET")
        with self.opener.open(q,timeout=3) as r:
            return r.status,r.read(65537)
    def state(self):
        try: key=self.key_loader(self.dados)
        except Exception: return {"state":"unknown","detail":"Credencial OctoPrint nao pode ser aberta."}
        if key is None: return {"state":"not_configured","detail":"OctoPrint nao configurado."}
        try:
            code,body=self._req(key)
            if code!=200 or len(body)>65536: raise ValueError()
            raw=json.loads(body)
            state=str(raw.get("state","")).strip().lower()
            if state in ("printing","paused","pausing","starting","resuming"):
                return {"state":"active","detail":"Trabalho OctoPrint ativo."}
            if state in ("cancelling","canceling","finishing"):
                return {"state":"stopping","phase":state,"detail":"OctoPrint em transicao; aguarde."}
            if state in ("operational","ready","offline","closed","disconnected"):
                return {"state":"idle","phase":state,"detail":"OctoPrint sem trabalho ativo."}
            return {"state":"unknown","detail":"Estado do OctoPrint nao reconhecido."}
        except Exception:
            return {"state":"unknown","detail":"OctoPrint sem resposta confiavel."}
    def cancel(self):
        # Caller has independently checked idle/active state and ambiguity.
        try:
            key=self.key_loader(self.dados)
            if not key: return False
            code,_=self._req(key,b'{"command":"cancel"}')
            return code==204
        except Exception:
            return False

class Stop:
    def __init__(self,con,octo,sleep=time.sleep):
        self.con=con; self.octo=octo;self.lock=threading.Lock();self.sleep=sleep
    def _status(self):
        try:
            usb=self.con.situacao()
            direct=("active" if usb.get("imprimindo") and usb.get("conectado") else
                    "unknown" if usb.get("imprimindo") else "idle")
        except Exception: direct="unknown"
        octo=self.octo.state()
        o=octo["state"]
        if direct=="unknown" or (direct=="active" and o in ("active","stopping","unknown")):
            state,target,msg="ambiguous",None,"Conexoes ambiguas; nenhum cancelamento enviado."
        elif o=="active": state,target,msg="active","octoprint","Impressao ativa no OctoPrint."
        elif o=="stopping": state,target,msg="stopping","octoprint","OctoPrint em transicao."
        elif direct=="active": state,target,msg="active","usb","Impressao ativa via USB."
        elif o=="unknown": state,target,msg="unknown",None,octo["detail"]
        else: state,target,msg="idle",None,"Nenhum trabalho ativo identificado."
        return dict(state=state,target=target,message=msg,octoprint=o,usb=direct)
    def status(self,_d=None):
        with self.lock:return self._status()
    def cancel(self,d=None):
        with self.lock:
            s=self._status()
            if not isinstance(d,dict) or d.get("target") not in ("octoprint","usb"):
                return dict(s,ok=False,confirmed=False,message="Selecione o trabalho ativo identificado.")
            if s["state"]!="active" or s["target"]!=d["target"]:
                return dict(s,ok=False,confirmed=False,message="Estado mudou ou ambiguo; nada enviado. "+s["message"])
            if s["target"]=="octoprint":
                if not self.octo.cancel():
                    return dict(s,ok=False,confirmed=False,message="OctoPrint nao confirmou HTTP 204; consulte o estado. Sem repeticao automatica.")
                for i in range(4):
                    report=self.octo.state(); now=report["state"]
                    if report.get("phase") in ("cancelling","canceling","operational"):
                        return dict(s,ok=True,confirmed=True,state=now,message="Cancelamento aceito pelo OctoPrint; "+("em transicao." if now=="stopping" else "sem trabalho ativo." ))
                    if i!=3:self.sleep(.3)
                return dict(s,ok=True,confirmed=False,state="unknown",message="HTTP 204 recebido, mas estado final nao confirmado; verifique OctoPrint.")
            try:
                self.con.cancelar()
                now=self.con.situacao()
                if now.get("imprimindo"):
                    return dict(s,ok=False,confirmed=False,message="USB ainda relata impressao ativa.")
                thermal=bool(now.get("cancelamento_termico",{}).get("confirmado"))
                return dict(s,ok=True,confirmed=thermal,state="idle",message="Fila USB parou. "+("Desligamento termico confirmado." if thermal else "Desligamento termico nao confirmado; confira a impressora."))
            except Exception:
                return dict(s,ok=False,confirmed=False,message="Cancelamento USB nao confirmado; confira a impressora.")

