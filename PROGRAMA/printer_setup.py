"""Guarded Cartesian Marlin setup and durable host acknowledgments; no automatic resume."""
import hashlib, json, math, re, sqlite3, time, uuid
from pathlib import Path
from contextlib import contextmanager
from serial_win import valid_ack


# Exact, existing read-only queries. A non-Marlin identity/unknown dialect cannot
# gain an active command route by typing G-code manually. The dedicated stop
# control remains separate; no firmware is promised an independent emergency parser.
READONLY_UNHOMOLOGATED = frozenset(("M115", "M105", "M114", "M119", "M503"))

def manual_command_allowed(info, command):
    if info.get("porta") == "VIRTUAL" or info.get("firmware") == "Marlin":
        return True
    return str(command).strip().upper() in READONLY_UNHOMOLOGATED

def active_firmware_error(info):
    declared = info.get("firmware_declarado") or " / ".join(info.get("firmware_declaracoes") or []) or info.get("firmware") or "não identificado"
    return ("Firmware reportado: %s. A comunicação não comprova compatibilidade do protocolo "
            "de movimento/impressão. Adaptador ativo ainda não homologado; mantenha somente consultas de leitura.") % declared


def checked_dimensions(value):
    if not isinstance(value, (list,tuple)) or len(value)!=3 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not 20<=x<=2000 for x in value):
        raise ValueError("Confirme as três dimensões físicas da mesa em mm.")
    return tuple(float(x) for x in value)

def ack(conn, cmd, timeout=8):
    lines=conn.comando(cmd,timeout)
    if not valid_ack(lines):
        raise RuntimeError("Sem confirmação válida de "+cmd.split()[0]+". Interrompa e verifique a máquina.")
    return lines

def reported_xyz(lines):
    """Read the reported logical coordinates, never the trailing motor Count values."""
    pattern = r'(?:^|\s)X:\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s+Y:\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))\s+Z:\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))(?=\s|$)'
    candidates = []
    for line in lines:
        logical = re.split(r'\bCount\b', str(line), maxsplit=1, flags=re.I)[0]
        match = re.search(pattern, logical, re.I)
        if match:
            xyz = tuple(map(float, match.groups()))
            if not all(math.isfinite(v) for v in xyz):
                raise ValueError("Coordenadas não finitas.")
            candidates.append(xyz)
    if not candidates or any(c != candidates[0] for c in candidates[1:]):
        raise ValueError("Coordenadas atuais ausentes ou contraditórias.")
    return candidates[0]


def setup_action(conn, data):
    state=conn.situacao()
    if not state.get("conectado") or state.get("imprimindo") or (getattr(conn,"trab",None) and conn.trab.is_alive()):
        raise ValueError("Conecte uma impressora ociosa; não execute testes durante impressão.")
    if data.get("porta") != state.get("info",{}).get("porta"):
        raise ValueError("A conexão mudou; confirme novamente.")
    action=data.get("acao")
    if action=="identificar":
        return {"resposta":ack(conn,"M115")+ack(conn,"M105")+ack(conn,"M114"),"simulacao":state["info"].get("porta")=="VIRTUAL"}
    if state["info"].get("firmware")!="Marlin":
        raise ValueError(active_firmware_error(state["info"]))
    if data.get("confirmado") is not True or data.get("cartesiana") is not True:
        raise ValueError("Teste ativo limitado a Marlin cartesiano, com perfil e área livre confirmados.")
    mesa=checked_dimensions(data.get("mesa"))
    if mesa!=tuple(state["info"].get("mesa_configurada",())):
        raise ValueError("Dimensões diferentes da conexão. Reconecte com o perfil correto.")
    if action=="movimento":
        if data.get("homing_confirmado") is not True:
            raise ValueError("Faça o homing pelo painel da máquina com a mesa vazia e confirme posição livre.")
        lines=ack(conn,"M114")
        xyz=reported_xyz(lines)
        if xyz[2]<5 or any(not 0<=x<=lim for x,lim in zip(xyz,mesa)):
            raise ValueError("Posição fora dos limites ou bico abaixo de 5 mm. Eleve pelo painel da máquina.")
        axis=data.get("eixo")
        if axis not in ("X","Y","Z"):raise ValueError("Eixo inválido.")
        i="XYZ".index(axis); target=xyz[i]+2
        if target>mesa[i]-1:
            if axis=="Z":raise ValueError("Sem margem para elevar Z.")
            target=xyz[i]-2
        if not 0<=target<=mesa[i]-1:raise ValueError("Sem margem de movimento.")
        expected=list(xyz)
        expected[i]=round(target,3)
        lines+=ack(conn,"G90")+ack(conn,"G1 %s%.3f F%d"%(axis,target,120 if axis=="Z" else 300))+ack(conn,"M400")
        final=ack(conn,"M114")
        observed=reported_xyz(final)
        errors=[round(abs(x-y),6) for x,y in zip(expected,observed)]
        if any(not 0<=v<=lim for v,lim in zip(observed,mesa)) or max(errors)>.15:
            raise RuntimeError("Posição reportada diverge do movimento nominal; não repita o teste sem examinar a máquina. Esperada %s; reportada %s."%(expected,list(observed)))
        return {"resposta":lines+final,"simulacao":state["info"].get("porta")=="VIRTUAL","verificacao_movimento":{"antes_mm":list(xyz),"esperado_mm":expected,"reportado_mm":list(observed),"desvio_mm":errors,"tolerancia_mm":.15,"posicao_fisica_confirmada":False,"aviso":"Coordenadas lógicas compatíveis; não comprovam deslocamento mecânico."}}
    if action=="extrusao":
        if data.get("bico_livre") is not True:
            raise ValueError("Confirme bico livre, filamento inserido e área desobstruída.")
        lines=ack(conn,"M105")
        m=re.search(r"(?:^|\s)T:\s*(\d+(?:\.\d+)?)\s*/\s*(\d+(?:\.\d+)?)"," ".join(lines))
        if not m:raise ValueError("Temperatura não confirmada.")
        current,target=map(float,m.groups())
        if not 170<=current<=230 or not 170<=target<=230 or abs(current-target)>10:
            raise ValueError("Pré-aqueça pelo painel da impressora conforme o material; temperatura de teste não confirmada.")
        lines+=ack(conn,"M83")
        try:
            lines+=ack(conn,"G1 E2 F60")+ack(conn,"M400")
        finally:
            ack(conn,"M82")
        return {"resposta":lines,"simulacao":state["info"].get("porta")=="VIRTUAL"}
    raise ValueError("Ação de configuração desconhecida.")

class PrintJournal:
    """SQLite commits describe host acknowledgments, never physical nozzle position."""
    def __init__(self,path):
        self.path=str(path)
        Path(self.path).parent.mkdir(parents=True,exist_ok=True)
        with self.db() as db:
            db.execute("CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY, created REAL, updated REAL, name TEXT, printer TEXT, sha256 TEXT, gcode TEXT, total INTEGER, acked INTEGER, status TEXT)")
            db.execute("CREATE INDEX IF NOT EXISTS recovery_created ON jobs(created DESC,id DESC)")
            db.execute("CREATE INDEX IF NOT EXISTS recovery_status ON jobs(status,created DESC,id DESC)")
    @contextmanager
    def db(self):
        db=sqlite3.connect(self.path,timeout=5)
        try:
            db.execute("PRAGMA synchronous=FULL")
            with db: yield db
        finally:
            db.close()
    def start(self,text,name,printer,total):
        if not isinstance(text,str) or not text or len(text)>20_000_000:raise ValueError("Arquivo excede limite de diário de recuperação (20 milhões de caracteres).")
        ident=uuid.uuid4().hex;now=time.time()
        with self.db() as db:
            db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?)",(ident,now,now,str(name),json.dumps(printer,ensure_ascii=False),hashlib.sha256(text.encode()).hexdigest(),text,total,0,"sending"))
        return ident
    def progress(self,ident,acked,status="sending"):
        if status not in ("sending","sent","interrupted"):raise ValueError("Estado de diário inválido.")
        with self.db() as db:
            db.execute("UPDATE jobs SET acked=MAX(acked,MIN(?,total)),status=?,updated=? WHERE id=?",(acked,status,time.time(),ident))
    @staticmethod
    def _checkpoint(row):
        if not row:
            return None
        ident,name,printer,digest,total,acked,status,updated,created=row
        try:
            info=json.loads(printer)
        except (TypeError,ValueError):
            info=None
        valid=isinstance(info,dict)
        return {"id":ident,"nome":name,"impressora":info if valid else {},"metadados_validos":valid,"sha256":digest,"total":total,"confirmadas":acked,"estado":status,"atualizado":updated,"criado":created,"posicao_fisica_confirmada":False}
    def latest(self):
        with self.db() as db:
            row=db.execute("SELECT id,name,printer,sha256,total,acked,status,updated,created FROM jobs ORDER BY created DESC,id DESC LIMIT 1").fetchone()
        return {"checkpoint":self._checkpoint(row)}
    def detail(self,ident):
        if not isinstance(ident,str) or not re.fullmatch("[0-9a-f]{32}",ident):
            raise ValueError("Identificador inválido.")
        with self.db() as db:
            row=db.execute("SELECT id,name,printer,sha256,total,acked,status,updated,created FROM jobs WHERE id=?",(ident,)).fetchone()
        if not row:
            raise ValueError("Trabalho não encontrado.")
        return {"checkpoint":self._checkpoint(row)}
    def history(self,query="",status="all",limit=20,cursor=None):
        if not isinstance(query,str) or len(query)>120 or status not in ("all","sending","sent","interrupted","unfinished") or type(limit) is not int or not 1<=limit<=50:
            raise ValueError("Filtro ou limite inválido.")
        clauses=[];args=[]
        if query.strip():
            clauses.append("(instr(fold(name),?)>0 OR instr(fold(printer),?)>0 OR instr(sha256,?)>0 OR instr(id,?)>0)")
            args.extend([query.strip().casefold()]*4)
        if status=="unfinished":
            clauses.append("status IN ('sending','interrupted')")
        elif status!="all":
            clauses.append("status=?");args.append(status)
        if cursor is not None:
            if not isinstance(cursor,dict) or set(cursor)!={"created","id"} or type(cursor["created"]) not in (int,float) or not math.isfinite(cursor["created"]) or not isinstance(cursor["id"],str) or not re.fullmatch("[0-9a-f]{32}",cursor["id"]):
                raise ValueError("Cursor inválido.")
            clauses.append("(created<? OR (created=? AND id<?))")
            args.extend([cursor["created"],cursor["created"],cursor["id"]])
        sql="SELECT id,name,printer,sha256,total,acked,status,updated,created FROM jobs"
        if clauses:
            sql+=" WHERE "+" AND ".join(clauses)
        sql+=" ORDER BY created DESC,id DESC LIMIT ?"
        with self.db() as db:
            db.create_function("fold",1,lambda v: v.casefold() if isinstance(v,str) else "")
            rows=db.execute(sql,(*args,limit+1)).fetchall()
        items=[self._checkpoint(row) for row in rows[:limit]]
        tail=items[-1] if len(rows)>limit else None
        return {"trabalhos":items,"proximo":{"created":tail["criado"],"id":tail["id"]} if tail else None,"limite":limit}
    def storage(self):
        # File sizes, not an estimate of reclaimable bytes. No deletion or VACUUM.
        with self.db() as db:
            counts=dict(db.execute("SELECT status,COUNT(*) FROM jobs GROUP BY status").fetchall())
        sizes={}
        for suffix,label in (("","banco"),("-wal","wal"),("-shm","shm"),("-journal","journal")):
            try:
                sizes[label]=Path(self.path+suffix).stat().st_size
            except FileNotFoundError:
                sizes[label]=0
        return {"trabalhos":sum(counts.values()),"por_estado":counts,"bytes_arquivos":sizes,"bytes_total":sum(sizes.values()),"exclusao_automatica":False,"aviso":"Tamanho observado dos arquivos SQLite; pode mudar durante gravações e não representa espaço recuperável."}
    def verify(self,ident):
        detail=self.detail(ident)["checkpoint"]
        result=self.original(ident)
        return {"id":ident,"sha256":result["sha256"],"bytes_utf8":len(result["gcode"].encode("utf-8")),"integridade_original":True,"metadados_validos":detail["metadados_validos"],"retomada_autorizada":False}
    def original(self,ident):
        if not isinstance(ident,str) or not re.fullmatch("[0-9a-f]{32}",ident):raise ValueError("Identificador inválido.")
        with self.db() as db:
            row=db.execute("SELECT gcode,sha256,name FROM jobs WHERE id=?",(ident,)).fetchone()
        if not row:raise ValueError("Trabalho não encontrado.")
        text,digest,name=row
        if hashlib.sha256(text.encode()).hexdigest()!=digest:raise ValueError("Integridade do arquivo não confirmada.")
        return {"gcode":text,"sha256":digest,"nome":name}
