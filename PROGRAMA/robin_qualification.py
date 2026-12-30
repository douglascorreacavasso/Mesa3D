"""Read-only, session-bound Robin qualification. Never authorizes active G-code."""
import re, math, secrets
from serial_response import Response
from printer_setup import reported_xyz

COMMANDS=("M115","M503","M114","M119","M105")
NUM=r"[-+]?(?:\d+(?:\.\d*)?|\.\d+)"
E=re.compile(r"\bE:\s*("+NUM+r")")
TEMP=re.compile(r"\bT(?:0)?:\s*("+NUM+r")\s*/\s*("+NUM+r").*\bB:\s*("+NUM+r")\s*/\s*("+NUM+r")",re.I)
ENDSTOP=re.compile(r"^([xyz]\d?_(?:min|max)|z_probe|filament)\s*:\s*(open|TRIGGERED)\s*$",re.I)
UNITS=re.compile(r"^(?:echo:\s*)?(G20|G21)(?:\s|$)",re.I)

class Qualification:
    def __init__(self, parser):
        self.parser=parser
        self.port=None
        self.session=""
        self.baseline=None
        self.pending=None
        self.observations={}

    def status(self, conn):
        if conn.porta is not self.port:
            self.port=conn.porta
            self.session=secrets.token_urlsafe(18) if self.port else ""
            self.baseline=None
            self.pending=None
            self.observations={}
        s=conn.situacao()
        info=s.get("info") or {}
        worker=getattr(conn,"trab",None)
        available=bool(self.port and s.get("conectado") and info.get("porta") not in ("VIRTUAL",None,"")
                       and not s.get("imprimindo") and not (worker and worker.is_alive())
                       and not getattr(conn,"_stream_uncertain",False))
        return {"sessao":self.session if available else "", "porta":info.get("porta"),"disponivel":available,
                "baseline":self.baseline, "pendente":self.pending, "observacoes":dict(self.observations),
                "homologado":False,"envio_usb_ativo":False,
                "bloqueios":["Confirmar revisão física, MCU, drivers e firmware binário exato com fonte oficial.",
                             "Validar proteção térmica e limites/endstops com procedimento oficial e supervisão física.",
                             "Implementar e homologar adaptador independente; relatório M115 não libera movimento ou impressão."]}

    def _read(self,conn,request,commands):
        snap=self.status(conn)
        if request.get("confirmado") is not True or not snap["disponivel"] or request.get("sessao")!=snap["sessao"] or request.get("porta")!=snap["porta"]:
            raise ValueError("Autorize as leituras da sessão física ociosa atual.")
        port=conn.porta
        report={}
        for cmd in commands:
            current=self.status(conn)
            if not current["disponivel"] or current["sessao"]!=snap["sessao"]:
                raise ValueError("Sessão alterada; relatório interrompido.")
            lines=conn.comando(cmd,12 if cmd=="M503" else 5, expected_port=port)
            result=Response(cmd)
            for line in lines: result.feed(line)
            if not result.done or not result.seen or result.failed:
                raise ValueError("Resposta não correlacionada a "+cmd)
            report[cmd]=result.lines
        if self.status(conn)["sessao"]!=snap["sessao"]:
            raise ValueError("Sessão alterada; descarte as leituras.")
        return report

    def _position(self,rows):
        xyz=reported_xyz(rows)
        values=[]
        for row in rows:
            logical=re.split(r"\bCount\b",row,maxsplit=1,flags=re.I)[0]
            match=E.search(logical)
            if match and logical.lstrip().startswith("X:"): values.append(float(match[1]))
        if not values or any(not math.isfinite(v) or v!=values[0] for v in values):
            raise ValueError("Coordenada E não identificada.")
        return list(xyz)+[values[0]]

    def action(self,conn,d):
        kind=d.get("acao")
        if kind=="leitura":
            self.baseline=None; self.pending=None; self.observations={}
            rows=self._read(conn,d,COMMANDS)
            identity=self.parser(rows["M115"])
            if not identity.get("firmware_declarado") or identity.get("firmware_conflito"):
                raise ValueError("Identidade ausente ou contraditória.")
            current=conn.situacao()["info"].get("firmware_declarado")
            if current and current!=identity["firmware_declarado"]:
                raise ValueError("Identidade alterada desde conexão.")
            units={m[1].upper() for x in rows["M503"] if (m:=UNITS.match(x.strip()))}
            if units!={"G21"}:
                raise ValueError("Unidades mm não demonstradas pela leitura de configuração.")
            ends={}
            for row in rows["M119"]:
                if (m:=ENDSTOP.match(row.strip())):
                    k,v=m[1].lower(),m[2].lower()
                    if k in ends and ends[k]!=v: raise ValueError("Endstop contraditório.")
                    ends[k]=v
            if not all(any(k.startswith(ax+"_") for k in ends) for ax in "xyz"):
                raise ValueError("Relatório incompleto de endstops X/Y/Z.")
            temps=[list(map(float,m.groups())) for x in rows["M105"] if (m:=TEMP.search(x))]
            if len(temps)!=1 or not all(math.isfinite(x) for x in temps[0]):
                raise ValueError("Telemetria térmica não identificada.")
            self.baseline={"identidade":identity,"unidade_configuracao":"mm","xyze":self._position(rows["M114"]),
                          "endstops":ends,"temperaturas_bico_cama_atual_alvo":temps[0],"relatorios":rows,
                          "protecao_termica_verificada":False}
        elif kind in ("antes","depois"):
            status=self.status(conn)
            if not self.baseline: raise ValueError("Primeiro complete a leitura de base.")
            stage=d.get("etapa")
            if stage not in ("homing","canto1","canto2","canto3","canto4","X","Y","Z","E"):
                raise ValueError("Etapa não reconhecida.")
            if kind=="antes" and self.pending: raise ValueError("Conclua a etapa pendente antes de abrir outra.")
            if kind=="depois" and (not self.pending or self.pending["etapa"]!=stage or d.get("observado_no_painel") is not True):
                raise ValueError("Confirme a observação física realizada independentemente pelo painel.")
            rows=self._read(conn,d,("M114","M119","M105"))
            evidence={"xyze":self._position(rows["M114"]),"relatorios":rows}
            if kind=="antes":
                self.pending={"etapa":stage,"antes":evidence}
            else:
                before=self.pending["antes"]; delta=[round(y-x,4) for x,y in zip(before["xyze"],evidence["xyze"])]
                self.observations[stage]={"antes":before,"depois":evidence,"delta_logico":delta,"declaracao_operador":True,
                   "validacao":"Observação manual, não homologação nem prova de deslocamento físico."}
                self.pending=None
        else: raise ValueError("Ação de leitura desconhecida.")
        return self.status(conn)
