"""Experimental Robin-family cold XY qualification; never unlocks regular printing."""
import math,re,secrets,time
from serial_response import Response
from printer_setup import reported_xyz
from serial_win import valid_ack,is_ack,is_failure

DECLARED="Robin_nano_v2.0.3.c"
OBS=("operador_presente","chave_fisica_acessivel","mesa_area_livre","homing_fisico_confirmado",
     "orientacao_xy_confirmada","folga_z_fisica_confirmada","aceita_modo_modal_temporario")
CAPS={"EEPROM":1,"VOLUMETRIC":1,"AUTOREPORT_TEMP":1,"PRINT_JOB":1,"AUTOLEVEL":1,
      "Z_PROBE":1,"LEVELING_DATA":1,"EMERGENCY_PARSER":0}
NUM=r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
TEMP=re.compile(r"\bT(?:0)?:\s*("+NUM+r")\s*/\s*("+NUM+r").*\bB:\s*("+NUM+r")\s*/\s*("+NUM+r")",re.I)
ENDSTOP=re.compile(r"^([xyz]\d?_(?:min|max)|z_probe)\s*:\s*(open|TRIGGERED)\s*$",re.I)
BOX=re.compile(r"Soft endstops:\s*(On|Off)\s+Min:\s*X\s*:?\s*("+NUM+r")\s+Y\s*:?\s*("+NUM+r")\s+Z\s*:?\s*("+NUM+r")\s+Max:\s*X\s*:?\s*("+NUM+r")\s+Y\s*:?\s*("+NUM+r")\s+Z\s*:?\s*("+NUM+r")",re.I)

def finite(v):return type(v) in (int,float) and math.isfinite(v)

def read(conn,port,cmd,timeout=5):
    rows=conn.comando(cmd,timeout,expected_port=port)
    r=Response(cmd)
    for line in rows:r.feed(line)
    if not r.done or not r.seen or r.failed:
        raise RuntimeError("Resposta não correlacionada a "+cmd)
    return r.lines

class RobinFamilyXY:
    """Requires current operator-approved cold-motion qualification, not Marlin or homologation.
    Scope fixed to exact observed declaration and family vocabulary; never authorizes general commands.
    """
    def __init__(self,parser):
        self.parser=parser
        self.pending=None
        self.previous=None
    def status(self,conn):
        s=conn.situacao();info=s.get("info") or {}
        worker=getattr(conn,"trab",None)
        ready=bool(conn.porta and s.get("conectado") and info.get("porta") not in (None,"","VIRTUAL")
                   and info.get("firmware_declarado")==DECLARED and not info.get("firmware_conflito")
                   and not s.get("imprimindo") and not (worker and worker.is_alive())
                   and not getattr(conn,"_stream_uncertain",False))
        return {"disponivel":ready,"porta":info.get("porta"),"firmware_declarado":info.get("firmware_declarado"),
                "homologado":False,"envio_usb_ativo":False,
                "observacao":"Somente qualificação fria de uma etapa; build exato não comprovado. Presença física e limites confirmados são obrigatórios."}
    def _check(self,conn,port,name):
        s=self.status(conn)
        if conn.porta is not port or s["porta"]!=name or not s["disponivel"]:raise ValueError("Sessão/capacidade mudou; interrompa.")
    def _snapshot(self,conn,port,name):
        self._check(conn,port,name)
        info=self.parser(read(conn,port,"M115"))
        caps=info.get("firmware_capacidades") or {}
        if info.get("firmware_declarado")!=DECLARED or info.get("firmware_conflito") or info.get("firmware_familia")!="MKS Robin Nano" or any(caps.get(k)!=v for k,v in CAPS.items()):
            raise ValueError("Declaração/capacidades Robin esperadas não corroboradas.")
        settings=read(conn,port,"M503",12)
        # Compare configuration before/after; never replay M503.
        if not any(re.match(r"^(?:echo:\s*)?G21(?:\s|$)",x.strip(),re.I) for x in settings):
            raise ValueError("Configuração em mm não reportada; modo modal continua independente.")
        if not any(re.search(r"\bM92\s+X"+NUM+r"\s+Y"+NUM+r"\s+Z"+NUM,x,re.I) for x in settings):
            raise ValueError("Passos X/Y/Z não reportados.")
        pos=reported_xyz(read(conn,port,"M114"))
        end={}
        for row in read(conn,port,"M119"):
            if (m:=ENDSTOP.match(row.strip())):
                k,v=m[1].lower(),m[2].lower()
                if k in end and end[k]!=v:raise ValueError("Endstop contraditório.")
                end[k]=v
        if not all(ax+"_min" in end for ax in "xyz") or any(v!="open" for v in end.values()):
            raise ValueError("Endstops não demonstrados ou acionados.")
        boxes=[m for row in read(conn,port,"M211") if (m:=BOX.search(row))]
        if len(boxes)!=1 or boxes[0][1].lower()!="on":
            raise ValueError("Software endstops ON e limites XYZ não corroborados; nenhuma alteração enviada.")
        bounds=list(zip(map(float,boxes[0].groups()[1:4]),map(float,boxes[0].groups()[4:7])))
        if any(not math.isfinite(lo) or not math.isfinite(hi) or hi-lo<10 for lo,hi in bounds):
            raise ValueError("Limites lógicos inválidos.")
        temps=[list(map(float,m.groups())) for row in read(conn,port,"M105") if (m:=TEMP.search(row))]
        if len(temps)!=1 or not(0<=temps[0][0]<=45 and 0<=temps[0][2]<=45 and temps[0][1]==temps[0][3]==0):
            raise ValueError("Teste frio requer alvos zero e bico/cama ≤45°C.")
        return {"xyz":pos,"endstops":end,"limites":bounds,"temperaturas":temps[0],"configuracao":settings}
    def _consent(self,data):
        if data.get("confirmado") is not True or any(data.get(k) is not True for k in OBS):
            raise ValueError("Confirme cada condição física, homing anterior e modo modal temporário.")
    def diagnostic(self,conn,data):
        if data.get("confirmado") is not True:
            raise ValueError("Autorize exclusivamente consultas de leitura da sessão física.")
        state=self.status(conn)
        if not state["disponivel"] or data.get("porta")!=state["porta"]:
            raise ValueError("Sessão física ociosa selecionada não disponível.")
        return {"diagnostico":self._snapshot(conn,conn.porta,state["porta"]),
                "limites_fisicos_medidos":False,"homologado":False,"envio_usb_ativo":False}

    def prepare(self,conn,data):
        self.pending=None
        self._consent(data)
        state=self.status(conn)
        if not state["disponivel"] or data.get("porta")!=state["porta"]:raise ValueError("Sessão física ociosa selecionada não disponível.")
        axis=data.get("eixo")
        if axis not in ("X","Y"):raise ValueError("Somente X/Y.")
        nominal=data.get("limites_xy_nominais_mm")
        if not isinstance(nominal,list) or len(nominal)!=2 or any(not isinstance(p,list) or len(p)!=2 or not all(finite(v) for v in p) or p[1]-p[0]<20 for p in nominal):
            raise ValueError("Limites nominais do perfil/fabricante são obrigatórios; não são medidas físicas.")
        port,name=conn.porta,state["porta"];snap=self._snapshot(conn,port,name);pos=snap["xyz"]
        # User confirms physical position is interior and clearance separately, not inferred from M114.
        if pos[2]<5 or any(not lo+5<=v<=hi-5 for v,(lo,hi) in zip(pos[:2],snap["limites"][:2])) or any(not lo+5<=v<=hi-5 for v,(lo,hi) in zip(pos[:2],nominal)):
            raise ValueError("Posição fora de margem de 5 mm ou folga Z insuficiente.")
        i="XY".index(axis);lo=max(nominal[i][0],snap["limites"][i][0]);hi=min(nominal[i][1],snap["limites"][i][1])
        sign=1 if hi-pos[i]>=pos[i]-lo else -1
        if not lo+5<=pos[i]+sign*1.016<=hi-5 or (hi-pos[i] if sign>0 else pos[i]-lo)<10:
            raise ValueError("Não há margem nominal/lógica de 10mm na direção escolhida.")
        token=secrets.token_urlsafe(24)
        self.pending=(token,time.monotonic()+90,port,name,axis,sign,snap)
        return {"token":token,"eixo":axis,"direcao":"+" if sign>0 else "-","incremento_unidades":.04*sign,"velocidade_unidades_min":2,
                "limites_xy_nominais_mm":nominal,"limites_fisicos_medidos":False,
                "confirmacao_pendente":"Confirme verbalmente pelo menos 10 mm livres de obstrução na direção indicada e folga física do bico ≥5 mm.",
                "pior_caso_mm":1.016,"expira_s":90,"antes":snap,"homologado":False,
                "aviso":"G21 e G91 temporários, depois um único G1 relativo de 0,04 e M400; G90 se leitura posterior coerente. Não é prova do build exato. Mantenha chave física pronta."}
    def run(self,conn,data):
        pending=self.pending;self.pending=None
        self._consent(data)
        if not pending:raise ValueError("Prepare e confirme a etapa antes.")
        token,expiry,port,name,axis,sign,before=pending
        if data.get("token")!=token or time.monotonic()>expiry:raise ValueError("Token inválido/expirado.")
        if data.get("trajeto_local_livre_10mm") is not True or data.get("direcao_confirmada") != ("+" if sign>0 else "-"):
            raise ValueError("Confirme visualmente margem livre de 10 mm na direção indicada; sem isso não há movimento.")
        self._check(conn,port,name)
        current=self._snapshot(conn,port,name)
        for k in ("xyz","endstops","limites","configuracao"):
            if current[k]!=before[k]:raise ValueError("Estado mudou; prepare novamente.")
        try:
            self._check(conn,port,name)
            mode=conn.comando("G21",5,expected_port=port)
            mm=valid_ack(mode)
            if not mm:
                # Only tolerate an explicit unknown-command response plus terminal ACK.
                # A timeout, uncorrelated answer or other failure must stop the test.
                if not any(re.search(r"unknown command.*G21",row,re.I) for row in mode) or not any(is_ack(row) for row in mode) or any(is_failure(row) and not re.search(r"unknown command.*G21",row,re.I) for row in mode):
                    raise RuntimeError("G21 sem resultado interpretável; pare.")
            def modal(c):
                self._check(conn,port,name)
                if not valid_ack(conn.comando(c,8,expected_port=port)):raise RuntimeError("Sem confirmação de "+c.split()[0])
            modal("G91")
            modal("G1 %s%.3f F2"%(axis,.04*sign))
            modal("M400")
            self._check(conn,port,name)
            xyz=reported_xyz(read(conn,port,"M114"))
            # Range accepts only the intended bounded displacement, never a jump.
            i="XY".index(axis);delta=[v-u for u,v in zip(before["xyz"],xyz)]
            movement=delta[i]*sign
            valid=.015<=movement<=.065 if mm else (.015<=movement<=.065 or .95<=movement<=1.08)
            if not valid or any(abs(v)>.05 for j,v in enumerate(delta) if j!=i):
                raise RuntimeError("Posição após movimento não confirma deslocamento pequeno no eixo escolhido.")
            end={}
            for row in read(conn,port,"M119"):
                if (m:=ENDSTOP.match(row.strip())):
                    key,value=m[1].lower(),m[2].lower()
                    if key in end and end[key]!=value:raise RuntimeError("Endstop contraditório.")
                    end[key]=value
            if end!=before["endstops"]:raise RuntimeError("Estado dos endstops mudou.")
            modal("G90")
            self.previous={"porta":name,"antes":before["xyz"],"depois":xyz,"delta_logico_mm":delta,"g21_ack":mm,
                           "homologado":False,"envio_usb_ativo":False,"limites_fisicos_medidos":False,"observacao_fisica_pendente":True,
                           "aviso":"Resposta lógica coerente; confirme visualmente. Não comprova build, proteção térmica ou impressão."}
            return self.previous
        except Exception:
            conn._stream_uncertain=True
            conn.estado["erro_stream_serial"]="Qualificação fria interrompida; verifique a máquina fisicamente. Não repita comandos."
            raise
