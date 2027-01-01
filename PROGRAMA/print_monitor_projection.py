"""Read-only projection of the current, integrity-checked print journal.
No serial operations, movement command generation, replay, profile or journal writes.
"""
import hashlib
import math
import re
import sqlite3
import gcode_preflight as GP

MAX_SEGMENTS=60000
MAX_COORD=10000.0

def unavailable(reason):
    return {"available":False,"reason":reason,"physical_position_confirmed":False}

def _digest(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()

def _signature(s):
    return (s.get("inicio"),s.get("arquivo"),s.get("total"),s.get("info",{}).get("porta"),s.get("sha256_usb"))

def _int(v):
    return type(v) is int

def project(text,total):
    """Interpret the approved linear subset; ordinals count non-comment commands exactly."""
    if not isinstance(text,str) or not _int(total) or not 0<total<=1000000 or len(text)>20_000_000:
        raise ValueError("Trajetória excede limites do monitor.")
    stride=max(1,math.ceil(total/MAX_SEGMENTS))
    xyz=None;e=0.;rel=False;erel=None;ordinal=0;events=[];last=None;movement=0
    for raw in text.splitlines():
        line=raw.split(";",1)[0].strip().upper()
        if not line:continue
        ordinal+=1
        m=re.fullmatch(r"([GMT]\d+)\b(.*)",line)
        if not m or m.group(1) not in GP.ALLOWED:
            raise ValueError("Trajetória não interpretável neste perfil.")
        cmd,tail=m.groups()
        if cmd in ("M117","M118"):continue
        a=GP.parse_parameters(cmd,tail)
        row=None
        if cmd=="G28":
            if tail.strip():raise ValueError("Referência de homing parcial não interpretável.")
            xyz=[0.,0.,0.];row=[ordinal,*xyz,*xyz,2]
        elif cmd in ("G90","G91"):
            rel=cmd=="G91";erel=None
        elif cmd in ("M82","M83"):
            erel=cmd=="M83"
        elif cmd=="G92":
            if any(k in a for k in "XYZ"):raise ValueError("Mudança de origem não interpretável.")
            if "E" in a:e=a["E"]
        elif cmd=="M84" and not a:
            xyz=None;row=[ordinal,0,0,0,0,0,0,3]
        elif cmd in ("G0","G1"):
            if xyz is None and any(k in a for k in "XYZE"):
                raise ValueError("Posição nominal indefinida antes de movimento.")
            old=xyz[: ] if xyz is not None else None
            if xyz is not None:
                for i,k in enumerate("XYZ"):
                    if k in a:xyz[i]=xyz[i]+a[k] if rel else a[k]
                if any(not math.isfinite(v) or abs(v)>MAX_COORD for v in xyz):raise ValueError("Coordenada fora do limite da visualização.")
                de=0.
                if "E" in a:
                    ne=e+a["E"] if (rel if erel is None else erel) else a["E"]
                    de=ne-e;e=ne
                if math.dist(old,xyz)>1e-7:
                    row=[ordinal,*old,*xyz,1 if de>1e-7 and math.dist(old[:2],xyz[:2])>1e-7 else 0]
        if row is None:continue
        # Decimate only when necessary. Always keep transitions that invalidate the marker.
        movement+=1
        if row[7]>=2 or movement%stride==1%stride:
            events.append(row)
        last=row
        if len(events)>MAX_SEGMENTS+1000:raise ValueError("Trajetória acima do limite de visualização.")
    if ordinal!=total:raise ValueError("Contagem do diário e do envio não coincide.")
    if last and (not events or events[-1][0]!=last[0]):events.append(last)
    if not events:raise ValueError("Nenhuma trajetória interpretável.")
    return {"segments":events,"sampled":stride>1,"stride":stride,"total":total,
            "physical_position_confirmed":False}

def current_projection(conn):
    """Only a current matching job can select source. Never use a recent unrelated job."""
    try:
        before=conn.situacao()
        sig=_signature(before)
        start,name,total,port,usbsha=sig
        if not before.get("conectado") or not port or not isinstance(name,str) or not name or not _int(total) or total<=0:
            return unavailable("Nenhum trabalho conectado e identificado.")
        if not before.get("imprimindo") and not (before.get("fase_usb")=="controlador_concluiu" or (before.get("linha")==total and not before.get("erro_envio") and before.get("fase_usb") not in ("erro","cancelado","parada_nao_confirmada"))):
            return unavailable("Sem envio ativo ou conclusão identificada.")
        if type(start) not in (int,float) or not math.isfinite(start) or start<=0:
            return unavailable("Identidade temporal do trabalho indisponível.")
        epoch=before.get("info",{}).get("conexao_confirmada_em")
        if type(epoch) in (int,float) and epoch>start:return unavailable("Conexão posterior ao trabalho: use histórico, não o monitor atual.")
        if before.get("erro_envio") or before.get("fase_usb") in ("erro","cancelado","parada_nao_confirmada"):return unavailable("Envio interrompido ou encerrado com erro.")
        text=getattr(conn,"job_text",None)
        if not isinstance(text,str) or len(text)>20_000_000:
            return unavailable("Fonte atual indisponível.")
        original_sha=_digest(text)
        compat=before.get("compatibilidade_usb") or {}
        normalized_sha=compat.get("sha256_normalizado") if compat.get("sha256_origem")==original_sha and compat.get("sha256_normalizado")==usbsha else None
        cp=conn.journal.latest().get("checkpoint")
        if not cp or not cp.get("metadados_validos") or cp.get("nome")!=name or cp.get("total")!=total:
            return unavailable("Diário atual não corresponde ao trabalho.")
        if type(cp.get("criado")) not in (float,int) or not math.isfinite(cp["criado"]) or abs(cp["criado"]-start)>30:
            return unavailable("Diário de outro ciclo: trajetória não exibida.")
        if cp.get("impressora",{}).get("porta")!=port or cp.get("sha256") not in (original_sha,normalized_sha):
            return unavailable("Identidade da fonte ou da porta não confirmada.")
        source=conn.journal.original(cp["id"])
        if source.get("sha256")!=cp.get("sha256") or source.get("nome")!=name or _digest(source["gcode"])!=cp.get("sha256"):
            return unavailable("Integridade do G-code não confirmada.")
        geometry=project(source["gcode"],total)
        after=conn.situacao()
        ack=after.get("linha")
        if _signature(after)!=sig or not after.get("conectado") or after.get("erro_envio") or after.get("fase_usb") in ("erro","cancelado","parada_nao_confirmada") or after.get("info",{}).get("conexao_confirmada_em")!=epoch or not _int(ack) or not 0<=ack<=total:
            return unavailable("Trabalho/ACK mudou durante a leitura.")
        if not _int(cp.get("confirmadas")) or not 0<=cp["confirmadas"]<=ack:
            return unavailable("Diário e ACK não correspondem.")
        return {"available":True,"identity":{"inicio":start,"arquivo":name,"total":total,"porta":port,"sha256_usb":usbsha},
                "source_sha256":cp["sha256"],"ack_at_read":ack,**geometry,
                "warning":"Simulação de trajetória nominal a partir do arquivo e ACK. ACK não confirma execução, posição ou extrusão físicas."}
    except (ValueError,KeyError,TypeError,AttributeError,OSError,sqlite3.Error):
        return unavailable("Fonte/diário ou trajetória não confirmados.")
