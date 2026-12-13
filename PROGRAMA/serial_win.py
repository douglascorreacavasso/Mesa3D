"""Adaptador serial: Windows nativo; outros sistemas sem USB até instalar integração."""
import os
if os.name == "nt":
    from serial_windows_native import Porta, listar_portas
else:
    def listar_portas():
        return []
    class Porta:
        def __init__(self, *args, **kwargs):
            raise RuntimeError("USB físico disponível somente no Windows nesta versão.")

# Shared response classification for setup, discovery and print streaming.
import re

_ACK = re.compile(r'^ok(?:\s|$)', re.IGNORECASE)
_FAILURE = re.compile(r'^(?:error\b|resend\b|rs(?:\s|:|$)|!!|echo:\s*(?:unknown command\b|error\b))', re.IGNORECASE)

def is_ack(line):
    return bool(_ACK.match(str(line).strip()))

def is_failure(line):
    return bool(_FAILURE.match(str(line).strip()))

def valid_ack(lines):
    return any(is_ack(line) for line in lines) and not any(is_failure(line) for line in lines)
