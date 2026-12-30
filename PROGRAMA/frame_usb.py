"""Dedicated single-use USB receipt for a generated post-flash frame.
Never accepts user G-code and never starts automatically. Host ACK is not physical proof.
"""
import hashlib, math, secrets, threading, time
from printer_setup import checked_dimensions, reported_xyz
from post_flash import idle,endstops
import gcode_preflight

# All flags are explicit booleans; no inferred confirmations.
FLAGS=("confirmado","fluxo_confirmado","nivelamento_confirmado","home_folga_confirmados","perfil_cartesiano_confirmado","parada_fisica_acessivel")
class FrameUSB:
    def __init__(self,survey,clock=time.time,spawn=None):
        self.survey=survey;self.clock=clock;self.receipt=None
        self.spawn=spawn or (lambda fn:threading.Thread(target=fn,daemon=True).start())
    def register(self,conn,data,result):
        # Called only by the trusted generation endpoint.
        if getattr(conn,"_frame_usb_stop_pending",False):raise ValueError("Aguarde a conclusão da parada anterior.")
        state=self.survey.public()
        if state.get("estado")!="validada":raise ValueError("Perfil pós-flash não validado.")
        if not isinstance(result.get("texto_gcode"),str) or not result.get("preflight",{}).get("aprovado_estatico"):raise ValueError("Candidato sem pré-checagem.")
        digest=hashlib.sha256(result["texto_gcode"].encode()).hexdigest()
        if digest!=result.get("sha256"):raise ValueError("Hash do candidato divergente.")
        commands=[x.split(";",1)[0].strip() for x in result["texto_gcode"].splitlines()]
        if next((x for x in reversed(commands) if x),"")!="M400":raise ValueError("Recibo dedicado exige barreira final do planejador.")
        self.receipt={"id":secrets.token_hex(20),"sha256":digest,"texto":result["texto_gcode"],"nome":result["nome"],
                      "material":result["material"],"mesa":list(data["mesa"]),"calibracao_id":state["id"],"calibracao_rev":state["rev"],
                      "port":conn.porta,"porta":state["porta"],"baud":state["baud"],"estado":"preparado","criado":self.clock()}
        return self.public()
    def public(self):
        if not self.receipt:return {"estado":"sem_recibo"}
        return {k:v for k,v in self.receipt.items() if k not in ("texto","port")}
    def _receipt(self,data,prepared=False):
        r=self.receipt
        if not r or data.get("recibo_id")!=r["id"] or data.get("sha256")!=r["sha256"]:raise ValueError("Recibo ou hash inválido.")
        if prepared and (r["estado"]!="preparado" or self.clock()-r["criado"]>600):raise ValueError("Recibo expirado ou já utilizado; gere novamente.")
        return r
    def validate_dispatch(self,conn,data):
        if not isinstance(data,dict) or set(data)!={"recibo_id","sha256",*FLAGS} or any(data.get(k) is not True for k in FLAGS):
            raise ValueError("Confirmações explícitas de fluxo, plano/Z, home/folga, perfil e parada física são obrigatórias.")
        r=self._receipt(data,True)
        self.validate_ready(conn,r)
        return r
    def validate_ready(self,conn,r):
        info=idle(conn)
        if conn.porta is not r["port"] or info.get("porta")!=r["porta"] or info.get("baud")!=r["baud"]:raise ValueError("Conexão mudou; gere novo candidato.")
        if info.get("firmware")!="Marlin" or info.get("m115_ack") is not True or info.get("firmware_conflito") is not False:
            raise ValueError("Envio dedicado exige Marlin declarado sem conflito e conexão física.")
        if checked_dimensions(info.get("mesa_configurada"))!=checked_dimensions(r["mesa"]):raise ValueError("Perfil da conexão difere do candidato.")
        self.survey.generation_center(conn,{"calibracao_id":r["calibracao_id"],"calibracao_rev":r["calibracao_rev"],
                                             "revalidar_leitura":True,"mesa":r["mesa"]})
        state=self.survey.public()
        thermal=state.get("temperatura_revalidada",{})
        if thermal.get("bico",999)>45 or thermal.get("mesa",999)>45:
            raise ValueError("Arranque frio: espere bico e mesa esfriarem até 45 °C, alvos zerados. Não houve aquecimento por esta ação.")
        if not state["configuracao"].get("protecao_termica_declarada"):raise ValueError("M115 não declara proteção térmica inequívoca. Não envie.")
        pos=reported_xyz(self.survey.read(conn,"M114"));stops=endstops(self.survey.read(conn,"M119"))
        low=state["configuracao"]["limites_logicos"]["min"];high=state["configuracao"]["limites_logicos"]["max"]
        inconsistent=any(v=="triggered" and abs(pos["XYZ".index(k[0])]-(low if k.endswith("_min") else high)["XYZ".index(k[0])])>1
                         for k,v in stops.items())
        if pos[2]<5 or any(not lo<=v<=hi for v,lo,hi in zip(pos,low,high)) or stops.get("Z_min")=="triggered" or inconsistent:
            raise ValueError("Posição lógica ou fim de curso incompatível com folga. Verifique pelo painel; O M114 não prova folga física.")
        text=r["texto"]
        if hashlib.sha256(text.encode()).hexdigest()!=r["sha256"]:raise ValueError("Conteúdo do recibo mudou.")
        audit=gcode_preflight.audit(text,r["mesa"])
        if not audit.get("aprovado_estatico") or not audit.get("depositos"):raise ValueError("Pré-checagem atual rejeitou o arquivo.")
        return text
    def dispatch(self,conn,data):
        r=self.validate_dispatch(conn,data);text=r["texto"]
        # Consume before dispatch; any failure requires a new explicit candidate.
        r["estado"]="utilizado"
        conn.imprimir(text,r["nome"],teste={"modelo":"moldura_pos_flash","perfil":{"altura_camada":.2},"moldura_pos_flash":True,"recibo_id":r["id"]})
        return self.status(conn)
    def status(self,conn):
        out=self.public()
        r=self.receipt
        if not r or r["estado"] not in ("utilizado","parada_solicitada"):return out
        s=conn.situacao();job=s.get("teste_guiado") or {}
        if conn.porta is not r["port"] or job.get("recibo_id")!=r["id"]:
            return {**out,"estado":"conexao_alterada","aviso":"Estado físico desconhecido. Confira painel e desligue fisicamente se houver risco."}
        active=bool(s.get("imprimindo") or getattr(conn,"_frame_usb_stop_pending",False) or (getattr(conn,"trab",None) and conn.trab.is_alive()))
        done=not active and s.get("total",0)>0 and s.get("linha",0)==s.get("total",-1) and not s.get("erro_envio") and r["estado"]!="parada_solicitada"
        return {**out,"estado":"enviando" if active and r["estado"]=="utilizado" else "parada_solicitada" if active else "transmissao_concluida" if done else "interrompida",
                "linhas_ack":s.get("linha",0),"linhas_total":s.get("total",0),"erro":s.get("erro_envio",""),"termico":s.get("cancelamento_termico"),
                "barreira_firmware_ack":done,"movimento_fisico_comprovado":False,"aviso":"ACK/linhas enviadas e M400 não comprovam movimento, deposição ou estado físico da impressão."}
    def stop(self,conn,data):
        if not isinstance(data,dict) or set(data)!={"recibo_id","sha256","confirmado"} or data.get("confirmado") is not True:raise ValueError("Confirme a solicitação de parada.")
        r=self._receipt(data)
        if r["estado"]!="utilizado" or conn.porta is not r["port"] or not conn.situacao().get("imprimindo"):
            raise ValueError("Não há envio ativo deste recibo. Confira a máquina física.")
        r["estado"]="parada_solicitada"
        # Stop the host queue immediately. A blocking thermal command may still finish; no false emergency stop claim.
        conn.estado["imprimindo"]=False
        conn._frame_usb_stop_pending=True
        def finish_stop():
            try:conn.cancelar(expected_port=r["port"])
            finally:conn._frame_usb_stop_pending=False
        try:self.spawn(finish_stop)
        except Exception:
            conn._frame_usb_stop_pending=False
            raise
        return {**self.public(),"aviso":"Parada solicitada ao host; não é parada de emergência. Verifique o painel físico imediatamente se houver risco."}
