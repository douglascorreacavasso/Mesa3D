"""Local installation library and consent-bound, read-only configuration capture.

No firmware image, readout, flashing, upgrade, fallback G-code, or configuration
restore is implemented. A settings report is not an MCU/EEPROM backup.
"""
import hashlib
import json
import os
import re
import secrets
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

# These are verified official *references*, not downloadable matched packages.
# A suggested board family or user-entered profile is never device proof.
REFERENCES = (
    {"id":"twotrees-blu3","titulo":"TwoTrees BLU-3 / BlueR — firmware oficial",
     "escopo":"A própria fabricante distingue modelo, revisão da placa e quantidade/tipo de drivers.",
     "url":"https://br.twotrees3d.com/pages/firmware-download",
     "motivo":"Identificadores físicos ainda não comprovados; nenhum pacote exato validado."},
    {"id":"makerbase-factory","titulo":"Makerbase Robin Nano V1.x — linha de fábrica",
     "escopo":"Fonte e históricos da família de fábrica, distintos da linha Marlin 2.x.",
     "url":"https://github.com/makerbase-mks/MKS-Robin-Nano-V1.X",
     "motivo":"A declaração de firmware Robin e os textos configuráveis da tela Sobre não comprovam revisão física nem variante instalada."},
    {"id":"makerbase-marlin","titulo":"Makerbase Robin Nano — Marlin 2.x (linha distinta)",
     "escopo":"Projeto de firmware para diversas revisões de placa; não é equivalência automática com a linha de fábrica.",
     "url":"https://github.com/makerbase-mks/Mks-Robin-Nano-Marlin2.0-Firmware",
     "motivo":"Não há prova de compatibilidade do pacote com o controlador, drivers, display e modelo conectados."},
)
APP_SOURCE = "https://github.com/douglascorreacavasso/Mesa3D"
READ_COMMANDS = ("M115", "M503")
_TOKENS = re.compile(r"(?:^|\s)(?:G21|M(?:92|200|201|203|204|205|206|301|304|420|851))(?=\s|$)", re.I)


def _busy(conn, state):
    worker = getattr(conn, "trab", None)
    return bool(state.get("imprimindo") or (worker and worker.is_alive()))


def _bounded_lines(lines):
    if not isinstance(lines, (list,tuple)) or len(lines)>2048 or any(not isinstance(x,str) or len(x)>4096 for x in lines):
        raise ValueError("Resposta serial exagerada ou inválida; captura interrompida.")
    result = list(lines)
    if len("\n".join(result).encode("utf-8")) > 262144:
        raise ValueError("Relatório excedeu 256 KiB; captura interrompida.")
    return result


def _digest(data):
    return hashlib.sha256(data).hexdigest()


class FirmwareLibrary:
    """One server instance. The caller serializes status/capture via machine lock."""
    def __init__(self, output_dir, parser, valid_ack, app_version):
        self.output_dir = Path(output_dir).resolve()
        self.parser = parser
        self.valid_ack = valid_ack
        self.app_version = app_version
        self._last_port = None
        self._token = ""

    def _session(self, conn):
        port = conn.porta
        if port is not self._last_port:
            self._last_port = port
            self._token = secrets.token_urlsafe(24) if port is not None else ""
        return self._token

    def status(self, conn):
        state = conn.situacao()
        info = state.get("info") or {}
        token = self._session(conn)
        physical = bool(conn.porta is not None and state.get("conectado") and info.get("porta") not in (None, "", "VIRTUAL"))
        busy = _busy(conn, state)
        declared = info.get("firmware_declarado") or info.get("versao") or ""
        device = {
            "porta": str(info.get("porta") or ""),
            "conectada_fisicamente": physical,
            "simulacao": bool(state.get("conectado") and info.get("porta")=="VIRTUAL"),
            "ocupada": busy,
            "firmware_declarado": str(declared),
            "firmware_familia": str(info.get("firmware_familia") or ""),
            "firmware_origem": str(info.get("firmware_origem") or ""),
            "modelo_declarado": str(info.get("modelo") or ""),
            "m115_ack": info.get("m115_ack") is True,
            "firmware_compatibilidade": str(info.get("firmware_compatibilidade") or "nao_identificada"),
            # A firmware identifier is not proof of PCB revision, MCU, drivers, display or printer model.
            "placa_revisao_verificada": None, "drivers_verificados": None,
            "display_verificado": None, "modelo_fisico_verificado": None,
        }
        return {
            "schema": "mesa3d.firmware_library.v1",
            "mesa3d": {"versao": self.app_version, "referencia": APP_SOURCE,
                       "pode_encerrar": not state.get("conectado") and not busy},
            "dispositivo": device,
            "sessao": token if physical else "",
            "pode_capturar": physical and not busy,
            "referencias": [dict(ref, estado="referencia_apenas", pacote_instalavel=False) for ref in REFERENCES],
            "pacotes_compativeis": [],
            "instalacao_firmware_habilitada": False,
            "bloqueio_firmware": ("Nenhum pacote oficial foi validado para a combinação exata de modelo físico, "
                                  "placa/revisão, MCU, drivers e display deste equipamento. Confirme no fabricante. "
                                  "A identificação serial não permite presumir compatibilidade."),
            "backup": {"comandos": list(READ_COMMANDS), "flash_binario": False, "restauravel": False},
            "idioma_painel": {"pt_confirmado":False, "nota":"Português não confirmado para a variante física. Confira apenas os idiomas disponíveis no menu existente; não atualize firmware só para idioma. Não foi localizado pacote independente oficial compatível.", "referencia":"https://github.com/makerbase-mks/MKS-Robin-Nano-Firmware/blob/b346a1f3b6d3296b8efee87e06c92da504b5c0c3/User/ui/draw_language.cpp#L89-L130"},
        }

    def _check(self, conn, snapshot, port):
        current = self.status(conn)
        if (conn.porta is not port or current["sessao"] != snapshot["sessao"] or
                current["dispositivo"]["porta"] != snapshot["dispositivo"]["porta"] or
                not current["pode_capturar"]):
            raise ValueError("Conexão alterada, simulada, ausente ou ocupada; nenhuma nova leitura autorizada.")

    def capture_settings(self, conn, data):
        if not isinstance(data,dict) or data.get("confirmado") is not True:
            raise ValueError("Autorize explicitamente somente a consulta M115 e M503.")
        notes = data.get("observacoes", {})
        if not isinstance(notes,dict) or any(key not in ("tipo_sobre","versao_sobre","placa_informada","drivers_informados") for key in notes):
            raise ValueError("Observações manuais inválidas.")
        if any(not isinstance(value,str) or len(value)>150 for value in notes.values()):
            raise ValueError("Cada observação manual deve ter até 150 caracteres.")
        notes = {key:value.strip() for key,value in notes.items() if value.strip()}
        snap = self.status(conn)
        if (not snap["pode_capturar"] or not snap["sessao"] or data.get("sessao") != snap["sessao"]
                or data.get("porta") != snap["dispositivo"]["porta"]):
            raise ValueError("Selecione a conexão física ociosa atual e confirme novamente.")
        port = conn.porta
        self._check(conn,snap,port)
        lines115 = _bounded_lines(conn.comando("M115", 5, expected_port=port))
        self._check(conn,snap,port)
        if not self.valid_ack(lines115):
            raise RuntimeError("M115 sem confirmação válida; nenhum arquivo criado.")
        identity = self.parser(lines115)
        declared = identity.get("firmware_declarado") or ""
        previous = snap["dispositivo"]["firmware_declarado"]
        if not declared or identity.get("firmware_conflito") or (previous and declared != previous):
            raise RuntimeError("Identidade ausente, contraditória ou alterada; M503 não enviado.")
        lines503 = _bounded_lines(conn.comando("M503", 12, expected_port=port))
        self._check(conn,snap,port)
        if not self.valid_ack(lines503) or not any(_TOKENS.search(line) for line in lines503):
            raise RuntimeError("M503 não devolveu relatório de parâmetros reconhecível e confirmado; nenhum arquivo criado.")
        created = datetime.now(timezone.utc)
        name = created.strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:12]
        parent = self.output_dir / "Firmware_Configuracoes"
        parent.mkdir(parents=True, exist_ok=True)
        # Refuse a symlink/redirection outside the fixed export root.
        if parent.resolve() != self.output_dir / "Firmware_Configuracoes":
            raise ValueError("Destino local de exportação não está dentro da pasta autorizada.")
        target = parent / name
        metadata = {
            "schema":"mesa3d.readonly_settings_capture.v1",
            "criado_utc":created.isoformat(),
            "porta":snap["dispositivo"]["porta"],
            "identidade_declarada":identity,
            "observacoes_operador_nao_verificadas":notes,
            "relatorio_m115":lines115,
            "relatorio_m503_sha256":_digest(("\n".join(lines503)+"\n").encode("utf-8")),
            "comandos_consulta":list(READ_COMMANDS), "backup_flash_binario":False,
            "backup_eeprom_completo":False,"restauracao_automatica":False,
            "firmware_pacote_validado":False,
            "escopo":"Relatório de parâmetros retornado à sessão atual; não prova que todos os valores persistentes foram lidos.",
        }
        header=("MESA3D - RELATORIO M503 SOMENTE PARA CONSULTA\n"
                "NAO IMPORTAR COMO G-CODE, NAO REENVIAR, NAO RESTAURAR AUTOMATICAMENTE.\n"
                "Configuração reportada, não imagem binária de firmware ou EEPROM.\n\n")
        files={
            "identidade.json":json.dumps(metadata,ensure_ascii=False,indent=2).encode("utf-8"),
            "configuracao_M503.txt":(header + "\n".join(lines503) + "\n").encode("utf-8"),
            "LEIA_ME.txt":("Captura local de leitura M115 + M503.\n"
                           "Não é firmware, flash, dump EEPROM completo, pacote instalável ou restauração.\n"
                           "Valores e capacidades são relatados pelo equipamento, não homologados.\n"
                           "Não reaplicar os comandos listados. Consulte fabricante, versão e hardware exatos.\n").encode("utf-8"),
        }
        manifest={key:{"sha256":_digest(value),"bytes":len(value)} for key,value in files.items()}
        files["manifesto.json"]=json.dumps({"schema":"mesa3d.settings_manifest.v1","arquivos":manifest},indent=2).encode("utf-8")
        # Generate only in an exclusive temporary directory. Publish complete set atomically.
        with tempfile.TemporaryDirectory(prefix=".mesa3d-captura-", dir=str(parent)) as staged:
            stage=Path(staged)
            for key,value in files.items():
                with (stage/key).open("xb") as stream:
                    stream.write(value)
            for key,value in files.items():
                if _digest((stage/key).read_bytes()) != _digest(value):
                    raise RuntimeError("Falha de integridade da cópia; pacote não publicado.")
            if target.exists():
                raise RuntimeError("Nome de exportação já existente; nada sobrescrito.")
            os.rename(stage, target)
        prefix="/saida/Firmware_Configuracoes/"+name+"/"
        return {
            "ok":True, "pasta":str(target), "flash_binario":False, "restauravel":False,
            "firmware_declarado":declared,
            "arquivos":[{"nome":key,"sha256":_digest(value),"bytes":len(value),"href":prefix+key}
                        for key,value in files.items()],
        }
