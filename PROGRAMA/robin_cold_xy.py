"""Narrow cold XY qualification, distinct from firmware recognition.
No known production build is admitted yet. Do not fault-inject thermal protections.
This module is not registered as a hardware execution API.
"""
import math,re,secrets,time
from serial_response import Response
from printer_setup import reported_xyz
from serial_win import valid_ack

# Version string alone cannot prove firmware build. A reviewed vendor-supported
# exact board/model/build entry must be added in source, independently of user input.
VERIFIED_BUILDS={}
DECLARED="Robin_nano_v2.0.3.c"
OBS_KEYS=("operador_presente","chave_fisica_acessivel","mesa_area_livre","homing_fisico_confirmado",
          "origem_e_direcao_confirmadas","folga_z_fisica_confirmada","equipamento_frio",
          "unidades_mm_confirmadas","limites_fisicos_medidos")
NUM=r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
TEMP=re.compile(r"\bT(?:0)?:\s*("+NUM+r")\s*/\s*("+NUM+r").*\bB:\s*("+NUM+r")\s*/\s*("+NUM+r")",re.I)
ENDSTOP=re.compile(r"^([xyz]\d?_(?:min|max)|z_probe)\s*:\s*(open|TRIGGERED)\s*$",re.I)

def _finite(x):
    return type(x) in (int,float) and math.isfinite(x)

def _read(conn,port,cmd,timeout=5):
    lines=conn.comando(cmd,timeout,expected_port=port)
    r=Response(cmd)
    for line in lines:r.feed(line)
    if not r.done or not r.seen or r.failed:
        raise ValueError("Resposta sem conteúdo/ACK correlacionado: "+cmd)
    return r.lines

def _ends(rows):
    ends={}
    for l in rows:
        if (m:=ENDSTOP.match(l.strip())):
            k,v=m[1].lower(),m[2].lower()
            if k in ends and ends[k]!=v:raise ValueError("Endstops contraditórios.")
            ends[k]=v
    if not all(ax+"_min" in ends for ax in "xyz"):raise ValueError("Endstops mínimos X/Y/Z não comprovados.")
    if any(v!="open" for v in ends.values()):raise ValueError("Endstop acionado: movimento não autorizado.")
    return ends

def _cool(rows):
    temperatures=[list(map(float,m.groups())) for line in rows if (m:=TEMP.search(line))]
    if len(temperatures)!=1:raise ValueError("Telemetria bico/cama incompleta ou ambígua.")
    hot,target,bed,bed_target=temperatures[0]
    if not (0<=hot<=45 and 0<=bed<=45 and target==bed_target==0):
        raise ValueError("Teste frio exige bico e cama abaixo de 45°C com ambos alvos zero.")
    return temperatures[0]

class ColdXY:
    def __init__(self,identity_parser,verified_builds=None):
        self.identity_parser=identity_parser
        self._verified=VERIFIED_BUILDS if verified_builds is None else verified_builds
        self._pending=None
    def readiness(self,conn):
        s=conn.situacao()
        info=s.get("info") or {}
        build=self._verified.get(info.get("firmware_declarado"))
        if not build:
            return {"disponivel":False,"motivo":"Variante/build oficial exato ainda não validado. G21 pode ser condicional no fonte da família; relatório M503 não comprova modo modal atual. Nenhum movimento autorizado.","homologado":False}
        if not conn.porta or not s.get("conectado") or info.get("porta") in ("VIRTUAL","",None) or s.get("imprimindo") or (getattr(conn,"trab",None) and conn.trab.is_alive()) or getattr(conn,"_stream_uncertain",False):
            return {"disponivel":False,"motivo":"Sessão física ociosa e correlacionada necessária.","homologado":False}
        return {"disponivel":True,"build":build.get("evidencia"),"homologado":False}
    def _check(self,conn,port):
        if conn.porta is not port or not self.readiness(conn)["disponivel"]:
            raise ValueError("Sessão/build alterado ou indisponível.")
    def _snapshot(self,conn,port):
        self._check(conn,port)
        identity=self.identity_parser(_read(conn,port,"M115"))
        if identity.get("firmware_declarado")!=DECLARED or identity.get("firmware_conflito"):
            raise ValueError("Identidade alterada ou contraditória.")
        ranges=_read(conn,port,"M503",12)
        units={m.group(1).upper() for s in ranges if (m:=re.match(r"^(?:echo:\s*)?(G20|G21)(?:\s|$)",s.strip(),re.I))}
        if units!={"G21"}:raise ValueError("Configuração reportada não demonstra mm.")
        pos=reported_xyz(_read(conn,port,"M114"))
        ends=_ends(_read(conn,port,"M119"))
        temps=_cool(_read(conn,port,"M105"))
        return {"xyz":pos,"endstops":ends,"temperaturas":temps}
    def prepare(self,conn,request):
        self._pending=None
        ready=self.readiness(conn)
        if not ready["disponivel"]:raise ValueError(ready["motivo"])
        info=conn.situacao()["info"]
        build=self._verified[info["firmware_declarado"]]
        if build.get("unidades") not in ("mm_nativo","g21_confirmado"):
            raise ValueError("Modo linear do build oficial não verificado.")
        if request.get("confirmado") is not True or any(request.get(k) is not True for k in OBS_KEYS):
            raise ValueError("Confirmações físicas independentes são obrigatórias.")
        axis=request.get("eixo")
        if axis not in ("X","Y"):raise ValueError("Somente X/Y permitidos.")
        physical=request.get("xyz_fisico_mm")
        limits=request.get("limites_xy_mm")
        if not isinstance(physical,list) or len(physical)!=3 or not all(_finite(v) for v in physical) or physical[2]<5:
            raise ValueError("Posição/folga física medida e conhecida (Z≥5 mm) obrigatória.")
        if not isinstance(limits,list) or len(limits)!=2 or not all(isinstance(row,list) and len(row)==2 and all(_finite(v) for v in row) and row[1]-row[0]>=10 for row in limits):
            raise ValueError("Intervalos XY físicos conhecidos obrigatórios.")
        port=conn.porta
        snap=self._snapshot(conn,port)
        pos=snap["xyz"]
        if pos[2]<5 or any(abs(a-b)>.5 for a,b in zip(physical,pos)):
            raise ValueError("Posição física e lógica divergem ou folga insuficiente.")
        if any(not lo+5<=v<=hi-5 for v,(lo,hi) in zip(pos,limits)):
            raise ValueError("Posição fora do interior com margem física ≥5 mm.")
        index="XY".index(axis)
        lo,hi=limits[index]
        direction=1 if hi-pos[index]>=pos[index]-lo else -1
        target=pos[index]+direction*1.0
        if not lo+5<=target<=hi-5:
            raise ValueError("Sem margem física para 1 mm.")
        token=secrets.token_urlsafe(24)
        self._pending=(port,token,time.monotonic()+20,snap,index,target,build.get("unidades"))
        return {"token":token,"movimento_mm":direction,"eixo":axis,"alvo_mm":target,"velocidade_mm_s":1.0,"expira_s":20,"homologado":False}
    def run(self,conn,request):
        pending=self._pending
        self._pending=None
        if not pending or request.get("confirmado") is not True:
            raise ValueError("Prepare e confirme explicitamente a única etapa.")
        port,token,expiry,before,index,target,units=pending
        if request.get("token")!=token or time.monotonic()>expiry or any(request.get(k) is not True for k in OBS_KEYS):
            raise ValueError("Confirmação expirada ou alterada.")
        try:
            self._check(conn,port)
            latest=self._snapshot(conn,port)
            if latest["xyz"]!=before["xyz"] or latest["endstops"]!=before["endstops"]:
                raise ValueError("Posição ou endstops mudaram; prepare novamente.")
            commands=(["G21"] if units=="g21_confirmado" else [])+["G90","G1 %s%.3f F60"%("XY"[index],target),"M400"]
            for cmd in commands:
                self._check(conn,port)
                if not valid_ack(conn.comando(cmd,8,expected_port=port)):
                    raise RuntimeError("Sem ACK válido para "+cmd)
            after=self._snapshot(conn,port)
            expected=list(before["xyz"]);expected[index]=target
            if any(abs(a-b)>.05 for a,b in zip(after["xyz"],expected)) or after["endstops"]!=before["endstops"]:
                raise RuntimeError("Posição/endstops após movimento inconsistentes.")
        except Exception:
            conn._stream_uncertain=True
            conn.estado["erro_stream_serial"]="Qualificação interrompida: verifique máquina presencialmente. Não repita automaticamente."
            raise
        return {"posicao_logica_compativel":True,"antes":before,"depois":after,"homologado":False,
                "envio_usb_ativo":False,"aviso":"Somente resposta lógica de uma etapa fria; não comprova deslocamento físico, proteção térmica ou impressão."}
