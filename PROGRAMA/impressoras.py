# -*- coding: utf-8 -*-
"""Impressora 3D — achar impressoras, conversar com elas e uma IMPRESSORA VIRTUAL para teste. Claude, 02/12/2026 (infraestrutura).

Detecção automática (o mesmo método do OctoPrint e do Printrun, refeito aqui porque o pyserial não está instalado):
  1. lista as portas COM pelo registro do Windows, com fabricante pela placa USB (VID/PID);
  2. abre cada porta em 115200 e depois 250000 (os dois padrões do Marlin), espera a placa reiniciar e manda M115;
  3. a resposta FIRMWARE_NAME / MACHINE_TYPE diz o firmware (Marlin, Prusa, Klipper, RepRap/Duet, Smoothie) e o modelo.
Rede (só quando pedir): procura OctoPrint (porta 80/5000, /api/version), Moonraker/Klipper (7125, /printer/info),
PrusaLink (/api/version) e Bambu Lab (porta 8883 aberta) na rede local /24.
"""
import json
import ipaddress
import math
import re
import socket
import threading
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import serial_win as SW
import serial_response as SR

FIRMWARES = [("Prusa-Firmware", "Prusa"), ("Marlin", "Marlin"), ("Klipper", "Klipper"), ("RepRapFirmware", "RepRap/Duet"),
             ("Smoothieware", "Smoothie"), ("Repetier", "Repetier"), ("Sprinter", "Sprinter"), ("grbl", "GRBL (CNC/laser)")]
MODELOS_MESA = {  # mesa (X, Y, Z) dos modelos comuns no mercado, para já preencher o perfil
    "ender-3": (220, 220, 250), "ender-3 v2": (220, 220, 250), "ender-3 s1": (220, 220, 270), "ender-3 v3": (220, 220, 250), "ender-5": (220, 220, 300),
    "cr-10": (300, 300, 400), "k1": (220, 220, 250), "k1 max": (300, 300, 300), "mk3": (250, 210, 210), "mk4": (250, 210, 220), "mini": (180, 180, 180),
    "xl": (360, 360, 360), "kobra": (220, 220, 250), "kobra 2": (220, 220, 250), "neptune": (220, 220, 250), "sv06": (220, 220, 250), "sidewinder": (300, 300, 400),
    "a1": (256, 256, 256), "a1 mini": (180, 180, 180), "p1p": (256, 256, 256), "p1s": (256, 256, 256), "x1": (256, 256, 256), "voron": (300, 300, 300),
    "adventurer": (150, 150, 150), "i3": (200, 200, 180),
}


def mesa_do_modelo(texto):
    t = (texto or "").lower()
    melhor = None
    for k, v in MODELOS_MESA.items():
        if re.search(r'(?<![a-z0-9])'+re.escape(k)+r'(?![a-z0-9])',t) and (melhor is None or len(k) > len(melhor[0])):
            melhor = (k, v)
    return list(melhor[1]) if melhor else None


def ler_m115(linhas):
    """Interpret declared M115 identity, without guessing board, profile or dialect compatibility."""
    lines = [str(line).strip() for line in linhas]

    def fields(line, key):
        match = re.search(r'(?:^|\s)' + key + r'\s*:\s*(.*?)(?=\s+[A-Z_][A-Z_0-9]*:|$)',
                          line, re.ASCII)
        return match.group(1).strip() if match else ''

    canonical = []
    legacy = []
    for line in lines:
        # Only an actual declaration at the start (or after an ACK), not arbitrary
        # chatter or a vendor/model/source URL containing a familiar brand.
        packet = re.sub(r'^ok\s+', '', line, count=1, flags=re.I)
        if re.match(r'^FIRMWARE_NAME\s*:', packet):
            value = fields(packet, 'FIRMWARE_NAME')
            if value:
                canonical.append((value, packet))
        elif re.match(r'^Firmware\s*:', packet, re.I):
            value = re.sub(r'^Firmware\s*:\s*', '', packet, count=1, flags=re.I).strip()
            if value:
                legacy.append(value)

    canonical_names = list(dict.fromkeys(value for value, _ in canonical))
    legacy_names = list(dict.fromkeys(legacy))
    declarations = list(dict.fromkeys(canonical_names + legacy_names))
    conflict = len(declarations) > 1
    declared = declarations[0] if len(declarations) == 1 else ''
    origin = ('M115:FIRMWARE_NAME' if canonical_names else 'M115:Firmware') if declared else ''
    model_names = list(dict.fromkeys(fields(packet, 'MACHINE_TYPE') for _, packet in canonical
                                     if fields(packet, 'MACHINE_TYPE')))
    modelo = model_names[0] if len(model_names) == 1 else ''
    # Only a recognized canonical name at the start of FIRMWARE_NAME is a
    # declared family. The legacy Makerbase header is *not* a Marlin claim.
    fw = ''
    family = ''
    if declared and not conflict and canonical_names:
        fw = next((nome for chave, nome in FIRMWARES
                   if (re.match(r'^Marlin(?:\s+v?\d[\w.\-+]*(?:\s|$)|\s*$)', declared, re.I)
                       if nome == 'Marlin' else re.match(re.escape(chave) + r'(?![a-z0-9_])', declared, re.I))), '')
        family = fw
    if declared and not conflict and not fw and re.fullmatch(
            r'Robin_nano_v[0-9]+(?:\.[0-9A-Za-z]+)+', declared, re.I):
        fw = declared  # retain exact advertised vendor/version, never rename to Marlin
        family = 'MKS Robin Nano'
    # GRBL may announce itself without M115; never mistake it for a printer.
    # An explicit conflicting identity must not be overridden with boot text.
    if not declarations and any(re.match(r'^grbl\s+\d', line, re.I) for line in lines):
        fw = family = 'GRBL (CNC/laser)'

    capabilities = {}
    conflicted_caps = set()
    for line in lines:
        match = re.fullmatch(r'Cap:\s*([A-Z][A-Z0-9_]*)\s*:\s*([01])', line, re.I)
        if not match:
            continue
        key, value = match[1].upper(), int(match[2])
        if key in conflicted_caps:
            continue
        if key in capabilities and capabilities[key] != value:
            conflicted_caps.add(key)
            del capabilities[key]
        else:
            capabilities[key] = value

    acked = SW.valid_ack(lines)
    compatibility = ('marlin_declarado' if fw == 'Marlin' and acked else
                     'nao_homologada' if declarations or fw else 'nao_identificada')
    return dict(
        firmware=fw, modelo=modelo, versao=declared,
        mesa=mesa_do_modelo(modelo) if fw and not fw.startswith('GRBL') and not conflict else None,
        firmware_declarado=declared, firmware_declaracoes=declarations,
        firmware_familia=family, firmware_origem=origin,
        firmware_conflito=conflict, firmware_capacidades=capabilities,
        firmware_capacidades_conflitantes=sorted(conflicted_caps),
        firmware_capacidades_origem='declaracoes_m115',
        firmware_compatibilidade=compatibility, m115_ack=acked,
    )


def sondar_porta(info, tempo=4.0):
    """Abre a porta e pergunta M115. Não mexe em nada da impressora (M115 só lê)."""
    res = dict(info, tipo="serial", firmware="", modelo="", resposta=[], baud=None, erro="")
    for baud in (115200, 250000):
        try:
            p = SW.Porta(info["porta"], baud)
        except OSError as e:
            res["erro"] = str(e)
            return res
        try:
            boot = p.esperar(lambda l: "start" in l.lower() or l.startswith("echo:") or re.match(r"^grbl\s+\d",l,re.I) or l.startswith("OS,"), 2.5)
            if any(re.match(r"^grbl\s+\d",l,re.I) for l in boot):
                res.update(ler_m115(boot), baud=baud, resposta=boot[-32:], erro="")
                return res
            if any(l.startswith("OS,") for l in boot):
                res.update(firmware="OS - Olha Sonar (radar, não é impressora)", baud=baud)
                return res
            p.escrever("\nM115\n")
            resposta = SR.Response("M115")
            deadline = time.monotonic() + tempo
            while time.monotonic() < deadline and not resposta.done:
                for line in p.ler_linhas():
                    resposta.feed(line)
                if not resposta.done:
                    time.sleep(0.01)
            linhas = resposta.lines if resposta.done else [
                l for l in resposta.lines if re.match(r"^grbl\s+\d",l,re.I) or l.startswith("OS,")]
        except OSError as e:
            res["erro"] = str(e)
            linhas = []
        finally:
            p.fechar()
        lid = ler_m115(linhas)
        if not any(SW.is_failure(l) for l in linhas) and (lid["firmware"].startswith("GRBL") or SW.valid_ack(linhas)):
            res.update(lid, baud=baud, resposta=linhas[-32:], firmware=lid["firmware"] or "responde G-code (firmware não identificado)", erro="")
            return res
        if any(l.startswith("OS,") for l in linhas):
            res.update(firmware="OS - Olha Sonar (radar, não é impressora)", baud=baud)
            return res
    res["erro"] = res["erro"] or "não respondeu a M115 em 115200 nem 250000 (pode não ser impressora, ou estar ocupada)"
    return res


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def _http(url, tempo=0.6):
    try:
        opener = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect())
        with opener.open(urllib.request.Request(url, headers={"User-Agent": "Impressora3D"}), timeout=tempo) as r:
            return r.status, r.read(65536).decode("utf-8", "replace")
    except urllib.error.HTTPError as e:
        return e.code, ""
    except Exception:
        return None, ""


def _porta_aberta(ip, porta, tempo=0.35):
    try:
        with socket.create_connection((ip, porta), tempo):
            return True
    except OSError:
        return False


def _json_obj(txt):
    try:
        d = json.loads(txt)
        return d if isinstance(d, dict) else {}
    except (ValueError, TypeError):
        return {}


def _sondar_ip(ip):
    achados = []
    def add(porta, firmware, modelo="", confirmado=False, evidencia=""):
        achados.append(dict(tipo="rede", porta=porta, firmware=firmware, modelo=modelo,
                            fabricante="rede local", confirmado=confirmado, evidencia=evidencia))
    if _porta_aberta(ip, 7125):
        st, txt = _http("http://%s:7125/printer/info" % ip)
        result = _json_obj(txt).get("result")
        if st == 200 and isinstance(result, dict) and isinstance(result.get("state"), str) and isinstance(result.get("software_version"), str):
            add("%s:7125" % ip, "Klipper (Moonraker)", str(result.get("hostname") or ""), True, "JSON /printer/info")
        elif st in (401, 403):
            add("%s:7125" % ip, "Possível Moonraker (autenticação necessária)", evidencia="HTTP protegido; identidade não confirmada")
    for p in (80, 5000):
        if not _porta_aberta(ip, p):
            continue
        st, txt = _http("http://%s:%d/api/version" % (ip, p))
        d = _json_obj(txt)
        fields = " ".join(str(d.get(k, "")) for k in ("text", "server", "firmware", "name"))
        if st == 200 and "octoprint" in fields.lower():
            add("%s:%d" % (ip, p), "OctoPrint", confirmado=True, evidencia="JSON /api/version")
        elif st == 200 and ("prusa" in fields.lower() or "prusalink" in fields.lower()):
            add("%s:%d" % (ip, p), "PrusaLink", str(d.get("hostname") or ""), True, "JSON /api/version")
        elif st in (401, 403):
            add("%s:%d" % (ip, p), "Possível OctoPrint/PrusaLink (pede chave)", evidencia="HTTP protegido; identidade não confirmada")
    if _porta_aberta(ip, 8883) and _porta_aberta(ip, 990):
        add(ip, "Possível Bambu Lab (MQTT 8883 + FTP 990)", evidencia="Portas abertas; identidade não confirmada")
    return achados


def _campo(txt, k):
    d = _json_obj(txt)
    d = d.get("result", d)
    return str(d.get(k, "")) if isinstance(d, dict) else ""


def _rede_local(ip):
    try:
        address = ipaddress.IPv4Address(ip)
    except (ValueError, TypeError):
        return None
    if not any(address in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16")):
        return None
    return ipaddress.IPv4Network(str(address)+"/24", strict=False)


def meu_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("10.255.255.255", 1))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except OSError:
        return "127.0.0.1"


def procurar_rede():
    ip = meu_ip()
    network = _rede_local(ip)
    if network is None:
        return []
    with ThreadPoolExecutor(64) as ex:
        res = list(ex.map(_sondar_ip, [str(host) for host in network.hosts() if str(host) != ip]))
    return [a for r in res for a in r]


# ======================================================================= impressora virtual (Marlin simulado)
class Virtual:
    """Responde como um Marlin de verdade: M115, M105, G28, G0/G1, M104/M109/M140/M190, M112, M114. Aquece com o tempo."""
    nome = "VIRTUAL"

    def __init__(self, mesa=(220, 220, 250)):
        self.mesa, self.pos = list(mesa), [0.0, 0.0, 0.0, 0.0]
        self.bico, self.alvo_bico, self.cama, self.alvo_cama = 22.0, 0.0, 22.0, 0.0
        self.t = time.time()
        self.saida, self.parada = [], False
        self.saida.append("start")
        self.saida.append("echo: Impressora virtual do programa Impressora 3D (teste, nada é impresso)")

    def _passar(self):
        dt, self.t = time.time() - self.t, time.time()
        for a, al, vel in (("bico", "alvo_bico", 6.0), ("cama", "alvo_cama", 1.5)):
            v, alvo = getattr(self, a), getattr(self, al) or 22.0
            setattr(self, a, v + max(-vel * dt, min(vel * dt, alvo - v)))

    def temps(self):
        self._passar()
        return "ok T:%.1f /%.1f B:%.1f /%.1f @:0 B@:0" % (self.bico, self.alvo_bico, self.cama, self.alvo_cama)

    def escrever(self, texto):
        for linha in texto.splitlines():
            linha = linha.split(";")[0].strip()
            if not linha:
                continue
            if linha.startswith("N"):
                linha = re.sub(r"^N\d+\s+", "", linha).split("*")[0]
            c = linha.split()[0].upper()
            arg = {m[0].upper(): float(m[1:]) for m in linha.split()[1:] if len(m) > 1 and re.match(r"[A-Za-z]-?[\d.]+$", m)}
            if self.parada and c != "M999":
                self.saida.append("Error:Printer halted. kill() called!")
                continue
            if c == "M115":
                self.saida += ["FIRMWARE_NAME:Marlin 2.1.2 (virtual) SOURCE_CODE_URL:github.com/MarlinFirmware/Marlin PROTOCOL_VERSION:1.0 "
                               "MACHINE_TYPE:Impressora Virtual %dx%d EXTRUDER_COUNT:1" % tuple(self.mesa[:2]), "Cap:EEPROM:1", "ok"]
            elif c == "M105":
                self.saida.append(self.temps())
            elif c in ("M104", "M109"):
                self.alvo_bico = arg.get("S", 0)
                self.saida.append("ok")
            elif c in ("M140", "M190"):
                self.alvo_cama = arg.get("S", 0)
                self.saida.append("ok")
            elif c == "G28":
                self.pos[:3] = [0, 0, 0]
                self.saida.append("ok")
            elif c in ("G0", "G1"):
                for i, e in enumerate("XYZE"):
                    if e in arg:
                        self.pos[i] = arg[e]
                fora = self.pos[0] > self.mesa[0] + 5 or self.pos[1] > self.mesa[1] + 5 or self.pos[2] > self.mesa[2] or min(self.pos[:3]) < -5
                self.saida.append("echo:Movimento fora da mesa ignorado" if fora else "ok")
            elif c == "M114":
                self.saida += ["X:%.2f Y:%.2f Z:%.2f E:%.2f" % tuple(self.pos), "ok"]
            elif c == "M119":
                self.saida += ["x_min: open", "y_min: open", "z_min: open", "ok"]
            elif c == "M503":
                self.saida += ["echo: G21", "echo: M92 X80 Y80 Z400 E95", "ok"]
            elif c == "M211":
                self.saida += ["echo:Soft endstops: On  Min: X0 Y0 Z0  Max: X%s Y%s Z%s"%tuple(self.mesa), "ok"]
            elif c == "M112":
                self.parada, self.alvo_bico, self.alvo_cama = True, 0, 0
                self.saida.append("Error:Printer halted. kill() called!")
            elif c == "M999":
                self.parada = False
                self.saida.append("ok")
            else:
                self.saida.append("ok")
        return len(texto)

    def ler_linhas(self):
        self._passar()
        s, self.saida = self.saida, []
        return s

    def fechar(self):
        pass


# ======================================================================= conexão + envio de G-code (uma por vez)
class Conexao:
    def __init__(self):
        self.porta, self.info, self.log = None, {}, []
        self.trab = None
        self.job_text = ""
        self.job_test = None
        self.journal = None
        self.estado = dict(imprimindo=False, pausado=False, linha=0, total=0, arquivo="", inicio=0, bico="", cama="", z=0.0, camada=0, erro_diario="", checkpoint_confirmadas=None)
        self.trava = threading.RLock()
        self._stop_poll = threading.Event()
        self._stream_uncertain = False
        self._native_active=False
        self._native_stream=None

    def _log(self, s):
        self.log.append(time.strftime("%H:%M:%S ") + s)
        self.log = self.log[-300:]

    def conectar(self, porta, baud=115200, mesa=(220, 220, 250)):
        if getattr(self,"_frame_usb_stop_pending",False):raise RuntimeError("aguarde a conclusão da parada USB anterior")
        self.desconectar()
        self._stream_uncertain = False
        self.estado.pop('erro_stream_serial', None)
        try:
            if porta == "VIRTUAL":
                self.porta, self.info = Virtual(mesa), dict(porta="VIRTUAL", firmware="Marlin (virtual)", modelo="Impressora Virtual")
            else:
                self.porta, self.info = SW.Porta(porta, int(baud)), dict(porta=porta, baud=baud)
                self.porta.esperar(lambda l: "start" in l.lower(), 3)
            self._log("conectado em %s" % porta)
            r = self.comando("M115", 4)
            if porta!="VIRTUAL" and not SW.valid_ack(r):
                raise RuntimeError("Porta abriu, mas o firmware não confirmou M115. Confira cabo, velocidade e modelo.")
            identity = ler_m115(r)
            self.info.update({k: v for k, v in identity.items() if v or k.startswith("firmware_") or k == "m115_ack"})
        except Exception:
            self.desconectar()
            raise
        self._stop_poll = threading.Event()
        threading.Thread(target=self._vigiar_temp, args=(self.porta, self._stop_poll), daemon=True).start()
        return self.info

    def desconectar(self):
        if self._native_active:raise RuntimeError("Aguarde o encerramento USB direto.")
        self._stop_poll.set()
        with self.trava:
            if self.porta:
                try:
                    self.porta.fechar()
                except OSError:
                    pass
            self.porta, self.info = None, {}
        self.estado.update(imprimindo=False, pausado=False, pausa_confirmada=False)

    def comando(self, linha, espera=3.0, *, expected_port=None):
        porta = self.porta
        if not porta:
            raise RuntimeError("nenhuma impressora conectada")
        linha = linha.strip()
        if not linha or "\r" in linha or "\n" in linha:
            raise ValueError("Envie um único comando serial não vazio por vez.")
        if not math.isfinite(espera) or not 0 < espera <= 300:
            raise ValueError("Tempo de espera serial inválido.")
        with self.trava:
            if self._native_active:raise RuntimeError("Spooler USB direto é dono exclusivo da porta.")
            dedicated=(getattr(self,"job_test",None) or {}).get("moldura_pos_flash")
            if expected_port is None and (getattr(self,"_frame_usb_stop_pending",False) or (dedicated and (self.estado["imprimindo"] or (self.trab and self.trab.is_alive())))) and linha.upper() not in ("M105","M114","M115","M119","M211","M503"):
                raise RuntimeError("envio USB dedicado em execução ou parada: comandos manuais ativos bloqueados")
            if self.porta is not porta or (expected_port is not None and porta is not expected_port):
                raise RuntimeError("A conexão mudou antes do envio.")
            if self._stream_uncertain:
                raise RuntimeError("Fluxo serial sem correlação; pare pelo painel se necessário e reconecte somente quando seguro.")
            # Never carry a delayed reply into a new request. A temperature
            # report can arrive unsolicited; all other late ACK/payloads
            # indicate that command boundaries are not reliable.
            for late in porta.ler_linhas():
                self._log("<< [fora da solicitação] " + late)
                self._temp(late)
                if not SR.thermal(late) and (SW.is_ack(late) or SW.is_failure(late) or any(
                        SR.payload(q, late) for q in SR.QUERY if q != "M105")):
                    self._stream_uncertain = True
                    self.estado["erro_stream_serial"] = "Resposta atrasada antes do envio; reconexão segura necessária."
                    raise RuntimeError(self.estado["erro_stream_serial"])
            pacote = linha + "\n"
            n = porta.escrever(pacote)
            if n != len(pacote.encode("ascii", "replace")):
                self._stream_uncertain = True
                raise OSError("Escrita serial incompleta; comando não confirmado.")
            self._log(">> " + linha)
            fim, resposta = time.monotonic() + espera, SR.Response(linha)
            while time.monotonic() < fim:
                ls = porta.ler_linhas()
                for l in ls:
                    self._log("<< " + l)
                    self._temp(l)
                    resposta.feed(l)
                if resposta.done:
                    return resposta.lines
                time.sleep(0.01)
            self._stream_uncertain = True
            self.estado["erro_stream_serial"] = "Resposta sem correlação para " + linha.split()[0] + "; reconexão segura necessária."
            raise RuntimeError(self.estado["erro_stream_serial"])

    def _temp(self, l):
        m = re.search(r"T:([\d.]+)\s*/([\d.]+).*B:([\d.]+)\s*/([\d.]+)", l)
        if m:
            self.estado.update(bico="%s/%s" % (m.group(1), m.group(2)), cama="%s/%s" % (m.group(3), m.group(4)))

    def _vigiar_temp(self, porta, stop):
        while self.porta is porta and not stop.is_set():
            if not self._native_active and (not self.estado["imprimindo"] or self.estado["pausado"]):
                try:
                    self.comando("M105", 2, expected_port=porta)
                except Exception:
                    pass
            stop.wait(2)

    def imprimir(self, texto, nome="peça", teste=None):
        if getattr(self,"_frame_usb_stop_pending",False):raise RuntimeError("aguarde a conclusão da parada USB anterior")
        if self.estado["imprimindo"] or (self.trab and self.trab.is_alive()):
            raise RuntimeError("já está imprimindo ou encerrando envio")
        if not self.porta: raise RuntimeError("nenhuma impressora conectada")
        self.job_text, self.job_test = texto, teste
        linhas = [l.split(";")[0].strip() for l in texto.splitlines()]
        linhas = [l for l in linhas if l]
        from hashlib import sha256
        digest=sha256(texto.encode("utf8")).hexdigest()
        journal_info=dict(self.info,mesa3d_proveniencia_envio={"sha256_origem":digest,"sha256_envio":digest})
        job_id=self.journal.start(texto,nome,journal_info,len(linhas)) if self.journal and not isinstance(self.porta,Virtual) else None
        self.estado.update(imprimindo=True, pausado=False, linha=0, total=len(linhas), arquivo=nome, inicio=time.time(), camada=0, z=0.0, pausa_confirmada=False, erro_envio="", erro_diario="", checkpoint_confirmadas=0 if job_id else None)
        dedicated=bool(teste and teste.get("moldura_pos_flash"))
        args=(linhas,job_id,self.porta) if dedicated else (linhas,job_id)
        self.trab = threading.Thread(target=self._enviar, args=args, daemon=True)
        self.trab.start()

    def imprimir_direto(self, texto, nome, mesa, teste=None, compatibilidade_usb_sha256=None):
        """Only after direct owner selection and existing native preflight."""
        import usb_direto_r9 as USB
        with self.trava:
            if not self.porta or self.estado["imprimindo"] or (self.trab and self.trab.is_alive()) or self._stream_uncertain:
                raise RuntimeError("Conexão ociosa e sincronizada necessária.")
            if self.info.get("firmware")!="Marlin":
                raise RuntimeError("USB direto R9 requer Marlin identificado.")
            entries, audit, normalized=USB.plan(texto,mesa,dict(self.info),return_text=True)
            compat=audit['compatibilidade_usb']
            if compat['total_suprimidos'] and compatibilidade_usb_sha256!=compat['confirmacao_sha256']:
                raise ValueError('Confirme a pré-checagem USB e os M73 suprimidos antes do envio.')
            pinned=self.porta
            self.job_text,self.job_test=texto,teste
            self.estado.update(imprimindo=True,pausado=False,linha=0,total=len(entries),arquivo=nome,inicio=time.time(),camada=None,z=0.,fase_usb="preparando",protocolo_usb="Marlin numerado",sha256_usb=audit["sha256"],compatibilidade_usb=compat,erro_envio="",pausa_confirmada=False,cancelamento_termico={"confirmado":False,"detalhe":"Ainda não encerrado."},qualidade_fisica="nao_avaliada",telemetria=None)
            journal_info=dict(self.info,mesa3d_proveniencia_envio={"sha256_origem":compat["sha256_origem"],"sha256_envio":compat["sha256_normalizado"]})
            job_id=self.journal.start(normalized,nome,journal_info,len(entries)) if self.journal and not isinstance(pinned,Virtual) else None
            self._native_active=True
            last_saved=[0,time.monotonic()]
            def update(d):
                self.estado.update(d)
                if d.get("telemetria"):
                    t=d["telemetria"]
                    self.estado.update(bico=f'{t["nozzle"]["actual"]}/{t["nozzle"]["target"]}',cama=f'{t["bed"]["actual"]}/{t["bed"]["target"]}')
                q=self.estado.get("linha",0)
                if job_id and q!=last_saved[0] and (q%25==0 or time.monotonic()-last_saved[1]>=5):
                    try:self.journal.progress(job_id,q,"sending");last_saved[:]=[q,time.monotonic()]
                    except Exception as e:self.estado["erro_diario"]=str(e)
            stream=USB.NativeStream(pinned,lambda:self.porta is pinned and self._native_active,update,self._log)
            self._native_stream=stream
            def work():
                try:stream.run(entries)
                finally:
                    self._stream_uncertain=not stream.synced or stream.pending
                    if job_id:
                        try:self.journal.progress(job_id,self.estado["linha"],"sent" if self.estado["fase_usb"]=="controlador_concluiu" else "interrupted")
                        except Exception as e:self.estado["erro_diario"]=str(e)
                    self._native_active=False
            self.trab=threading.Thread(target=work,daemon=True)
            self.trab.start()

    def _enviar(self, linhas, job_id=None, pinned_port=None):
        last_saved = 0
        last_attempt = time.monotonic()
        def checkpoint(n,status='sending'):
            nonlocal last_saved, last_attempt
            if job_id:
                last_attempt = time.monotonic()
                try:
                    self.journal.progress(job_id,n,status)
                    last_saved = n
                    self.estado.update(checkpoint_confirmadas=n, erro_diario="")
                except Exception as e:
                    # Keep printing as before, but never hide a failed recovery write.
                    self.estado["erro_diario"] = "Diário de recuperação não atualizado; confira o histórico antes de qualquer recuperação: "+str(e)
                    self._log(self.estado["erro_diario"])
        rapido = isinstance(self.porta, Virtual)
        for i, l in enumerate(linhas):
            if self.estado["pausado"] and self.estado["imprimindo"] and job_id and last_saved != self.estado["linha"]:
                checkpoint(self.estado["linha"])
            while self.estado["pausado"] and self.estado["imprimindo"]:
                self.estado["pausa_confirmada"] = True
                time.sleep(0.2)
            self.estado["pausa_confirmada"] = False
            if pinned_port is not None and self.porta is not pinned_port:
                self.estado["erro_envio"]="Conexão da moldura mudou; transporte interrompido."
                break
            if not self.estado["imprimindo"] or not self.porta:
                break
            m = re.search(r"\bZ([\d.]+)", l)
            if m and l.startswith(("G0", "G1")):
                z = float(m.group(1))
                if z > self.estado["z"] + 1e-6:
                    self.estado["camada"] += 1
                self.estado["z"] = z
            try:
                if pinned_port is not None:
                    # Do not issue the next command to a replacement port. Thermal waits can take several minutes.
                    cmd=l.split()[0].upper()
                    limit=300 if cmd in ("M109","M190") else 120 if cmd in ("G28","M400") else 30
                    resposta=self.comando(l,limit,expected_port=pinned_port)
                else:
                    resposta = self.comando(l, 30)
                if not SW.valid_ack(resposta):
                    raise RuntimeError("resposta sem confirmação válida; envio interrompido")
            except Exception as e:
                self.estado["erro_envio"] = str(e)
                self._log("parou: %s" % e)
                break
            self.estado["linha"] = i + 1
            if job_id and ((i+1)%25==0 or time.monotonic()-last_attempt>=5):checkpoint(i+1)
            if rapido:
                time.sleep(0.004)
        if pinned_port is not None and self.estado["erro_envio"]:
            with self.trava:
                if self.porta is pinned_port:
                    self._cancelar_termico()
                else:
                    self.estado["cancelamento_termico"]={"confirmado":False,"detalhe":"Conexão mudou; confira aquecimento e segurança no painel físico."}
        checkpoint(self.estado['linha'],'sent' if self.estado['linha']==len(linhas) else 'interrupted')
        self.estado.update(imprimindo=False, pausado=False, pausa_confirmada=False)
        self._log("fim do envio (%d de %d linhas)" % (self.estado["linha"], self.estado["total"]))

    def pausar(self, sim=True):
        if self._native_active:
            if sim:self._native_stream.pause.set()
            else:self._native_stream.pause.clear()
            self.estado["pausado"]=bool(sim);return
        self.estado["pausado"] = bool(sim)
        if not sim: self.estado["pausa_confirmada"] = False

    def cancelar(self, *, expected_port=None):
        if self._native_active:
            if expected_port is None or self.porta is expected_port:
                self.estado["fase_usb"]="cancelamento_solicitado";self._native_stream.cancel.set()
            return
        if expected_port is None:
            self.estado["imprimindo"] = False
            with self.trava:self._cancelar_termico()
            return
        with self.trava:
            if self.porta is not expected_port:return
            self.estado["imprimindo"] = False
            self._cancelar_termico()

    def _cancelar_termico(self):
        self.estado["cancelamento_termico"] = {"confirmado":False,"detalhe":"Não há confirmação de alvos térmicos zerados."}
        if not self.porta:
            return
        errors=[]
        port=self.porta
        for c in ("M104 S0", "M140 S0", "M107"):
            try:
                if not SW.valid_ack(self.comando(c, 4, expected_port=port)):
                    errors.append(c.split()[0]+": sem ACK válido")
            except Exception as exc:
                errors.append(c.split()[0]+": "+str(exc))
                if self._stream_uncertain or self.porta is not port:
                    break
        try:
            if self._stream_uncertain or self.porta is not port:
                raise RuntimeError("Fluxo incerto; verifique e desligue os aquecedores pelo painel físico.")
            rows=self.comando("M105",5,expected_port=port)
            targets=[]
            for row in rows:
                m=re.search(r"T(?:0)?:\s*[-+\d.]+\s*/\s*([-+\d.]+).*B:\s*[-+\d.]+\s*/\s*([-+\d.]+)",row)
                if m and SW.is_ack(row):
                    targets.append(tuple(map(float,m.groups())))
            if not SW.valid_ack(rows) or targets!=[(0.,0.)]:
                raise RuntimeError("M105 não confirmou alvos de bico e cama zerados.")
            self.estado["cancelamento_termico"] = {"confirmado":True,"detalhe":"Alvos bico/cama reportados como zero por M105; máquina ainda pode estar quente.","erros_comando":errors}
        except Exception as exc:
            self.estado["cancelamento_termico"] = {"confirmado":False,"detalhe":str(exc)+" Confira temperatura e alvos no painel físico; não abandone equipamento quente.","erros_comando":errors}

    def emergencia(self):
        if self._native_active:
            self.estado["fase_usb"]="emergencia_solicitada";self._native_stream.kill.set();return
        self.estado["imprimindo"] = False
        if self.porta:
            self.porta.escrever("M112\n")
            self._log(">> M112 (PARADA DE EMERGÊNCIA)")

    def situacao(self):
        e = dict(self.estado)
        e["teste_guiado"] = self.job_test
        e["conectado"] = bool(self.porta)
        e["info"] = self.info
        e["log"] = self.log[-40:]
        if e["imprimindo"] and e["linha"]:
            gasto = time.time() - e["inicio"]
            e["falta_s"] = round(gasto / e["linha"] * (e["total"] - e["linha"]))
        return e
