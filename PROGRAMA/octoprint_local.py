"""Read-only loopback OctoPrint integration. Never opens COM or changes OctoPrint.

The app-specific credential is supplied explicitly via MESA3D_OCTOPRINT_API_KEY,
never discovered from other applications. No external URL, proxy, redirect, or
credential echo. A configured OctoPrint profile is not a physical identity.
"""
import http.client
import json
import os
import re
import threading
import time

HOST="127.0.0.1"
PORT=5000
PUBLIC_URL="http://127.0.0.1:5000/"
ENV_KEY="MESA3D_OCTOPRINT_API_KEY"
GET_PATHS=("/api/version","/api/connection","/api/printer","/api/job")
MAX_RESPONSE=131072
COM=re.compile(r"COM[1-9][0-9]*",re.I)
CLOSED={"closed","offline","disconnected"}

def _text(x,n=120):
    return str(x or "")[:n]

def _get(path,key=None,*,connection=http.client.HTTPConnection):
    if path not in GET_PATHS:raise ValueError("Rota de leitura não autorizada.")
    client=connection(HOST,PORT,timeout=.65)
    try:
        headers={"Accept":"application/json","User-Agent":"Mesa3D-OctoPrint-local/1","Cache-Control":"no-cache"}
        if key:headers["X-Api-Key"]=key
        client.request("GET",path,headers=headers)
        response=client.getresponse()
        if response.status!=200:return response.status,None
        if "application/json" not in response.getheader("Content-Type","").lower():return 200,None
        raw=response.read(MAX_RESPONSE+1)
        if len(raw)>MAX_RESPONSE:return 200,None
        value=json.loads(raw.decode("utf-8"))
        return 200,value if isinstance(value,dict) else None
    except (ConnectionRefusedError,FileNotFoundError):
        return 0,None
    except (OSError,http.client.HTTPException,UnicodeError,ValueError):
        return -1,None
    finally:
        client.close()

def _version(value):
    if not isinstance(value,dict):return False
    # Official API version schema, not just an arbitrary port listener.
    return isinstance(value.get("api"),str) and isinstance(value.get("server"),str) and isinstance(value.get("text"),str) and value["text"].lower().startswith("octoprint ")

class OctoPrintLocal:
    def __init__(self,fetch=_get,key_source=None,clock=time.monotonic):
        self.fetch=fetch;self.key_source=key_source or (lambda:os.environ.get(ENV_KEY,""))
        self.clock=clock;self.lock=threading.RLock();self.cached=None;self.cache_at=0
    def _credential(self):
        k=self.key_source()
        return k if isinstance(k,str) and 8<=len(k)<=256 and k.isascii() and not any(c.isspace() or ord(c)<33 or ord(c)>=127 for c in k) else None
    def _read(self,detailed=False):
        key=self._credential()
        status,version=self.fetch("/api/version",None)
        # A key is sent only to the fixed local API endpoint if explicitly configured.
        if key and (status in (401,403) or _version(version)):
            status,version=self.fetch("/api/version",key)
        out={"url":PUBLIC_URL,"credencial_configurada":bool(key),"servico_local":status!=0,
             "identificado":False,"estado":"ausente" if status==0 else "inconclusivo",
             "porta":"","baud":None,"perfil_declarado":"","firmware_confirmado":False,
             "propriedade_comprovada":False,"leitura_autenticada":False,"conexao_ativa":False,
             "conflito_potencial":status!=0,"pode_enviar":False,"pode_calibrar":False}
        if status==0:return out
        if not _version(version):
            out["estado"]="credencial_necessaria" if status in (401,403) else "inconclusivo"
            out["aviso"]="Serviço local na porta 5000; identidade ou autorização não confirmada. Verifique o OctoPrint antes de abrir COM."
            return out
        out.update(identificado=True,versao=_text(version["server"]),api=_text(version["api"]))
        if not key:
            out.update(estado="credencial_necessaria",aviso="OctoPrint local identificado. Configure uma credencial exclusiva da Mesa3D para consultar seu estado. A posse da COM ainda é desconhecida.")
            return out
        status,conn=self.fetch("/api/connection",key)
        current=conn.get("current") if isinstance(conn,dict) else None
        if status!=200 or not isinstance(current,dict) or not isinstance(current.get("state"),str):
            out.update(estado="credencial_necessaria" if status in (401,403) else "inconclusivo",aviso="Não foi possível confirmar a conexão do OctoPrint. Não tente disputar a porta.")
            return out
        port=_text(current.get("port")).upper()
        is_com=bool(COM.fullmatch(port))
        cstate=_text(current["state"])
        closed=cstate.strip().lower() in CLOSED
        active=not closed
        baud=current.get("baudrate")
        profile_id=_text(current.get("printerProfile"))
        out.update(leitura_autenticada=True,estado="conectado" if active else "desconectado",estado_octoprint=cstate,
                   porta=port if is_com else "",baud=baud if isinstance(baud,int) and not isinstance(baud,bool) else None,
                   perfil_declarado=profile_id,conexao_ativa=active,propriedade_comprovada=active and is_com,
                   conflito_potencial=active)
        # Status and profile are from OctoPrint, not a correlated M115 on this physical session.
        out["aviso"]="OctoPrint controla a comunicação. O perfil informado não confirma firmware ou geometria física. Acompanhamento somente leitura." if active else "OctoPrint informa conexão fechada. A Mesa3D ainda precisa da autorização de USB exclusivo."
        if detailed and active:
            ps,printer=self.fetch("/api/printer",key)
            js,job=self.fetch("/api/job",key)
            if ps==200 and isinstance(printer,dict):
                state=printer.get("state") or {}
                flags=state.get("flags") or {} if isinstance(state,dict) else {}
                if isinstance(flags,dict):
                    out["flags"]={k:flags[k] for k in ("operational","printing","paused","pausing","cancelling","error","ready","closedOrError") if type(flags.get(k)) is bool}
                temps=printer.get("temperature")
                if isinstance(temps,dict):
                    out["temperaturas"]={k:{field:float(v[field]) for field in ("actual","target") if type(v.get(field)) in (int,float) and abs(v[field])<1000} for k,v in temps.items() if k in ("tool0","bed") and isinstance(v,dict)}
            if js==200 and isinstance(job,dict):
                prog=job.get("progress")
                value=prog.get("completion") if isinstance(prog,dict) else None
                if type(value) in (int,float) and 0<=value<=100:out["progresso_reportado"]=float(value)
                out["estado_job"]=_text(job.get("state"))
            out["detalhes_parciais"]=ps!=200 or js!=200
        return out
    def inventory(self,*,fresh=False,detailed=False):
        with self.lock:
            if not fresh and not detailed and self.cached is not None and self.clock()-self.cache_at<3:
                return dict(self.cached)
            result=self._read(detailed)
            if not detailed:self.cached=dict(result);self.cache_at=self.clock()
            return result
    def guard_direct(self,port,data):
        # Fresh independent check just before an authorized serial open; never a COM probe.
        s=self.inventory(fresh=True)
        if not s["servico_local"]:return s
        if s["propriedade_comprovada"] and s["porta"]==port.upper():
            raise ValueError("OctoPrint está usando "+port.upper()+". Não abra a mesma COM em dois programas. Acompanhe pelo OctoPrint local; não desconectamos nem interrompemos sua impressão.")
        if s["conflito_potencial"] and not (s["propriedade_comprovada"] and s["porta"]!=port.upper()):
            if data.get("usb_exclusivo_confirmado") is not True:
                raise ValueError("Há um host local e a disponibilidade de "+port.upper()+" é incerta. Confirme no OctoPrint que a porta não está em uso antes de tentar USB direto.")
        return s
