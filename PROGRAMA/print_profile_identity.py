"""Validate the browser's expected native USB identity before an existing send.
No command, connection, storage or hardware operation is implemented here.
"""
import math
import re

def dimensions(v):
    return isinstance(v,(tuple,list)) and len(v)==3 and all(type(x) in (int,float) and math.isfinite(x) and x>0 for x in v)

def assert_expected(info,expected,detected):
    keys={"porta","baud","instancia_usb_sha256","firmware_declarado","modelo","mesa","perfil","units","cartesiano","conexao_confirmada_em"}
    if not isinstance(expected,dict) or set(expected)!=keys or expected["units"]!="mm" or expected["cartesiano"] is not True or not isinstance(expected["perfil"],str) or not expected["perfil"] or len(expected["perfil"])>250:
        raise ValueError("Confirmação cartesiana do perfil inválida; revise em Ferramentas.")
    port=expected["porta"]
    if not isinstance(port,str) or not re.fullmatch(r"COM[1-9]\d*",port,re.I):raise ValueError("Porta física inválida.")
    sha=expected["instancia_usb_sha256"]
    if not isinstance(sha,str) or not re.fullmatch(r"[a-fA-F0-9]{64}",sha):raise ValueError("Identidade USB ausente.")
    if info.get("firmware")!="Marlin" or info.get("m115_ack") is not True or info.get("firmware_conflito") is not False:
        raise ValueError("Identidade Marlin M115 atual não confirmada.")
    if type(expected["baud"]) is not int or expected["baud"]<=0 or type(expected["conexao_confirmada_em"]) not in (float,int) or not math.isfinite(expected["conexao_confirmada_em"]) or expected["conexao_confirmada_em"]<=0:
        raise ValueError("Sessão USB atual não confirmada.")
    for k in ("porta","baud","instancia_usb_sha256","firmware_declarado","conexao_confirmada_em"):
        if expected[k]!=info.get(k):raise ValueError("Identidade/sessão USB mudou: "+k+". Revise antes de enviar.")
    if not isinstance(expected["firmware_declarado"],str) or not expected["firmware_declarado"] or expected["modelo"]!=(info.get("modelo") or ""):
        raise ValueError("Declaração de modelo/firmware alterada.")
    if not dimensions(expected["mesa"]) or not dimensions(info.get("mesa_configurada")) or tuple(expected["mesa"])!=tuple(info["mesa_configurada"]):raise ValueError("Dimensões da conexão mudaram.")
    rows=[p for p in detected if isinstance(p,dict) and p.get("porta")==port]
    if len(rows)!=1 or rows[0].get("instancia_usb_sha256")!=sha:raise ValueError("Porta/instância USB não confirmada no inventário atual; envio bloqueado.")
    return True

def assert_ready(state,stream_uncertain=False):
    """Apply the new identity-bound print gate while MACHINE_LOCK is held."""
    if state.get("conectado") is not True or state.get("imprimindo") or stream_uncertain or state.get("erro_stream_serial") or state.get("stream_sincronizado") is False:
        raise ValueError("Conexão/fluxo USB ocioso e confirmado necessário.")
    ack,total=state.get("linha"),state.get("total")
    if state.get("pausado") or state.get("pausa_confirmada") or type(ack) is not int or type(total) is not int or not 0<=ack<=total:
        raise ValueError("Estado ACK inválido; revise a impressora.")
    phase=state.get("fase_usb") or ""
    if phase=="cancelado":
        if state.get("erro_envio") not in (None,"","Cancelamento solicitado."):raise ValueError("Falha no cancelamento; confirme a máquina.")
        if (state.get("cancelamento_termico") or {}).get("confirmado") is not True:raise ValueError("Parada térmica não confirmada.")
        return True
    if phase in ("erro","parada_nao_confirmada","cancelamento_solicitado","emergencia_solicitada") or state.get("erro_envio"):
        raise ValueError("Envio anterior não encerrado com segurança.")
    if phase=="controlador_concluiu" and not (total>0 and ack==total):raise ValueError("Conclusão ACK inconsistente.")
    if phase not in ("","ociosa","ocioso","controlador_concluiu") or (total>0 and ack!=total):
        raise ValueError("Envio anterior interrompido ou estado desconhecido. Revise a impressora.")
    return True
