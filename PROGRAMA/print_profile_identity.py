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
