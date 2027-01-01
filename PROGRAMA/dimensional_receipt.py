"""Dimensional evidence only: no machine commands or compensation."""
import math,re,hashlib,statistics,time,json,unicodedata

_OBJECT={"outer wall","inner wall","external perimeter","perimeter","internal perimeter","overhang wall","overhang perimeter","sparse infill","internal infill","solid infill","internal solid infill","top solid infill","top surface","bottom surface","bridge","bridge infill","internal bridge","gap fill","ironing","parede","parede ext","vao","ponte","topo","solido","preenchimento"}
_AUX={"custom","purge","purge line","prime line","skirt","brim","skirt brim","support","support material","support interface","support material interface","wipe tower","prime tower","saia","aba","suporte"}
def role(comment):
    m=re.fullmatch(r"\s*(?:TYPE|FEATURE)\s*:\s*(.*?)\s*",comment,re.I)
    if not m:return None
    name=re.sub(r"[^a-z0-9]+"," ",unicodedata.normalize("NFKD",m[1]).encode("ascii","ignore").decode().lower()).strip()
    return "object" if name in _OBJECT else "auxiliary" if name in _AUX else "unknown"

class Geometry:
    def __init__(self):
        self.planes={"object":set(),"auxiliary":set(),"unknown":set()}
        self.kind="unknown";self.meta={};self.nonplanar=False
    def comment(self,c):
        r=role(c)
        if r:self.kind=r
        elif re.fullmatch(r"\s*(?:LAYER_CHANGE|LAYER\s*:\s*\d+)\s*",c,re.I):self.kind="unknown"
        m=re.fullmatch(r"\s*(max_z_height|layer_height|initial_layer_print_height|first_layer_height)\s*=\s*(\d+(?:\.\d+)?)\s*",c,re.I)
        if m:
            k=m[1].lower();v=float(m[2]);self.meta.setdefault(k,set()).add(v if math.isfinite(v) else None)
    def deposit(self,old,xyz):
        if abs(old[2]-xyz[2])>1e-6:self.nonplanar=True
        self.planes[self.kind].add(round(xyz[2],6))
    def receipt(self,static_ok):
        p=sorted(self.planes["object"]);a=sorted(self.planes["auxiliary"]);u=sorted(self.planes["unknown"])
        d=[round(y-x,6) for x,y in zip(p,p[1:])]
        def unique(keys):
            vals=set().union(*(self.meta.get(k,set()) for k in keys))
            return next(iter(vals)) if len(vals)==1 else None
        nominal=unique(["max_z_height"]);first=unique(["initial_layer_print_height","first_layer_height"]);layer=unique(["layer_height"])
        # The metadata is only the slicer's declaration; infer translation only when independent ends agree.
        offset=None
        if static_ok and p and not u and not self.nonplanar and nominal and first and layer and nominal>=first:
            start=p[0]-first;end=p[-1]-nominal
            if abs(start-end)<=.01 and all(abs(x-layer)<=.01 for x in d) and abs(first+sum(d)-nominal)<=.01:offset=round((start+end)/2,6)
        complete=bool(static_ok and p and not u and not self.nonplanar and nominal and offset is not None)
        return dict(estado="nominal_coerente" if complete else "hold",altura_nominal_declarada_mm=nominal,
            plano_objeto_primeiro_mm=p[0] if p else None,plano_objeto_ultimo_mm=p[-1] if p else None,
            planos_objeto_mm=p,camadas_objeto=len(p),planos_auxiliares_mm=a,planos_sem_tipo_mm=u,
            incrementos_objeto_mm=d,offset_constante_inferido_mm=offset,
            metadados_declarados=True,nao_planar=self.nonplanar,
            aviso="Somente planos de deposição XY com tipo explícito. Deslocamentos sem extrusão e planos auxiliares não medem a peça. Altura nominal/offset dependem de metadados declarados coerentes. Nenhum parâmetro físico alterado.")

def receipt(journal, ident, audit):
    checkpoint=journal.detail(ident)["checkpoint"];original=journal.original(ident)
    if original["sha256"]!=checkpoint["sha256"]:raise ValueError("Identidade do diário divergente.")
    mesa=checkpoint["impressora"].get("mesa_configurada")
    if not checkpoint["metadados_validos"] or not isinstance(mesa,(tuple,list)) or len(mesa)!=3:raise ValueError("Dimensões registradas do perfil ausentes; recibo em HOLD.")
    report=audit(original["gcode"],tuple(mesa))
    provenance=checkpoint["impressora"].get("mesa3d_proveniencia_envio")
    source=None
    if isinstance(provenance,dict) and provenance.get("sha256_envio")==original["sha256"] and isinstance(provenance.get("sha256_origem"),str) and re.fullmatch(r"[0-9a-f]{64}",provenance["sha256_origem"]):
        source=provenance["sha256_origem"]
    return {"id":ident,"sha256":original["sha256"],"sha256_envio":original["sha256"],"sha256_origem_registrado":source,
        "origem_independentemente_verificada":source==original["sha256"],
        "geometria":report["geometria_nominal"],
        "estado_envio":checkpoint["estado"],"comandos_confirmados":checkpoint["confirmadas"],"comandos_total":checkpoint["total"],
        "envio_integral":checkpoint["estado"]=="sent" and checkpoint["total"]>0 and checkpoint["confirmadas"]==checkpoint["total"],
        "confirmacao_fisica_automatica":False,"parametros_alterados":False}

def feedback(journal,data,audit):
    if not isinstance(data,dict) or set(data)!={"id","sha256","fria","medidas_mm","resolucao_mm","tolerancia_mm"}:raise ValueError("Informe apenas dados de medição.")
    r=receipt(journal,data["id"],audit)
    if not r["envio_integral"] or r["sha256"]!=data["sha256"]:raise ValueError("Envio não integral ou hash divergente.")
    if r["geometria"]["estado"]!="nominal_coerente":raise ValueError("Geometria nominal em HOLD; não classificar medição automaticamente.")
    if data["fria"] is not True:raise ValueError("Confirme que a peça está fria e segura para medir.")
    def num(v,lo,hi):
        if type(v) not in (int,float) or not math.isfinite(v) or not lo<=v<=hi:raise ValueError("Medição ou tolerância inválida.")
        return float(v)
    measurements=data["medidas_mm"]
    if not isinstance(measurements,list) or len(measurements)!=3:raise ValueError("Meça três pontos da peça, sem incluir purga ou moldura auxiliar.")
    m=[num(v,.001,10000) for v in measurements];resolution=num(data["resolucao_mm"],.001,1);tol=num(data["tolerancia_mm"],resolution,1)
    nominal=r["geometria"]["altura_nominal_declarada_mm"]
    out=dict(r,medidas_mm=m,resolucao_mm=resolution,tolerancia_mm=tol,altura_mediana_mm=statistics.median(m),
              estado_medicao="medido_compativel" if all(abs(x-nominal)<=tol for x in m) else "medido_divergente",
              medicao_declarada_operador=True,calibracao_automatica=False,data=time.time())
    # Append-only learning evidence in the existing journal, not a new file or machine setting.
    with journal.db() as db:
        db.execute("CREATE TABLE IF NOT EXISTS dimensional_feedback(id INTEGER PRIMARY KEY,job_id TEXT NOT NULL,sha256 TEXT NOT NULL,created REAL NOT NULL,receipt TEXT NOT NULL)")
        db.execute("INSERT INTO dimensional_feedback(job_id,sha256,created,receipt) VALUES(?,?,?,?)",(out["id"],out["sha256"],out["data"],json.dumps(out,ensure_ascii=False,allow_nan=False)))
    return out
