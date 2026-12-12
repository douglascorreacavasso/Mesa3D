"""Guarded Cartesian Marlin setup and durable host acknowledgments; no automatic resume."""
import hashlib, json, math, re, sqlite3, time, uuid
from pathlib import Path
from contextlib import contextmanager

def checked_dimensions(value):
    if not isinstance(value, (list,tuple)) or len(value)!=3 or any(isinstance(x,bool) or not isinstance(x,(int,float)) or not math.isfinite(x) or not 20<=x<=2000 for x in value):
        raise ValueError("Confirme as três dimensões físicas da mesa em mm.")
    return tuple(float(x) for x in value)

def ack(conn, cmd, timeout=8):
    lines=conn.comando(cmd,timeout)
    if not any(str(x).lower().startswith("ok") for x in lines) or any(str(x).lower().startswith(("error","resend:")) for x in lines):
        raise RuntimeError("Sem confirmação válida de "+cmd.split()[0]+". Interrompa e verifique a máquina.")
    return lines

def setup_action(conn, data):
    state=conn.situacao()
    if not state.get("conectado") or state.get("imprimindo") or (getattr(conn,"trab",None) and conn.trab.is_alive()):
        raise ValueError("Conecte uma impressora ociosa; não execute testes durante impressão.")
    if data.get("porta") != state.get("info",{}).get("porta"):
        raise ValueError("A conexão mudou; confirme novamente.")
    action=data.get("acao")
    if action=="identificar":
        return {"resposta":ack(conn,"M115")+ack(conn,"M105")+ack(conn,"M114"),"simulacao":state["info"].get("porta")=="VIRTUAL"}
    if data.get("confirmado") is not True or data.get("cartesiana") is not True or state["info"].get("firmware")!="Marlin":
        raise ValueError("Teste ativo limitado a Marlin cartesiano, com perfil e área livre confirmados.")
    mesa=checked_dimensions(data.get("mesa"))
    if mesa!=tuple(state["info"].get("mesa_configurada",())):
        raise ValueError("Dimensões diferentes da conexão. Reconecte com o perfil correto.")
    if action=="movimento":
        if data.get("homing_confirmado") is not True:
            raise ValueError("Faça o homing pelo painel da máquina com a mesa vazia e confirme posição livre.")
        lines=ack(conn,"M114")
        raw=" ".join(lines)
        m=re.search(r"X:\s*(-?\d+(?:\.\d+)?)\s+Y:\s*(-?\d+(?:\.\d+)?)\s+Z:\s*(-?\d+(?:\.\d+)?)",raw,re.I)
        if not m: raise ValueError("Coordenadas atuais não confirmadas.")
        xyz=list(map(float,m.groups()))
        if xyz[2]<5 or any(not 0<=x<=lim for x,lim in zip(xyz,mesa)):
            raise ValueError("Posição fora dos limites ou bico abaixo de 5 mm. Eleve pelo painel da máquina.")
        axis=data.get("eixo")
        if axis not in ("X","Y","Z"):raise ValueError("Eixo inválido.")
        i="XYZ".index(axis); target=xyz[i]+2
        if target>mesa[i]-1:
            if axis=="Z":raise ValueError("Sem margem para elevar Z.")
            target=xyz[i]-2
        if not 0<=target<=mesa[i]-1:raise ValueError("Sem margem de movimento.")
        return {"resposta":lines+ack(conn,"G90")+ack(conn,"G1 %s%.3f F%d"%(axis,target,120 if axis=="Z" else 300))+ack(conn,"M400")+ack(conn,"M114"),"simulacao":state["info"].get("porta")=="VIRTUAL"}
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
    def latest(self):
        with self.db() as db:
            row=db.execute("SELECT id,name,printer,sha256,total,acked,status,updated FROM jobs ORDER BY created DESC LIMIT 1").fetchone()
        if not row:return {"checkpoint":None}
        ident,name,printer,digest,total,acked,status,updated=row
        return {"checkpoint":{"id":ident,"nome":name,"impressora":json.loads(printer),"sha256":digest,"total":total,"confirmadas":acked,"estado":status,"atualizado":updated,"posicao_fisica_confirmada":False}}
    def original(self,ident):
        if not isinstance(ident,str) or not re.fullmatch("[0-9a-f]{32}",ident):raise ValueError("Identificador inválido.")
        with self.db() as db:
            row=db.execute("SELECT gcode,sha256,name FROM jobs WHERE id=?",(ident,)).fetchone()
        if not row:raise ValueError("Trabalho não encontrado.")
        text,digest,name=row
        if hashlib.sha256(text.encode()).hexdigest()!=digest:raise ValueError("Integridade do arquivo não confirmada.")
        return {"gcode":text,"sha256":digest,"nome":name}
