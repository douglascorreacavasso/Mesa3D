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
        self._micro_receipt=None
        self._session_port=None
        self._history=[]
        self._awaiting_observation=None
    def status(self,conn):
        if conn.porta is not self._session_port:
            self._session_port=conn.porta
            self._micro_receipt=None
            self._awaiting_observation=None
            self._history=[]
            self.pending=None
        s=conn.situacao();info=s.get("info") or {}
        worker=getattr(conn,"trab",None)
        ready=bool(conn.porta and s.get("conectado") and info.get("porta") not in (None,"","VIRTUAL")
                   and info.get("firmware_declarado")==DECLARED and not info.get("firmware_conflito")
                   and not s.get("imprimindo") and not (worker and worker.is_alive())
                   and not getattr(conn,"_stream_uncertain",False))
        return {"disponivel":ready,"porta":info.get("porta"),"firmware_declarado":info.get("firmware_declarado"),
                "homologado":False,"envio_usb_ativo":False,
                "observacao_pendente":self._awaiting_observation,
                "historico":list(self._history),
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
        if self._awaiting_observation:
            raise ValueError("Registre a observação física da etapa anterior antes de preparar nova.")
        axis=data.get("eixo")
        if axis not in ("X","Y"):raise ValueError("Somente X/Y.")
        step=data.get("passo_mm",.04)
        if not finite(step) or step not in (.04,1,10):raise ValueError("Passo permitido: 0,04 inicial; 1 ou 10 mm somente após qualificação.")
        larger=step!=.04
        if larger and (not self._micro_receipt or self._micro_receipt["port"] is not conn.porta or
                       self._micro_receipt["axis"]!=axis or self._micro_receipt["name"]!=state["porta"] or
                       data.get("microetapa_observada") is not True):
            raise ValueError("Faça microetapa 0,04 na mesma conexão/eixo e confirme observação física antes de avançar.")
        nominal=data.get("limites_xy_nominais_mm")
        if not isinstance(nominal,list) or len(nominal)!=2 or any(not isinstance(p,list) or len(p)!=2 or not all(finite(v) for v in p) or p[1]-p[0]<20 for p in nominal):
            raise ValueError("Limites nominais do perfil/fabricante são obrigatórios; não são medidas físicas.")
        port,name=conn.porta,state["porta"];snap=self._snapshot(conn,port,name);pos=snap["xyz"]
        if larger and any(snap[k]!=self._micro_receipt["snapshot"][k] for k in ("xyz","endstops","limites","configuracao")):
            self._micro_receipt=None
            raise ValueError("Estado mudou desde a microetapa; repita somente a microqualificação mediante nova autorização.")
        # User confirms physical position is interior and clearance separately, not inferred from M114.
        if pos[2]<5 or any(not lo+5<=v<=hi-5 for v,(lo,hi) in zip(pos[:2],snap["limites"][:2])) or any(not lo+5<=v<=hi-5 for v,(lo,hi) in zip(pos[:2],nominal)):
            raise ValueError("Posição fora de margem de 5 mm ou folga Z insuficiente.")
        i="XY".index(axis);lo=max(nominal[i][0],snap["limites"][i][0]);hi=min(nominal[i][1],snap["limites"][i][1])
        direction=data.get("direcao_solicitada")
        if direction not in (None,"+","-"):raise ValueError("Direção deve ser + ou -.")
        sign=(1 if direction=="+" else -1) if direction else (1 if hi-pos[i]>=pos[i]-lo else -1)
        if larger and sign!=self._micro_receipt["sign"]:
            raise ValueError("Direção proposta mudou desde a microetapa; nova microqualificação necessária.")
        margin=30 if step==10 else 10
        worst=step if larger else 1.016
        if not lo+5<=pos[i]+sign*worst<=hi-5 or (hi-pos[i] if sign>0 else pos[i]-lo)<margin:
            raise ValueError("Não há margem nominal/lógica de %d mm na direção escolhida."%margin)
        token=secrets.token_urlsafe(24)
        self.pending=(token,time.monotonic()+90,port,name,axis,sign,snap,step,margin)
        return {"token":token,"eixo":axis,"direcao":"+" if sign>0 else "-","incremento_unidades":step*sign,"velocidade_unidades_min":60 if larger else 2,"passo_mm_solicitado":step,
                "folga_local_exigida_mm":margin,
                "limites_xy_nominais_mm":nominal,"limites_fisicos_medidos":False,
                "confirmacao_pendente":"Confirme verbalmente pelo menos %d mm livres de obstrução na direção indicada e folga física do bico ≥5 mm."%margin,
                "incremento_logico_mm":step if larger else None,"pior_caso_mm":1.016 if not larger else None,
                "expira_s":90,"antes":snap,"homologado":False,
                "aviso":"G21 e G91 temporários, um único G1 relativo e M400; G90 se leitura posterior coerente. Distância física não medida. Mantenha chave física pronta."}
    def run(self,conn,data):
        pending=self.pending;self.pending=None
        self._consent(data)
        if not pending:raise ValueError("Prepare e confirme a etapa antes.")
        token,expiry,port,name,axis,sign,before,step,margin=pending
        larger=step!=.04
        if larger and (not self._micro_receipt or self._micro_receipt["port"] is not port or
                       self._micro_receipt["axis"]!=axis or data.get("microetapa_observada") is not True):
            raise ValueError("A microetapa da sessão precisa estar confirmada.")
        if data.get("token")!=token or time.monotonic()>expiry:raise ValueError("Token inválido/expirado.")
        if data.get("trajeto_local_livre_%dmm"%margin) is not True or data.get("direcao_confirmada") != ("+" if sign>0 else "-"):
            raise ValueError("Confirme visualmente margem livre de %d mm na direção indicada; sem isso não há movimento."%margin)
        self._check(conn,port,name)
        current=self._snapshot(conn,port,name)
        for k in ("xyz","endstops","limites","configuracao"):
            if current[k]!=before[k]:raise ValueError("Estado mudou; prepare novamente.")
        # One-time stage receipt: never reuse even if the transport fails.
        self._micro_receipt=None
        try:
            self._check(conn,port,name)
            mode=conn.comando("G21",5,expected_port=port)
            mm=valid_ack(mode)
            if larger and not mm:
                raise RuntimeError("G21 não confirmou modo mm; etapa maior proibida.")
            if not mm:
                # Only tolerate an explicit unknown-command response plus terminal ACK.
                # A timeout, uncorrelated answer or other failure must stop the test.
                if not any(re.search(r"unknown command.*G21",row,re.I) for row in mode) or not any(is_ack(row) for row in mode) or any(is_failure(row) and not re.search(r"unknown command.*G21",row,re.I) for row in mode):
                    raise RuntimeError("G21 sem resultado interpretável; pare.")
            def modal(c,timeout=8):
                self._check(conn,port,name)
                if not valid_ack(conn.comando(c,timeout,expected_port=port)):raise RuntimeError("Sem confirmação de "+c.split()[0])
            modal("G91")
            modal("G1 %s%.3f F%d"%(axis,step*sign,60 if larger else 2))
            modal("M400",25 if larger else 8)
            self._check(conn,port,name)
            xyz=reported_xyz(read(conn,port,"M114"))
            # Range accepts only the intended bounded displacement, never a jump.
            i="XY".index(axis);delta=[v-u for u,v in zip(before["xyz"],xyz)]
            movement=delta[i]*sign
            valid=(abs(movement-step)<=.05 if larger else (.015<=movement<=.065 if mm else (.015<=movement<=.065 or .95<=movement<=1.08)))
            if not valid or any(abs(v)>.05 for j,v in enumerate(delta) if j!=i):
                raise RuntimeError("Posição após movimento não confirma deslocamento pequeno no eixo escolhido.")
            end={}
            for row in read(conn,port,"M119"):
                if (m:=ENDSTOP.match(row.strip())):
                    key,value=m[1].lower(),m[2].lower()
                    if key in end and end[key]!=value:raise RuntimeError("Endstop contraditório.")
                    end[key]=value
            if end!=before["endstops"]:raise RuntimeError("Estado dos endstops mudou.")
            if larger:
                temps=[list(map(float,m.groups())) for row in read(conn,port,"M105") if (m:=TEMP.search(row))]
                if len(temps)!=1 or not(0<=temps[0][0]<=45 and 0<=temps[0][2]<=45 and temps[0][1]==temps[0][3]==0):
                    raise RuntimeError("Telemetria térmica após movimento não confirma frio/alvos zero.")
            modal("G90")
            if not larger and mm:
                self._micro_receipt={"port":port,"name":name,"axis":axis,"sign":sign,
                                     "snapshot":dict(before,xyz=xyz,endstops=end)}
            self.previous={"porta":name,"antes":before["xyz"],"depois":xyz,"delta_logico_mm":delta,"g21_ack":mm,"passo_mm_solicitado":step,
                           "microetapa_validada_sessao":bool(self._micro_receipt),
                           "execucao_logica_confirmada":True,"movimento_fisico_observado":None,
                           "motor_fisicamente_validado":False,"distancia_fisica_medida_mm":None,
                           "homologado":False,"envio_usb_ativo":False,"limites_fisicos_medidos":False,"observacao_fisica_pendente":True,
                           "eixo":axis,"direcao":"+" if sign>0 else "-",
                           "id_etapa":secrets.token_urlsafe(16),
                           "aviso":"Resposta lógica coerente; confirme visualmente. Não comprova build, proteção térmica ou impressão."}
            self._history.append(dict(self.previous))
            self._awaiting_observation=self.previous["id_etapa"]
            return self.previous
        except Exception as exc:
            self._history.append({"status":"falha_interrompida","eixo":axis,"direcao":"+" if sign>0 else "-",
                                  "passo_mm_solicitado":step,"antes":before["xyz"],"erro":str(exc),
                                  "homologado":False})
            conn._stream_uncertain=True
            conn.estado["erro_stream_serial"]="Qualificação fria interrompida; verifique a máquina fisicamente. Não repita comandos."
            raise

    def observe(self,conn,data):
        state=self.status(conn)
        if not self._awaiting_observation or data.get("id_etapa")!=self._awaiting_observation or data.get("confirmado") is not True:
            raise ValueError("Confirme explicitamente a observação física desta etapa.")
        if data.get("sem_anomalia") not in (True,False) or type(data.get("sem_anomalia")) is not bool:
            raise ValueError("Informe se houve anomalia física; silêncio não confirma.")
        # An affirmative observation means the operator saw no anomaly, not that
        # a micromovement or distance was independently measured.
        result=self._history[-1]
        if result.get("id_etapa")!=data["id_etapa"]:raise ValueError("Etapa diferente do registro corrente.")
        movement=data.get("movimento_fisico_observado")
        if movement is not None and type(movement) is not bool:
            raise ValueError("Informe verdadeiro/falso somente se movimento físico pôde ser observado; use nulo se inconclusivo.")
        measured=data.get("distancia_fisica_medida_mm")
        if measured is not None and (not finite(measured) or measured<0 or measured>100 or movement is not True):
            raise ValueError("Distância física exige observação positiva e medida independente.")
        mismatch=(data["sem_anomalia"] is False or (result.get("passo_mm_solicitado",.04)!=.04 and movement is False))
        result.update({"observacao_fisica_pendente":False,
                       "sem_anomalia_observada":data["sem_anomalia"],
                       "movimento_fisico_observado":movement,
                       "distancia_fisica_medida_mm":measured,
                       "motor_fisicamente_validado":False,
                       "status":"falha_observada" if mismatch else "observacao_inconclusiva" if movement is None else "movimento_observado" if movement else "movimento_nao_observado"})
        self._awaiting_observation=None
        if mismatch:
            self._micro_receipt=None
            conn._stream_uncertain=True
            conn.estado["erro_stream_serial"]="Operador observou anomalia física. Pare e verifique; não repita."
        return dict(result)
