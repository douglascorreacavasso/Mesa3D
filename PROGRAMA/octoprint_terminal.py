"""Research-only, fake-transport contract for OctoPrint correlated terminal reads.

No HTTP/WebSocket implementation, no socket, no connection to a printer, no
runtime route. Integrator must prove the authenticated push stream and live
snapshot contract before use. A REST 204 only means enqueue accepted.
"""
import re
import secrets
import time
from serial_response import Response,thermal,payload,QUERY
from serial_win import is_ack,is_failure,valid_ack

ALLOWED=frozenset(("M115","M114","M119","M211","M503","M105"))
MARKER=re.compile(r"^\s*(>>>|<<<|Send:|Recv:)\s*(.*?)\s*$",re.I)
NUMBERED=re.compile(r"^N\d+\s+(.*?)\s*\*\d+$",re.I)
PIN_KEYS=("host_instance","stream_id","porta","baud","perfil","connection_epoch")

def _marker(line):
    m=MARKER.fullmatch(str(line))
    if not m:return None,None
    outgoing=m[1].lower() in (">>>","send:")
    content=m[2]
    if outgoing:
        numbered=NUMBERED.fullmatch(content)
        if numbered:content=numbered[1]
    return outgoing,content.strip()

class CorrelationError(RuntimeError):pass

class TerminalSession:
    """Injected transport methods snapshot(), drain_live(), enqueue_read(cmd), next_live(timeout).

    snapshot is a normalized adapter contract, not claimed OctoPrint native keys.
    Only explicit user authorization and idle authenticated live connection accepted.
    """
    def __init__(self,transport,*,autorizado,controle_exclusivo,clock=time.monotonic):
        self.transport=transport;self.clock=clock;self.quarantined=False;self.session_id=secrets.token_hex(20)
        if autorizado is not True or controle_exclusivo is not True:raise ValueError("Confirme controle exclusivo, conexão ociosa e leitura.")
        s=self._validate(transport.snapshot())
        self.pins={k:s[k] for k in PIN_KEYS}
        self.background=False
    @staticmethod
    def _validate(s):
        if not isinstance(s,dict) or not all(s.get(k) not in (None,"",False) for k in PIN_KEYS):
            raise CorrelationError("Conexão/instância/socket sem identificação suficiente.")
        if s.get("autenticado") is not True or s.get("historico_drenado") is not True or s.get("operacional") is not True or s.get("ociosa") is not True:
            raise CorrelationError("Socket autenticado, histórico descartado e máquina ociosa são obrigatórios.")
        return s
    def _same(self,s):
        self._validate(s)
        if any(s[k]!=v for k,v in self.pins.items()):raise CorrelationError("Host/socket/COM/perfil mudou: nova sessão de calibração necessária.")
    def _event(self,event):
        if not isinstance(event,dict) or event.get("stream_id")!=self.pins["stream_id"]:
            raise CorrelationError("Stream de terminal não corresponde à sessão.")
        if event.get("type") in ("reauthRequired","disconnect","history","connected","closed"):
            raise CorrelationError("Descontinuidade do socket/histórico inesperado; não correlacionar.")
        if event.get("type")!="current":return []
        logs=event.get("logs")
        if not isinstance(logs,list) or any(not isinstance(x,str) for x in logs):
            raise CorrelationError("Mensagens de terminal ausentes/malformadas.")
        if event.get("operacional") is not True or event.get("ociosa") is not True:raise CorrelationError("Máquina não permanece ociosa.")
        return logs
    def _background(self,line):
        "Only a complete automatic M105 poll can be recognized and ignored."
        outgoing,body=_marker(line)
        if outgoing is None:return
        if outgoing:
            if body.upper()!="M105" or self.background:raise CorrelationError("Outro comando apareceu fora da solicitação de leitura.")
            self.background=True;return
        if thermal(body):
            if self.background and is_ack(body):self.background=False
            return
        if is_ack(body) or is_failure(body) or any(payload(q,body) for q in QUERY if q!="M105"):
            raise CorrelationError("Resposta atrasada/ambígua fora da solicitação; reconexão do adapter necessária.")
    def query(self,command,timeout=5):
        if self.quarantined:raise CorrelationError("Sessão em quarentena: não repetir comando.")
        if command not in ALLOWED or not isinstance(timeout,(int,float)) or not 0<timeout<=30:
            raise ValueError("Apenas consulta exata de leitura e timeout limitado.")
        try:
            self._same(self.transport.snapshot())
            for event in self.transport.drain_live():
                for line in self._event(event):self._background(line)
            if self.background:
                # Allow an already-observed automatic temperature poll to finish, never enqueue over it.
                settle=self.clock()+min(1.5,timeout)
                while self.background and self.clock()<settle:
                    event=self.transport.next_live(max(0,settle-self.clock()))
                    if event is None:break
                    for line in self._event(event):self._background(line)
                if self.background:raise CorrelationError("Consulta automática anterior ainda sem retorno correlato.")
            deadline=self.clock()+timeout
            # The adapter must arm the already-authenticated live stream BEFORE enqueue.
            # Any exception/uncertain result after this point quarantines the session.
            status=self.transport.enqueue_read(command)
            if status!=204:raise CorrelationError("Servidor não confirmou a fila REST (204).")
            response=Response(command);sent=False
            while self.clock()<deadline:
                event=self.transport.next_live(max(0,deadline-self.clock()))
                if event is None:break
                for line in self._event(event):
                    direction,body=_marker(line)
                    if direction is None:continue
                    if response.done:
                        self._background(line);continue
                    if not sent:
                        if direction and body.upper()==command and not self.background:
                            sent=True;continue
                        self._background(line);continue
                    if direction:
                        raise CorrelationError("Comando paralelo ou repetido antes do ACK; correlação impossível.")
                    response.feed(body)
                    if response.failed:raise CorrelationError("Firmware declarou falha.")
                if response.done:
                    if not sent or not valid_ack(response.lines):raise CorrelationError("ACK correlato inválido.")
                    self._same(self.transport.snapshot())
                    return {"sessao_host":self.session_id,"comando":command,"linhas":list(response.lines),"enfileirado_rest":True,"envio_observado":True,"ack_correlato":True,
                            "prova_movimento_fisico":False,"prova_identidade_exclusiva":False}
            raise CorrelationError("Timeout de terminal: faltou envio observado, payload ou ACK correlato.")
        except Exception:
            self.quarantined=True
            raise
