"""Portable, bounded recovery journal snapshots; no hardware or file-path input."""
import hashlib
import json
import math
import re

MAX_BYTES = 32 * 1024 * 1024
MAX_JOBS = 500
FORMAT = "mesa3d-recovery-v1"
FIELDS = ("id","created","updated","name","printer","sha256","gcode","total","acked","status")
SELECT = "SELECT "+",".join(FIELDS)+" FROM jobs"

def canonical(value):
    return json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(",",":"),allow_nan=False).encode("utf-8")

def validate(row):
    if not isinstance(row,dict) or set(row)!=set(FIELDS):
        raise ValueError("Registro com campos inválidos.")
    if not isinstance(row["id"],str) or not re.fullmatch("[0-9a-f]{32}",row["id"]):
        raise ValueError("ID inválido.")
    if any(type(row[k]) not in (int,float) or not math.isfinite(row[k]) or not 0<=row[k]<=253402300799 for k in ("created","updated")):
        raise ValueError("Data inválida.")
    if not isinstance(row["name"],str) or len(row["name"])>1024:
        raise ValueError("Nome inválido.")
    if not isinstance(row["printer"],str) or len(row["printer"])>65536:
        raise ValueError("Metadados inválidos.")
    metadata=json.loads(row["printer"])
    if not isinstance(metadata,dict): raise ValueError("Metadados inválidos.")
    canonical(metadata) # Refuse nonfinite JSON values.
    if not isinstance(row["gcode"],str) or not 0<len(row["gcode"])<=20_000_000:
        raise ValueError("G-code inválido.")
    if not isinstance(row["sha256"],str) or hashlib.sha256(row["gcode"].encode("utf-8")).hexdigest()!=row["sha256"]:
        raise ValueError("Original corrompido: "+row["id"])
    if type(row["total"]) is not int or type(row["acked"]) is not int or not 0<=row["acked"]<=row["total"]<=100_000_000 or row["status"] not in ("sending","sent","interrupted"):
        raise ValueError("Estado ou progresso inválido.")
    return row

def package(rows):
    if not isinstance(rows,list) or len(rows)>MAX_JOBS:
        raise ValueError("Limite de trabalhos do pacote excedido.")
    ids=set();normalized=[]
    for row in rows:
        validate(row)
        if row["id"] in ids: raise ValueError("ID duplicado no pacote.")
        ids.add(row["id"])
        # JSON round trips in browsers can turn 1.0 into 1. Normalize dates.
        normalized.append({**row,"created":float(row["created"]) or 0.0,"updated":float(row["updated"]) or 0.0})
    payload={"format":FORMAT,"jobs":normalized}
    data=canonical(payload)
    if len(data)>MAX_BYTES:
        raise ValueError("Pacote excede 32 MiB; exporte trabalhos individualmente.")
    return {**payload,"sha256":hashlib.sha256(data).hexdigest()}

def export_archive(journal, ident=None):
    if ident is not None and (not isinstance(ident,str) or not re.fullmatch("[0-9a-f]{32}",ident)):
        raise ValueError("Identificador inválido.")
    with journal.db() as db:
        db.execute("BEGIN")
        where=" WHERE id=?" if ident is not None else ""
        params=(ident,) if ident is not None else ()
        count,size=db.execute("SELECT COUNT(*),COALESCE(SUM(length(CAST(gcode AS BLOB))+length(CAST(printer AS BLOB))+length(CAST(name AS BLOB))),0) FROM jobs"+where,params).fetchone()
        if ident is not None and count!=1: raise ValueError("Trabalho não encontrado.")
        if count>MAX_JOBS or size>MAX_BYTES: raise ValueError("Histórico excede limite de pacote; exporte trabalhos individualmente.")
        rows=[dict(zip(FIELDS,r)) for r in db.execute(SELECT+where+" ORDER BY created,id",params)]
    return package(rows)

def import_archive(journal, archive):
    if not isinstance(archive,dict) or set(archive)!={"format","jobs","sha256"} or archive["format"]!=FORMAT:
        raise ValueError("Formato de backup desconhecido.")
    if not isinstance(archive["jobs"],list) or len(archive["jobs"])>MAX_JOBS:
        raise ValueError("Quantidade de trabalhos inválida.")
    # Validate each original and the complete metadata manifest before opening a write transaction.
    checked=package(archive["jobs"])
    if checked["sha256"]!=archive["sha256"]:
        raise ValueError("Integridade do pacote não confirmada.")
    inserted=identical=0
    with journal.db() as db:
        db.execute("BEGIN IMMEDIATE")
        for row in checked["jobs"]:
            old=db.execute(SELECT+" WHERE id=?",(row["id"],)).fetchone()
            values=tuple(row[k] for k in FIELDS)
            if old is not None:
                if old!=values:
                    raise ValueError("Conflito de ID; nenhum registro importado: "+row["id"])
                identical+=1
            else:
                db.execute("INSERT INTO jobs("+",".join(FIELDS)+") VALUES(?,?,?,?,?,?,?,?,?,?)",values)
                inserted+=1
    return {"importados":inserted,"identicos":identical,"retomada_autorizada":False}
