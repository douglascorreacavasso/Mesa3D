"""Dedicated host receipt and separate physical survey for experimental OctoPrint mode."""
import os,time,threading
from frame_usb import FrameUSB
from post_flash import PostFlashSurvey
from primeira_camada import generate
from octoprint_transport import LocalREST,TerminalTransport,OctoConnection,CorrelationError
from octoprint_local import ENV_KEY
EXPERIMENTAL="MESA3D_OCTOPRINT_EXPERIMENTAL"
ACTIVE=("Printing","Paused","Pausing","Cancelling","Starting","Finishing")

class FrameOcto(FrameUSB):
    def register(self,conn,data,result):
        if conn.info.get("transporte")!="octoprint" or not conn.porta:raise ValueError("Sessão OctoPrint própria obrigatória.")
        super().register(conn,data,result)
        self.receipt.update(transporte="octoprint",sessao_host=conn.terminal.session_id)
        return self.public()
    def validate_ready(self,conn,r):
        if r.get("transporte")!="octoprint" or r.get("sessao_host")!=conn.terminal.session_id:
            raise ValueError("Recibo de outro host ou sessão. Calibre novamente.")
        return super().validate_ready(conn,r)
    def dispatch(self,conn,data):
        r=self.validate_dispatch(conn,data)
        filename="mesa3d-moldura-"+r["id"]+"-"+r["sha256"][:12]+".gcode"
        r.update(estado="uploadando",arquivo_host=filename,upload_verificado=False)
        rest=conn.transport.rest
        try:
            rest.upload(filename,r["texto"].encode(),r["sha256"])
            r["upload_verificado"]=True
            # Full revalidation AGAIN after upload, before possible physical action.
            if self.clock()-r["criado"]>600:raise ValueError("Recibo expirou entre upload e início.")
            self.validate_ready(conn,r)
            if conn.terminal.quarantined:raise CorrelationError("Sessão em quarentena.")
            r["estado"]="inicio_solicitado"
            r["inicio_unix"]=self.clock()
            rest.select_start(filename,r["sha256"])
            r["inicio_rest_aceito"]=True
        except Exception:
            r["estado"]="inicio_desconhecido" if r["estado"]=="inicio_solicitado" else "interrompida"
            raise
        return self.status(conn)
    def status(self,conn):
        out=self.public();r=self.receipt
        if not r or r["estado"] in ("preparado","interrompida","uploadando"):return out
        if not conn or conn.porta is not r["port"]:return {**out,"estado":"conexao_alterada","aviso":"Sessão mudou; verifique o OctoPrint e o painel físico."}
        try:job=conn.transport.rest.job()
        except Exception:return {**out,"estado":"inicio_desconhecido","aviso":"Estado desconhecido; não repita. Verifique o OctoPrint e o painel físico."}
        file=(job.get("job") or {}).get("file") or {}
        matched=file.get("path")==r.get("arquivo_host") and file.get("origin")=="local"
        state=job.get("state");progress=(job.get("progress") or {}).get("completion")
        progress=progress if type(progress) in (int,float) and 0<=progress<=100 else None
        if matched and state in ACTIVE:label="parada_solicitada" if r["estado"]=="parada_solicitada" else "enviando"
        elif matched and state=="Operational" and progress==100:label="host_reportou_conclusao"
        elif self.clock()-r.get("inicio_unix",0)<12 and r["estado"]=="inicio_solicitado":label="inicio_solicitado"
        else:label="inicio_desconhecido" if r["estado"]=="inicio_desconhecido" else "interrompida"
        return {**out,"estado":label,"estado_host":state,"progresso_reportado":progress if matched else None,"job_vinculado":matched,
                "movimento_fisico_comprovado":False,"barreira_firmware_ack":False,
                "aviso":"Estado/progresso reportado pelo OctoPrint; não prova deposição ou conclusão física."}
    def stop(self,conn,data):
        if not isinstance(data,dict) or set(data)!={"recibo_id","sha256","confirmado"} or data.get("confirmado") is not True:raise ValueError("Confirme a parada do trabalho vinculado.")
        r=self._receipt(data)
        if not conn or conn.porta is not r["port"] or self.status(conn).get("estado")!="enviando":
            raise ValueError("Trabalho OctoPrint não confirmado como ativo deste recibo; nada será cancelado.")
        r["estado"]="parada_solicitada"
        try:conn.transport.rest.cancel_job(r["arquivo_host"])
        except Exception:r["estado"]="inicio_desconhecido";raise
        return self.status(conn)

class OctoCandidate:
    def __init__(self,transport_factory=None,*,enabled=None,clock=time.time,directory=None):
        self.factory=transport_factory or (lambda:TerminalTransport(LocalREST(os.environ.get(ENV_KEY,""))))
        self.enabled=enabled or (lambda:os.environ.get(EXPERIMENTAL)=="1")
        self.clock=clock;self.directory=directory;self.conn=None;self.survey=PostFlashSurvey(directory);self.frame=FrameOcto(self.survey,clock=clock)
        self.lock=threading.RLock()
    def _enabled(self):
        if not self.enabled():raise ValueError("Integração experimental OctoPrint não habilitada; acompanhamento somente leitura continua disponível.")
    def _conn(self):
        self._enabled()
        if not self.conn or not self.conn.porta:raise ValueError("Inicie uma sessão própria OctoPrint antes da calibração.")
        return self.conn
    def engaged(self):return bool(self.conn and self.conn.porta)
    def attach(self,d):
        self._enabled()
        if set(d)!={"confirmado","controle_exclusivo","mesa"} or d.get("confirmado") is not True or d.get("controle_exclusivo") is not True:raise ValueError("Confirme perfil, máquina ociosa e exclusividade operacional.")
        with self.lock:
            if self.conn and self.conn.porta:
                if self.frame.status(self.conn).get("estado") in ("enviando","inicio_solicitado","inicio_desconhecido","parada_solicitada","uploadando"):raise ValueError("Há trabalho deste recibo ativo ou incerto; confira o host.")
                self.conn.close()
            self.conn=None
            self.survey=PostFlashSurvey(self.directory);self.frame=FrameOcto(self.survey,clock=self.clock)
            self.conn=OctoConnection(self.factory(),d["mesa"],autorizado=True,controle_exclusivo=True)
            return {"conectado":True,"transporte":"octoprint","info":dict(self.conn.info),"sessao_host":self.conn.terminal.session_id}
    def release(self,d):
        self._enabled()
        if d.get("confirmado") is not True:raise ValueError("Confirme encerrar somente a sessão Mesa3D, sem desconectar OctoPrint.")
        with self.lock:
            if self.conn:
                status=self.frame.status(self.conn).get("estado")
                if status in ("enviando","inicio_solicitado","parada_solicitada","uploadando"):raise ValueError("Trabalho ativo/incerto; confira OctoPrint antes de liberar.")
                if status=="inicio_desconhecido":
                    if d.get("sem_trabalho_confirmado") is not True or self.conn.transport.rest.job().get("state")!="Operational" or not self.conn.transport.snapshot().get("ociosa"):
                        raise ValueError("Confirme fisicamente a ausência de trabalho e o estado ocioso antes de liberar.")
            if self.conn:self.conn.close()
            self.conn=None;self.survey=PostFlashSurvey(self.directory);self.frame=FrameOcto(self.survey,clock=self.clock)
            return {"conectado":False}
    def survey_status(self):
        with self.lock:
            if not self.enabled() or not self.engaged():return {"estado":"sem_sessao","habilitado":bool(self.enabled())}
            return {**self.survey.action(self._conn(),{"acao":"status"}),"habilitado":True,"transporte":"octoprint"}
    def survey_action(self,d):
        with self.lock:return self.survey.action(self._conn(),d)
    def generate(self,d):
        with self.lock:
            conn=self._conn()
            if self.frame.status(conn).get("estado") in ("enviando","inicio_solicitado","inicio_desconhecido","parada_solicitada","uploadando"):raise ValueError("Resolva o estado do recibo anterior antes de gerar outro.")
            center=self.survey.generation_center(conn,d)
            result=generate({**d,"centro_confirmado_mm":center,"area_confirmada_mm":self.survey.public()["area_logica_mm"]})
            result["recibo_octoprint"]=self.frame.register(conn,d,result)
            return result
    def send(self,d):
        with self.lock:return self.frame.dispatch(self._conn(),d)
    def status(self):
        with self.lock:return self.frame.status(self.conn)
    def stop(self,d):
        with self.lock:return self.frame.stop(self._conn(),d)
