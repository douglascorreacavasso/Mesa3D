"""Post-flash survey: read-only serial queries and operator measurements; never motion or writes."""
import copy, math, re, time, uuid, json, os, tempfile
from pathlib import Path
from printer_setup import reported_xyz
from serial_win import valid_ack
from serial_response import parse_soft_endstops

READS=("M115","M503","M114","M119","M105","M211")
POINTS=("Frente esquerda","Frente direita","Fundo direita","Fundo esquerda","Centro físico")
def number(v,lo,hi,label):
    if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError("Confira "+label+".")
    return float(v)
def params(lines,command,keys):
    found=[]
    for line in lines:
        m=re.search(r"\b"+command+r"\s+(.+)",str(line),re.I)
        if m:
            vals={k.upper():float(v) for k,v in re.findall(r"([A-Z])\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))",m[1],re.I)}
            if all(k in vals and math.isfinite(vals[k]) for k in keys):found.append({k:vals[k] for k in keys})
    if not found or any(x!=found[0] for x in found):raise ValueError("Relatório "+command+" ausente ou contraditório.")
    return found[0]
def temperature(lines):
    out=[]
    for line in lines:
        t=re.search(r"\bT(?:0)?:\s*(-?\d+(?:\.\d+)?)\s*/\s*(-?\d+(?:\.\d+)?)",str(line))
        b=re.search(r"\bB:\s*(-?\d+(?:\.\d+)?)\s*/\s*(-?\d+(?:\.\d+)?)",str(line))
        if t and b:out.append({"bico":float(t[1]),"alvo_bico":float(t[2]),"mesa":float(b[1]),"alvo_mesa":float(b[2])})
    if not out:raise ValueError("M105 não informou temperaturas e alvos.")
    return out[-1]
def endstops(lines):
    report={}
    for line in lines:
        m=re.search(r"\b([xyz])_(min|max)\s*:\s*(open|triggered)\b",str(line),re.I)
        if m:
            key=m[1].upper()+"_"+m[2].lower()
            if key in report and report[key]!=m[3].lower():raise ValueError("M119 contraditório.")
            report[key]=m[3].lower()
    if any(not any(k.startswith(axis+"_") for k in report) for axis in "XYZ"):raise ValueError("M119 não informou os três eixos.")
    return report
def idle(conn):
    state=conn.situacao();info=state.get("info",{})
    if getattr(conn,"_frame_usb_stop_pending",False):raise ValueError("Aguarde a conclusão da parada USB anterior.")
    if not state.get("conectado") or state.get("imprimindo") or (getattr(conn,"trab",None) and conn.trab.is_alive()) or not getattr(conn,"porta",None):
        raise ValueError("Conecte a impressora real e ociosa; não execute durante impressão.")
    if info.get("porta")=="VIRTUAL" or not info.get("porta"):raise ValueError("Simulação não comprova geometria física.")
    return info
def scale_check(measured,logical,steps):
    physical=number(measured,1,500,"distância medida em mm")
    commanded=number(logical,1,500,"diferença lógica em mm")
    ratio=physical/commanded
    return {"medido_mm":physical,"logico_mm":commanded,"razao":ratio,
            "passos_atual":steps,"passos_estimativa_apenas":round(steps/ratio,4),
            "coerente":abs(physical-commanded)<=max(.5,commanded*.02)}
class PostFlashSurvey:
    def __init__(self,directory=None):
        self.s=None;self.port=None;self.directory=Path(directory) if directory else None
    def persist(self):
        if self.directory is None:return
        self.directory.mkdir(parents=True,exist_ok=True)
        path=self.directory/(self.s["id"]+".json")
        tmp=None
        try:
            with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=self.directory,prefix=".pos-flash-",suffix=".tmp",delete=False) as f:
                tmp=Path(f.name);json.dump(self.s,f,ensure_ascii=False,indent=2,allow_nan=False);f.flush();os.fsync(f.fileno())
            os.replace(tmp,path);self.s["arquivo_observacao"]=path.name
        finally:
            if tmp is not None and tmp.exists():tmp.unlink()

    def public(self):return copy.deepcopy(self.s) if self.s else {"estado":"sem_sessao"}
    def bind(self,conn):
        info=idle(conn)
        if not self.s or conn.porta is not self.port or info["porta"]!=self.s["porta"] or info.get("baud")!=self.s["baud"]:raise ValueError("Conexão mudou; inicie novo diagnóstico pós-flash.")
        return info
    def read(self,conn,cmd):
        if cmd not in READS:raise ValueError("Consulta não autorizada.")
        self.bind(conn);rows=conn.comando(cmd,8,expected_port=self.port)
        if not valid_ack(rows):raise RuntimeError("Resposta sem confirmação válida: "+cmd)
        self.bind(conn);return rows
    def settings(self,conn):
        identity=self.read(conn,"M115")
        lines=self.read(conn,"M503")
        fingerprint={"identidade":[str(x).strip() for x in identity if "FIRMWARE_NAME:" in str(x)],
                     "passos":params(lines,"M92","XYZE"),"offset":params(lines,"M206","XYZ"),
                     "nivelamento":params(lines,"M420","S"),
                     "protecao_termica_declarada":sum(1 for x in identity if re.fullmatch(r"Cap:THERMAL_PROTECTION:1",str(x).strip(),re.I))>0 and not any(re.fullmatch(r"Cap:THERMAL_PROTECTION:0",str(x).strip(),re.I) for x in identity),"limites_logicos":parse_soft_endstops(self.read(conn,"M211"))}
        if not fingerprint["identidade"]:raise ValueError("M115 sem identidade explícita.")
        return fingerprint
    def action(self,conn,data):
        if not isinstance(data,dict):raise ValueError("Dados inválidos.")
        op=data.get("acao")
        if op=="status":
            try:self.bind(conn)
            except Exception:return {"estado":"sem_sessao"}
            return self.public()
        if op=="diagnosticar":
            if data.get("confirmado") is not True:raise ValueError("Autorize somente consultas de leitura da conexão ociosa.")
            info=idle(conn);self.port=conn.porta
            self.s={"id":uuid.uuid4().hex,"estado":"diagnostico","porta":info["porta"],"baud":info.get("baud"),"pontos":[],"rev":0}
            try:
                self.s["configuracao"]=self.settings(conn)
                self.s["posicao_logica"]=list(reported_xyz(self.read(conn,"M114")))
                self.s["fins_curso"]=endstops(self.read(conn,"M119"))
                self.s["temperatura"]=temperature(self.read(conn,"M105"))
            except Exception:self.s=None;self.port=None;raise
            self.s["estado"]="medicao";return self.public()
        self.bind(conn);s=self.s
        if data.get("id")!=s["id"] or data.get("rev")!=s["rev"]:raise ValueError("Dados desatualizados, reabra o assistente.")
        if op=="registrar":
            if s["estado"]!="medicao" or len(s["pontos"])>=5 or data.get("visual_confirmado") is not True:raise ValueError("Posicione manualmente o ponto indicado, parado e com folga, então confirme.")
            t=temperature(self.read(conn,"M105"));s["temperatura"]=t
            if t["alvo_bico"]!=0 or t["alvo_mesa"]!=0 or t["bico"]>45 or t["mesa"]>45:
                raise ValueError("Aguarde bico e mesa esfriarem até 45 °C, alvos zerados, antes de medir com régua. Nenhum comando térmico foi enviado.")
            xyz=list(reported_xyz(self.read(conn,"M114")));i=len(s["pontos"])
            if xyz[2]<5:raise ValueError("Confirme a posição com bico elevado pelo menos 5 mm; use apenas o painel físico.")
            if any(abs(v)>5000 for v in xyz):raise ValueError("Coordenadas reportadas inválidas.")
            if any(math.dist(xyz[:2],p["logico_mm"][:2])<2 for p in s["pontos"]):raise ValueError("Ponto repetido; confira visualmente.")
            point={"nome":POINTS[i],"logico_mm":xyz,"observacao_operador":True}
            if i==4:point["folga_fisica_mm"]=number(data.get("folga_fisica_mm"),5,100,"folga física do bico ao plano da mesa, medida com régua")
            s["pontos"].append(point)
            s["rev"]+=1;return self.public()
        if op=="registrar_altura_z":
            if s["estado"]!="medicao" or len(s["pontos"])!=5 or data.get("visual_confirmado") is not True:
                raise ValueError("Registre primeiro o centro e a primeira folga física.")
            t=temperature(self.read(conn,"M105"));s["temperatura"]=t
            if t["alvo_bico"]!=0 or t["alvo_mesa"]!=0 or t["bico"]>45 or t["mesa"]>45:raise ValueError("Aguarde resfriamento antes da segunda medida.")
            xyz=list(reported_xyz(self.read(conn,"M114")));center=s["pontos"][4]
            if math.dist(xyz[:2],center["logico_mm"][:2])>.2 or xyz[2]<5:raise ValueError("Mantenha o centro XY e observe folga física segura.")
            gap=number(data.get("folga_fisica_mm"),5,100,"segunda folga física medida com régua")
            dz=xyz[2]-center["logico_mm"][2];dg=gap-center["folga_fisica_mm"]
            if abs(dz)<5 or abs(dg)<2 or dz*dg<=0:raise ValueError("Duas alturas distintas com sentido Z coerente são necessárias; jamais procure o batente.")
            s["segunda_altura_z"]={"logico_mm":xyz,"folga_fisica_mm":gap,"observacao_operador":True}
            s["rev"]+=1;return self.public()
        if op=="validar":
            if s["estado"] not in ("medicao","divergente"):raise ValueError("Inicie novo diagnóstico para revisar uma validação já concluída.")
            if len(s["pontos"])!=5 or not s.get("segunda_altura_z") or data.get("medidas_confirmadas") is not True or data.get("plano_z_confirmado") is not True:raise ValueError("Registre quatro cantos, centro e duas folgas físicas Z; confirme plano/nivelamento com verificação independente do operador.")
            p=[x["logico_mm"] for x in s["pontos"]]; fl,fr,br,bl,c=p
            # Reported corners of the measured safe rectangle; reject crossing or skew.
            if min(fr[0]-fl[0],br[0]-bl[0],bl[1]-fl[1],br[1]-fr[1])<20:raise ValueError("Ordem ou orientação dos cantos não confirmada.")
            if max(abs(fl[1]-fr[1]),abs(bl[1]-br[1]),abs(fl[0]-bl[0]),abs(fr[0]-br[0]))>3:raise ValueError("Cantos lógicos não formam região retangular; revise visualmente.")
            xmin=max(fl[0],bl[0]);xmax=min(fr[0],br[0]);ymin=max(fl[1],fr[1]);ymax=min(bl[1],br[1])
            dx=(fr[0]-fl[0]+br[0]-bl[0])/2;dy=(bl[1]-fl[1]+br[1]-fr[1])/2
            axes={k:scale_check(data.get("medido_"+k.lower()),v,s["configuracao"]["passos"][k]) for k,v in (("X",dx),("Y",dy))}
            measured_z=number(data.get("altura_util"),40,1000,"altura física útil Z; use documentação/equipamento")
            first=s["pontos"][4];second=s["segunda_altura_z"]
            dz=second["logico_mm"][2]-first["logico_mm"][2];dg=second["folga_fisica_mm"]-first["folga_fisica_mm"]
            axes["Z"]=scale_check(abs(dg),abs(dz),s["configuracao"]["passos"]["Z"])
            ratio=axes["Z"]["razao"]
            origin=first["logico_mm"][2]-first["folga_fisica_mm"]/ratio
            axes["Z"]["origem_logica_estimada_plano_mm"]=round(origin,4)
            axes["Z"]["referencia_coerente"]=abs(origin)<=.25
            axes["Z"]["plano_nivelamento_confirmado_operador"]=True
            # Ruler measurements are not submillimetric certification. Independent operator verification required.
            axes["Z"]["coerente"]=axes["Z"]["coerente"] and axes["Z"]["referencia_coerente"]
            # Center is physically observed separately, not nominal half of 235.
            cx,cy=c[:2];tol=max(2,min(dx,dy)*.03)
            center_ok=abs(cx-(xmin+xmax)/2)<=tol and abs(cy-(ymin+ymax)/2)<=tol and xmin+12<=cx<=xmax-12 and ymin+12<=cy<=ymax-12
            s.update(eixos=axes,area_logica_mm=[xmin,xmax,ymin,ymax],centro_logico_mm=[cx,cy],
                     dimensoes_fisicas_mm=[axes["X"]["medido_mm"],axes["Y"]["medido_mm"],measured_z],
                     centro_coerente=center_ok,estado="validada" if center_ok and all(x["coerente"] for x in axes.values()) else "divergente",
                     comprovacao_mecanica="medidas e posição observadas pelo operador; não calibração certificada",
                     perfil_alterado=False,validado_unix=time.time())
            s["rev"]+=1
            try:self.persist()
            except Exception:
                s["estado"]="erro_armazenamento"
                raise
            return self.public()
        raise ValueError("Ação desconhecida.")
    def generation_center(self,conn,data):
        self.bind(conn);s=self.s
        if not s or s["estado"]!="validada" or data.get("calibracao_id")!=s["id"] or data.get("calibracao_rev")!=s["rev"] or data.get("revalidar_leitura") is not True:
            raise ValueError("Conclua diagnóstico pós-flash, centro, medidas coerentes e revalidação de leitura.")
        if self.settings(conn)!=s["configuracao"]:
            s["estado"]="divergente";s["rev"]+=1;raise ValueError("M115/M503 mudou; nova validação física necessária.")
        t=temperature(self.read(conn,"M105"));s["temperatura_revalidada"]=t
        if t["alvo_bico"]!=0 or t["alvo_mesa"]!=0:raise ValueError("Alvos térmicos não estão zerados; verifique o painel. Nenhum comando térmico enviado.")
        if not s["configuracao"]["limites_logicos"]["enabled"]:raise ValueError("Software endstops desativados; nenhum ajuste automático.")
        m=data.get("mesa");cx,cy=s["centro_logico_mm"];xmin,xmax,ymin,ymax=s["area_logica_mm"]
        # Legacy static checker uses nonnegative nominal machine coordinates; negative area is evidence, not offset to guess.
        if not isinstance(m,list) or len(m)!=3 or any(type(v) not in (int,float) or not math.isfinite(v) for v in m) or min(cx,cy)<12 or cx+12>m[0] or cy+12>m[1] or m[2]>s["dimensoes_fisicas_mm"][2]:
            raise ValueError("Centro lógico ou altura fora do perfil de trabalho; revise a origem sem substituir as medidas.")
        low=s["configuracao"]["limites_logicos"]["min"];high=s["configuracao"]["limites_logicos"]["max"]
        if cx-12<low[0] or cx+12>high[0] or cy-12<low[1] or cy+12>high[1]:
            raise ValueError("Moldura não cabe nos limites lógicos M211.")
        return [cx,cy]


def is_calibration_frame_request(data):
    """Reserved model identity and ambiguous calibration claims are held; a dimension in an ordinary name is not identity."""
    names=[data.get(k,"") for k in ("nome","arquivo","modelo")]
    pieces=data.get("pecas")
    if isinstance(pieces,list):names.extend(p.get("nome","") for p in pieces if isinstance(p,dict))
    return any(calibration_label(n) for n in names)

def calibration_label(value):
    import unicodedata
    text=unicodedata.normalize("NFKD",str(value or "")).encode("ascii","ignore").decode().lower()
    text=re.split(r"[/\\]",text)[-1].strip()
    text=re.sub(r"\.(?:gcode|gco|g|stl|obj|3mf)$","",text)
    text=re.sub(r"^\d{8}_\d{6}_","",text)
    words=re.sub(r"[^a-z0-9]+"," ",text).split()
    if "calibracao" in words and any(x in words for x in ("moldura","contorno")):return True
    # The first-token identity of distributed calibration models is reserved, including ambiguous variants.
    return bool(re.match(r"^(?:moldura[ _-]*(?:20|conectada|teste|economica)|economica[ _-]*20|contorno[ _-]*20)(?:$|[^a-z0-9]|mm(?:$|[^a-z0-9])|x\d)",text))

def is_calibration_frame_gcode(text,name=""):
    if calibration_label(name):return True
    if not isinstance(text,str):return False
    # Dedicated generator metadata and exact slicer object identities, not arbitrary free text.
    for line in text.splitlines():
        if not line.lstrip().startswith(";"):continue
        c=line.lstrip()[1:].strip()
        if re.match(r"^Mesa3D\s*-\s*(?:moldura(?:20)?|economica20)\s+\d+\s*x\s*\d+",c,re.I):return True
        m=re.match(r"^(?:printing object|stop printing object|object(?: name)?|model|nome)\s*[:=]?\s+(.+)$",c,re.I)
        if m and calibration_label(m[1]):return True
        if re.match(r"^(?:MESA3D_CALIBRATION_FRAME|MESA3D_MOLDURA_POS_FLASH)\b",c,re.I):return True
        if calibration_label(c):return True
    return False
