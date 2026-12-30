"""Candidate-only authenticated OctoPrint loopback transport. No serial handle.
Fixed endpoint; production uses only the explicitly supplied Mesa3D app key.
No reconnect, redirect, arbitrary command, or firmware configuration API.
"""
import hashlib,http.client,json,os,re,secrets,time
from urllib.parse import quote
from collections import deque
from octoprint_terminal import TerminalSession,CorrelationError,ALLOWED
from octoprint_local import ENV_KEY
from printer_setup import checked_dimensions
from impressoras import ler_m115
from post_flash import temperature

HOST="127.0.0.1"
PORT=5000
MAX_FILE=8*1024*1024
NAME=re.compile(r"mesa3d-moldura-[a-f0-9]{40}-[a-f0-9]{12}\.gcode\Z")
PORT_NAME=re.compile(r"COM[1-9][0-9]*\Z",re.I)
PROFILE=re.compile(r"[A-Za-z0-9_.-]{1,80}\Z")
CONNECTION_EVENTS={"Connecting","Connected","Disconnecting","Disconnected","Error"}
BUSY_FLAGS=("printing","paused","pausing","cancelling","error","closedOrError","finishing")
def _idle(flags):
    return isinstance(flags,dict) and flags.get("operational") is True and flags.get("ready") is True and not any(flags.get(k) is True for k in BUSY_FLAGS)
def _safe_key(key):
    if not isinstance(key,str) or not 8<=len(key)<=256 or not key.isascii() or any(ord(c)<33 or ord(c)>=127 for c in key):
        raise ValueError("Configure credencial específica da Mesa3D para OctoPrint local.")
    return key

class LocalREST:
    def __init__(self,key,*,port=PORT):
        self.key=_safe_key(key);self.port=port
    def _request(self,method,path,*,body=None,content_type=None,max_bytes=131072):
        # Callers construct fixed API paths or validated alphanumeric path components.
        if not path.startswith("/") or path.startswith("//") or any(c in path for c in ("\r","\n","\\","?","#")):raise ValueError("Caminho local inválido.")
        conn=http.client.HTTPConnection(HOST,self.port,timeout=4)
        try:
            h={"X-Api-Key":self.key,"Accept":"application/json","Cache-Control":"no-cache","User-Agent":"Mesa3D-OctoPrint-candidate/1"}
            if content_type:h["Content-Type"]=content_type
            conn.request(method,path,body=body,headers=h)
            r=conn.getresponse();data=r.read(max_bytes+1)
            if len(data)>max_bytes:raise CorrelationError("Resposta local excedeu limite.")
            if 300<=r.status<400:raise CorrelationError("Redirecionamento OctoPrint recusado.")
            return r.status,data
        except (OSError,http.client.HTTPException) as e:raise CorrelationError("Falha de comunicação com OctoPrint local; resultado não confirmado.") from None
        finally:conn.close()
    def json(self,method,path,obj=None,expected=200):
        status,data=self._request(method,path,body=json.dumps(obj).encode() if obj is not None else None,content_type="application/json" if obj is not None else None)
        if status!=expected:raise CorrelationError("OctoPrint retornou HTTP "+str(status)+"; ação não confirmada.")
        if expected==204:return None
        try:
            value=json.loads(data)
            if not isinstance(value,dict):raise ValueError()
            return value
        except (ValueError,UnicodeError):raise CorrelationError("Resposta JSON OctoPrint inválida.") from None
    def version(self):return self.json("GET","/api/version")
    def login(self):return self.json("POST","/api/login",{"passive":True})
    def connection(self):return self.json("GET","/api/connection")
    def printer(self):return self.json("GET","/api/printer")
    def job(self):return self.json("GET","/api/job")
    def profile(self,p):
        if not isinstance(p,str) or not PROFILE.fullmatch(p):raise ValueError("Perfil de host inválido.")
        return self.json("GET","/api/printerprofiles/"+quote(p,safe=""))
    def enqueue_read(self,cmd):
        if cmd not in ALLOWED:raise ValueError("Somente consulta exata autorizada.")
        self.json("POST","/api/printer/command",{"command":cmd},204)
        return 204
    def upload(self,name,content,digest):
        if not NAME.fullmatch(name) or not isinstance(content,bytes) or len(content)>MAX_FILE or hashlib.sha256(content).hexdigest()!=digest:
            raise ValueError("Arquivo/recibo inválido.")
        # Unique receipt-derived name, no automatic selection or printing.
        check,_=self._request("GET","/api/files/local/"+name)
        if check!=404:raise CorrelationError("Nome de recibo já existe ou disponibilidade desconhecida; não sobrescreva.")
        b=secrets.token_hex(16)
        fields=[(b"select",b"false"),(b"print",b"false")]
        data=b"".join(b"--"+b.encode()+b"\r\nContent-Disposition: form-data; name=\""+k+b"\"\r\n\r\n"+v+b"\r\n" for k,v in fields)
        data+=b"--"+b.encode()+b"\r\nContent-Disposition: form-data; name=\"file\"; filename=\""+name.encode()+b"\"\r\nContent-Type: application/octet-stream\r\n\r\n"+content+b"\r\n--"+b.encode()+b"--\r\n"
        status,body=self._request("POST","/api/files/local",body=data,content_type="multipart/form-data; boundary="+b)
        if status not in (200,201):raise CorrelationError("Upload não confirmado; não inicie impressão.")
        try:entry=json.loads(body)["files"]["local"]
        except (ValueError,KeyError,TypeError):raise CorrelationError("Upload sem recibo de arquivo local.") from None
        if not isinstance(entry,dict) or entry.get("origin")!="local" or entry.get("path",entry.get("name"))!=name:raise CorrelationError("Arquivo recebido pelo host diverge do planejado.")
        self.verify_file(name,digest)
    def verify_file(self,name,digest):
        if not NAME.fullmatch(name):raise ValueError("Nome de recibo inválido.")
        status,received=self._request("GET","/downloads/files/local/"+name,max_bytes=MAX_FILE)
        if status!=200 or hashlib.sha256(received).hexdigest()!=digest:raise CorrelationError("Hash do arquivo relido divergiu; impressão bloqueada.")
    def select_start(self,name,digest):
        # Combined selection/start of specified file, avoiding selection race.
        self.verify_file(name,digest)
        self.json("POST","/api/files/local/"+name,{"command":"select","print":True},204)
    def cancel_job(self,name):
        if not NAME.fullmatch(name):raise ValueError("Nome de recibo inválido.")
        job=self.job();file=(job.get("job") or {}).get("file") or {}
        if file.get("path")!=name or file.get("origin")!="local" or job.get("state") not in ("Printing","Paused","Pausing","Cancelling"):
            raise CorrelationError("O trabalho ativo não é o recibo Mesa3D; nada foi cancelado.")
        self.json("POST","/api/job",{"command":"cancel"},204)

class TerminalTransport:
    def __init__(self,rest,*,ws_port=None,ws_factory=None):
        self.rest=rest;self.ws_port=rest.port if ws_port is None else ws_port;self.ws_factory=ws_factory
        self.ws=None;self.framed=None;self.pending=deque();self.history=False;self.auth=False;self.invalid=False
        self.stream_id=secrets.token_hex(20);self.epoch=secrets.token_hex(20);self.host_instance=""
        self.profile_digest=None
    def close(self):
        self.invalid=True
        if self.ws:
            try:self.ws.close()
            except Exception:pass
        self.ws=None
    def _connect_ws(self):
        if self.ws_factory is None:
            import websocket
            self.ws_factory=websocket.create_connection
        # OctoPrint/SockJS raw websocket endpoint, framed transport fallback only before authentication.
        last=None
        for path in ("/sockjs/websocket","/sockjs/000/"+secrets.token_hex(8)+"/websocket"):
            try:
                self.ws=self.ws_factory("ws://127.0.0.1:"+str(self.ws_port)+path,timeout=4,http_no_proxy=["localhost","127.0.0.1"],redirect_limit=0,origin="http://127.0.0.1:"+str(self.ws_port))
                return
            except Exception as exc:last=exc
        raise CorrelationError("Não foi possível abrir Socket OctoPrint local.") from None
    def _messages(self,timeout):
        import websocket
        if self.invalid or not self.ws:raise CorrelationError("Sessão OctoPrint encerrada.")
        self.ws.settimeout(max(.01,timeout))
        try:raw=self.ws.recv()
        except (websocket.WebSocketTimeoutException,TimeoutError):return []
        except Exception:self.close();raise CorrelationError("Socket OctoPrint interrompido.") from None
        if not isinstance(raw,str) or not raw or len(raw)>262144:self.close();raise CorrelationError("Frame socket vazio, binário ou excessivo.")
        try:
            if raw=="o":self.framed=True;return []
            if raw=="h":return []
            if raw.startswith("c"):self.close();raise CorrelationError("SockJS fechou a sessão.")
            if raw.startswith("a["):
                self.framed=True;items=json.loads(raw[1:]);values=[json.loads(x) if isinstance(x,str) else x for x in items]
            else:
                self.framed=False if self.framed is None else self.framed
                values=[json.loads(raw)]
            if any(not isinstance(v,dict) for v in values):raise ValueError()
            return values
        except (ValueError,TypeError):self.close();raise CorrelationError("Frame OctoPrint inválido.") from None
    def _send(self,data):
        wire=json.dumps(data,separators=(",",":"))
        self.ws.send(json.dumps([wire]) if self.framed else wire)
    def attach(self):
        version=self.rest.version()
        if not str(version.get("text","")).startswith("OctoPrint "):raise CorrelationError("Host não identificado como OctoPrint.")
        login=self.rest.login()
        user,token=login.get("name"),login.get("session")
        if not isinstance(user,str) or not user or ":" in user or not isinstance(token,str) or not token:raise CorrelationError("Autenticação passiva não retornou sessão válida.")
        self._connect_ws()
        try:
            deadline=time.monotonic()+8
            connected=False
            while time.monotonic()<deadline and not connected:
                for msg in self._messages(min(1,deadline-time.monotonic())):
                    if isinstance(msg.get("connected"),dict):
                        d=msg["connected"]
                        if d.get("version")!=version.get("server") or not d.get("plugin_hash") or not d.get("config_hash"):raise CorrelationError("Instância socket/REST não corresponde.")
                        self.host_instance=hashlib.sha256(json.dumps([d["version"],d["plugin_hash"],d["config_hash"],self.stream_id]).encode()).hexdigest()
                        connected=True
            if not connected:raise CorrelationError("Socket não confirmou instância.")
            self._send({"subscribe":{"state":{"logs":True,"messages":False},"events":True,"plugins":False}})
            self._send({"auth":user+":"+token});del token
            deadline=time.monotonic()+8
            while time.monotonic()<deadline and not self.history:
                for msg in self._messages(min(1,deadline-time.monotonic())):
                    if "reauthRequired" in msg:raise CorrelationError("Socket exige nova autenticação.")
                    if isinstance(msg.get("history"),dict):
                        flags=(msg["history"].get("state") or {}).get("flags")
                        if not _idle(flags):raise CorrelationError("Histórico autenticado não informa máquina ociosa.")
                        self.history=self.auth=True
                    elif self.history:
                        self.pending.append(msg)
            if not self.history:raise CorrelationError("Histórico autenticado do terminal não recebido.")
            snap=self.snapshot()
            prof=self.rest.profile(snap["perfil"])
            self.profile_digest=hashlib.sha256(json.dumps(prof,sort_keys=True,separators=(",",":")).encode()).hexdigest()
            return snap,prof
        except Exception:self.close();raise
    def snapshot(self):
        if self.invalid or not self.auth or not self.ws:raise CorrelationError("Sessão OctoPrint inválida.")
        conn=self.rest.connection().get("current") or {};printer=self.rest.printer();flags=(printer.get("state") or {}).get("flags")
        prof=conn.get("printerProfile");port=conn.get("port");baud=conn.get("baudrate")
        if not isinstance(port,str) or not PORT_NAME.fullmatch(port) or type(baud) is not int or baud<=0 or not isinstance(prof,str) or not PROFILE.fullmatch(prof):raise CorrelationError("Porta/baud/perfil físico do OctoPrint não confirmado.")
        if self.profile_digest:
            now=hashlib.sha256(json.dumps(self.rest.profile(prof),sort_keys=True,separators=(",",":")).encode()).hexdigest()
            if now!=self.profile_digest:self.close();raise CorrelationError("Perfil OctoPrint foi alterado; nova calibração necessária.")
        return {"host_instance":self.host_instance,"stream_id":self.stream_id,"porta":port.upper(),"baud":baud,"perfil":prof,"connection_epoch":self.epoch,
                "autenticado":self.auth,"historico_drenado":self.history,"operacional":isinstance(flags,dict) and flags.get("operational") is True,
                "ociosa":conn.get("state")=="Operational" and _idle(flags),"temperaturas":printer.get("temperature") or {}}
    def _normalize(self,msg):
        if "connected" in msg or "history" in msg or "reauthRequired" in msg:self.close();raise CorrelationError("Descontinuidade do socket; nova sessão necessária.")
        ev=msg.get("event")
        if isinstance(ev,dict) and (ev.get("type") in CONNECTION_EVENTS or (ev.get("type")=="PrinterStateChanged" and str((ev.get("payload") or {}).get("state_id","")).upper()!="OPERATIONAL")):
            self.close();raise CorrelationError("Evento de conexão/estado OctoPrint alterou a sessão.")
        current=msg.get("current")
        if not isinstance(current,dict):return None
        flags=(current.get("state") or {}).get("flags")
        return {"stream_id":self.stream_id,"type":"current","operacional":isinstance(flags,dict) and flags.get("operational") is True,"ociosa":_idle(flags),"logs":current.get("logs",[])}
    def _next(self,timeout):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            if not self.pending:self.pending.extend(self._messages(max(.01,deadline-time.monotonic())))
            while self.pending:
                event=self._normalize(self.pending.popleft())
                if event is not None:return event
        return None
    def drain_live(self):
        out=[]
        for _ in range(80):
            event=self._next(.03)
            if event is None:return out
            out.append(event)
        raise CorrelationError("Terminal congestionado; não enfileire nova consulta.")
    def enqueue_read(self,c):return self.rest.enqueue_read(c)
    def next_live(self,timeout):return self._next(timeout)

class OctoConnection:
    """Minimal connection facade of a separate post-flash survey; no SW.Porta."""
    def __init__(self,transport,mesa,*,autorizado,controle_exclusivo):
        if autorizado is not True or controle_exclusivo is not True:raise ValueError("Confirme exclusividade operacional e autorização de leitura.")
        self.transport=transport;self.porta=object();self.trab=None;self._frame_usb_stop_pending=False
        try:
            snap,profile=transport.attach()
            dimensions=checked_dimensions(mesa)
            v=profile.get("volume") or {}
            if checked_dimensions([v.get("width"),v.get("depth"),v.get("height")])!=dimensions:
                raise ValueError("Perfil Mesa3D e volume declarado pelo OctoPrint divergem; ajuste manualmente o perfil correto.")
            self.info={"porta":snap["porta"],"baud":snap["baud"],"mesa_configurada":list(dimensions),"transporte":"octoprint","perfil_octoprint":snap["perfil"]}
            self.terminal=TerminalSession(transport,autorizado=autorizado,controle_exclusivo=controle_exclusivo)
            identity=self.comando("M115",8,expected_port=self.porta);self.info.update(ler_m115(identity))
            if self.info.get("firmware")!="Marlin" or self.info.get("m115_ack") is not True or self.info.get("firmware_conflito") is not False:raise CorrelationError("Firmware não homologado para este candidato.")
        except Exception:transport.close();self.porta=None;raise
    def close(self):self.transport.close();self.porta=None
    def situacao(self):
        try:s=self.transport.snapshot();self.terminal._same(s)
        except Exception:return {"conectado":False,"imprimindo":False,"info":self.info}
        return {"conectado":bool(self.porta),"imprimindo":not s["ociosa"],"info":self.info}
    def comando(self,c,timeout,*,expected_port=None):
        if expected_port is not self.porta or not self.porta:raise CorrelationError("Sessão de host alterada.")
        result=self.terminal.query(c,timeout);rows=result["linhas"]
        if c=="M105":
            # OctoPrint background poll can report temperature independently: cross-check actual & target.
            t=temperature(rows);p=self.transport.snapshot()["temperaturas"]
            for k,a,b in (("tool0","bico","alvo_bico"),("bed","mesa","alvo_mesa")):
                x=p.get(k) or {}
                if type(x.get("actual")) not in (int,float) or type(x.get("target")) not in (int,float) or abs(x["actual"]-t[a])>5 or abs(x["target"]-t[b])>.1:
                    self.terminal.quarantined=True
                    raise CorrelationError("Temperaturas do terminal e estado OctoPrint não coincidem.")
        return rows
