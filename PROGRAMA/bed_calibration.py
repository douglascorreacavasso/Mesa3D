"""Four-corner operator-assisted bed coordinate survey, not automatic leveling.

Only an explicit one-axis increment is emitted in homologated Marlin mode.
Other connected firmware may report M114 coordinates in manual-panel mode.
No homing/heating/extrusion/EEPROM/profile updates and no serial command on pause.
"""
import copy
import json
import math
import os
import re
import tempfile
import time
import uuid
from pathlib import Path

from printer_setup import checked_dimensions, reported_xyz
from serial_win import valid_ack

CORNERS = ("Frente esquerda", "Frente direita", "Fundo direita", "Fundo esquerda")
TOL = .15
MIN_Z = 5.0
EDGE = 2.0
CONFIRMS = ("perfil_confirmado", "homing_confirmado", "area_livre", "fins_curso_confirmados")


def _confirmed(data):
    if any(data.get(field) is not True for field in CONFIRMS):
        raise ValueError("Confirme perfil/origem, homing físico concluído, área livre e fins de curso pelo painel.")


def _idle(conn):
    state = conn.situacao()
    if not state.get("conectado") or state.get("imprimindo") or (getattr(conn, "trab", None) and conn.trab.is_alive()):
        raise ValueError("Conecte a impressora ociosa. Calibração bloqueada durante impressão.")
    info = state.get("info", {})
    if not info.get("porta") or getattr(conn, "porta", None) is None:
        raise ValueError("Conexão não confirmada.")
    return info


def _limits(xyz, dims):
    return all(0 <= v <= m for v, m in zip(xyz, dims))


def _bounded_active(xyz, dims):
    if not _limits(xyz, dims) or xyz[2] < MIN_Z or xyz[2] > dims[2] - EDGE:
        raise ValueError("Posição inválida ou bico sem folga mínima de 5 mm. Use o painel físico.")


def _step_size(value, axis):
    if type(value) not in (int, float) or not math.isfinite(value):
        raise ValueError("Passo inválido.")
    value = float(value)
    cap = 2 if axis == "Z" else 20
    if not .02 <= abs(value) <= cap:
        raise ValueError("Limite por clique: X/Y de 0,02 a 20 mm; Z de 0,02 a 2 mm.")
    return value


def _endstops(lines):
    parsed = {}
    for line in lines:
        m = re.search(r"\b([xyz])_(min|max)\s*:\s*(open|triggered)\b", str(line), re.I)
        if m:
            k = (m[1].upper(), m[2].lower())
            v = m[3].lower()
            if k in parsed and parsed[k] != v:
                raise RuntimeError("Fim de curso reportado de forma contraditória; interrompa.")
            parsed[k] = v
    return parsed


def _safe_direction(endstops, axis, delta):
    if not any(key[0] == axis for key in endstops):
        raise RuntimeError("M119 não confirmou fim de curso do eixo escolhido; use o painel.")
    toward = "max" if delta > 0 else "min"
    if endstops.get((axis, toward)) == "triggered":
        raise RuntimeError("Fim de curso acionado nessa direção; movimento bloqueado.")
    if axis != "Z" and endstops.get(("Z", "min")) == "triggered":
        raise RuntimeError("Fim de curso Z mínimo acionado; eleve o bico pelo painel.")


def _nominal(dims):
    # A reference to an interior survey point; never a commanded hard-stop target.
    x, y, _ = dims
    inset = min(10, x / 4, y / 4)
    return [[inset, inset], [x-inset, inset], [x-inset, y-inset], [inset, y-inset]]


def _order_ok(index, observed, prior):
    x, y, _ = observed
    if any(math.hypot(x-r["observado_mm"][0], y-r["observado_mm"][1]) < 2 for r in prior):
        return False
    if index == 1:
        return x > prior[0]["observado_mm"][0] + 2
    if index == 2:
        return y > prior[1]["observado_mm"][1] + 2
    if index == 3:
        return x < prior[2]["observado_mm"][0] - 2 and y > prior[0]["observado_mm"][1] + 2
    return True


class BedCalibration:
    """One guarded local session; invoke under the server's MACHINE_LOCK."""
    def __init__(self, directory):
        self.directory = Path(directory)
        self.session = None
        self._port = None

    def _public(self):
        return copy.deepcopy(self.session) if self.session else {"estado": "sem_sessao"}

    def _connection(self, conn):
        info = _idle(conn)
        s = self.session
        if conn.porta is not self._port or info.get("porta") != s["porta"] or info.get("firmware", "") != s["firmware"]:
            raise ValueError("A conexão mudou. Cancele a sessão e confirme novamente.")
        if checked_dimensions(info.get("mesa_configurada")) != tuple(s["mesa_nominal_mm"]):
            raise ValueError("Perfil da conexão mudou. Cancele e reinicie.")
        return info

    def _ack(self, conn, command, timeout=8):
        # No generic G-code string may be supplied by the client.
        self._connection(conn)
        lines = conn.comando(command, timeout, expected_port=self._port)
        if not valid_ack(lines):
            raise RuntimeError("Sem confirmação válida de "+command.split()[0]+". Interrompa e verifique a máquina.")
        self._connection(conn)
        return lines

    def _read(self, conn):
        xyz = reported_xyz(self._ack(conn, "M114"))
        if any(abs(v) > 5000 for v in xyz):
            raise ValueError("Coordenadas reportadas fora da faixa de observação; confirme o firmware.")
        return xyz

    def _set_reading(self, xyz):
        self.session["leitura_mm"] = list(xyz)
        self.session["fora_nominal"] = not _limits(xyz, self.session["mesa_nominal_mm"])
        self.session["leitura_para_canto"] = len(self.session["cantos"])

    def _invalidate(self, reason):
        s = self.session
        s["estado"] = "pausada"
        s["leitura_mm"] = None
        s["leitura_para_canto"] = None
        s["aviso"] = str(reason)[:500]
        s["rev"] += 1

    def _new(self, conn, data):
        if self.session and self.session["estado"] not in ("cancelada", "salva"):
            raise ValueError("Já existe levantamento em andamento. Retome ou cancele explicitamente.")
        _confirmed(data)
        info = _idle(conn)
        if data.get("porta") != info.get("porta"):
            raise ValueError("Confirme a porta já conectada.")
        dims = checked_dimensions(data.get("mesa"))
        if dims != checked_dimensions(info.get("mesa_configurada")):
            raise ValueError("Confirme as dimensões físicas da conexão.")
        mode = data.get("modo")
        if mode not in ("manual", "ativo"):
            raise ValueError("Escolha o painel físico (manual) ou Marlin homologado (incremental).")
        if mode == "ativo" and (info.get("firmware") != "Marlin" or data.get("cartesiana") is not True):
            raise ValueError("Movimento ativo limitado a Marlin cartesiano confirmado. Use o painel físico e leia M114.")
        self._port = conn.porta
        self.session = {"schema":"mesa3d.calibracao-mesa.v1", "id":uuid.uuid4().hex,
            "rev":0, "estado":"em_andamento", "modo":mode, "porta":info["porta"],
            "firmware":info.get("firmware",""),"modelo":info.get("modelo",""),
            "simulacao":info.get("porta") == "VIRTUAL","mesa_nominal_mm":list(dims),
            "referencias_xy_mm":_nominal(dims), "ordem_cantos":list(CORNERS), "cantos":[],
            "leitura_mm":None,"leitura_para_canto":None,"fora_nominal":False,
            "posicao_mecanica_comprovada":False,"perfil_alterado":False,
            "aviso":"Posicione no primeiro canto com folga segura; faça uma leitura quando estiver parado.",
            "criado_unix":time.time()}
        # Starting a session sends no commands, including M114.
        return self._public()

    def action(self, conn, data):
        if not isinstance(data,dict):
            raise ValueError("Dados inválidos.")
        op = data.get("acao")
        if op == "status":
            # Status never sends anything to hardware.
            if self.session and self.session["estado"] in ("em_andamento","pronta","pausada"):
                try:
                    self._connection(conn)
                except Exception as e:
                    if self.session["estado"] != "pausada" or self.session["aviso"] != str(e)[:500]:
                        self._invalidate(e)
            return self._public()
        if op == "iniciar":
            return self._new(conn,data)
        s = self.session
        if not s or data.get("id") != s["id"] or type(data.get("rev")) is not int or data["rev"] != s["rev"]:
            raise ValueError("Sessão/revisão mudou. Atualize o estado.")
        if s["estado"] in ("cancelada","salva"):
            raise ValueError("Sessão já encerrada.")
        if op == "cancelar":
            s.update(estado="cancelada",aviso="Sessão cancelada; nenhum perfil foi alterado.",leitura_mm=None,leitura_para_canto=None)
            s["rev"]+=1
            return self._public()
        if op == "pausar":
            self._invalidate("Pausada entre ações. Não é parada de emergência; use o painel se houver risco.")
            return self._public()
        try:
            info = self._connection(conn)
        except Exception as e:
            self._invalidate(e)
            raise
        if op == "retomar":
            if s["estado"] != "pausada":
                raise ValueError("A sessão não está pausada.")
            _confirmed(data)
            if s["modo"] == "ativo" and (info.get("firmware") != "Marlin" or data.get("cartesiana") is not True):
                raise ValueError("Reconfirme a cinemática Marlin cartesiana.")
            s.update(estado="pronta" if len(s["cantos"]) == 4 else "em_andamento",
                     aviso="Retomada sem movimento; confirme uma nova leitura.")
            s["rev"] += 1
            return self._public()
        if op == "salvar":
            if s["estado"] != "pronta" or len(s["cantos"]) != 4 or data.get("confirmado") is not True:
                raise ValueError("Confirme os quatro cantos visualmente antes de salvar.")
            # Store ONLY a survey, never a firmware EEPROM or nominal printer profile update.
            result=copy.deepcopy(s)
            result.update(estado="salva",salvo_unix=time.time(),perfil_alterado=False,
                          aviso="Observações lógicas confirmadas pelo operador; não são medição mecânica certificada.")
            self.directory.mkdir(parents=True,exist_ok=True)
            destination=self.directory/(s["id"]+".json")
            if destination.exists():
                raise RuntimeError("Registro já existe; nenhum arquivo sobrescrito.")
            tmp=None
            try:
                with tempfile.NamedTemporaryFile("w",encoding="utf-8",dir=self.directory,
                     prefix=".calibracao-",suffix=".tmp",delete=False) as f:
                    tmp=Path(f.name)
                    json.dump(result,f,ensure_ascii=False,indent=2,allow_nan=False)
                    f.flush();os.fsync(f.fileno())
                os.replace(tmp,destination)
            finally:
                if tmp is not None and tmp.exists():
                    tmp.unlink()
            s.update(estado="salva",arquivo=destination.name,aviso=result["aviso"])
            s["rev"]+=1
            return self._public()
        if s["estado"] != "em_andamento" or len(s["cantos"]) >= 4:
            raise ValueError("Sessão pausada ou quatro cantos já concluídos.")
        index=len(s["cantos"])
        if type(data.get("canto")) is not int or data["canto"] != index:
            raise ValueError("Confirme o canto atual antes da ação.")
        if op == "ler":
            if data.get("confirmado") is not True:
                raise ValueError("Confirme que a máquina está parada e autorize a leitura M114.")
            try:
                self._set_reading(self._read(conn))
                s["aviso"]="Leitura lógica disponível. Observe o canto e confirme visualmente; nenhuma movimentação enviada."
            except Exception as e:
                self._invalidate(e)
                raise
        elif op == "passo":
            if s["modo"] != "ativo" or info.get("firmware") != "Marlin" or data.get("cartesiana") is not True:
                raise ValueError("Movimento ativo limitado a Marlin cartesiano confirmado; somente painel físico e leitura nos demais casos.")
            _confirmed(data)
            if data.get("confirmado") is not True:
                raise ValueError("Autorize este único incremento e acompanhe a máquina.")
            axis=data.get("eixo")
            if axis not in ("X","Y","Z"):
                raise ValueError("Eixo inválido.")
            delta=_step_size(data.get("delta_mm"),axis)
            dims=tuple(s["mesa_nominal_mm"])
            try:
                before=self._read(conn)
                _bounded_active(before,dims)
                i="XYZ".index(axis)
                target=round(before[i]+delta,3)
                floor=MIN_Z if axis=="Z" else EDGE
                if not floor <= target <= dims[i]-EDGE:
                    raise ValueError("Passo atingiria a margem segura. Escolha um incremento menor; nunca busque o batente.")
                expected=list(before);expected[i]=target
                stops=_endstops(self._ack(conn,"M119"))
                _safe_direction(stops,axis,delta)
                # Single explicit movement. No loop, no homing/heat/extrusion commands.
                self._ack(conn,"G90")
                self._ack(conn,"G1 %s%.3f F%d"%(axis,target,120 if axis=="Z" else 300))
                self._ack(conn,"M400",20)
                observed=self._read(conn)
                _bounded_active(observed,dims)
                if max(abs(a-b) for a,b in zip(expected,observed))>TOL:
                    raise RuntimeError("Posição reportada diverge do incremento; examine a máquina antes de retomar.")
                self._set_reading(observed)
                s["aviso"]="Incremento único concluído; observe fisicamente antes de solicitar outro. Coordenada lógica, não deslocamento mecânico comprovado."
            except Exception as e:
                self._invalidate(e)
                raise
        elif op == "confirmar_canto":
            if data.get("visual_confirmado") is not True or s.get("leitura_para_canto") != index or s.get("leitura_mm") is None:
                raise ValueError("Leia M114 e confirme visualmente o canto atual.")
            try:
                current=self._read(conn)
                if max(abs(a-b) for a,b in zip(current,s["leitura_mm"]))>TOL:
                    self._set_reading(current)
                    s["aviso"]="Posição mudou após a leitura. Observe e confirme novamente."
                    s["rev"]+=1
                    return self._public()
                if not _order_ok(index,current,s["cantos"]):
                    raise ValueError("A leitura não é compatível com cantos distintos na ordem indicada. Confira origem e canto.")
                s["cantos"].append({"canto":CORNERS[index],"ordem":index+1,"observado_mm":list(current),
                    "referencia_nominal_xy_mm":s["referencias_xy_mm"][index],"visual_operador":True,
                    "fora_nominal":not _limits(current,s["mesa_nominal_mm"]),
                    "posicao_mecanica_comprovada":False,"modo":s["modo"],"observado_unix":time.time()})
                if len(s["cantos"]) == 4:
                    xs=[r["observado_mm"][0] for r in s["cantos"]]
                    ys=[r["observado_mm"][1] for r in s["cantos"]]
                    s["envelope_observado_mm"]={"x_min":min(xs),"x_max":max(xs),"y_min":min(ys),"y_max":max(ys),
                        "amplitude_x":round(max(xs)-min(xs),3),"amplitude_y":round(max(ys)-min(ys),3),
                        "limites_fisicos_certificados":False}
                s.update(leitura_mm=None,leitura_para_canto=None,fora_nominal=False,
                         estado="pronta" if len(s["cantos"])==4 else "em_andamento",
                         aviso="Quatro cantos registrados. Revise e salve separadamente." if len(s["cantos"])==4 else "Canto registrado. Avance ao próximo com supervisão; não enviamos movimento automático.")
            except Exception as e:
                self._invalidate(e)
                raise
        else:
            raise ValueError("Ação de calibração desconhecida.")
        s["rev"]+=1
        return self._public()
