"""Inventário explícito de dispositivos do Windows; jamais abre uma porta serial.

A classificação PnP é apenas evidência de dispositivo/driver, não identificação
de firmware, identidade física, compatibilidade nem autorização para conectar.
"""
import json
import os
import re
import subprocess
import sys

COM = re.compile(r"COM[1-9][0-9]*", re.I)
KNOWN_VIDS = {
    "2341", "2A03", "1A86", "0403", "10C4", "2C99", "1D50", "0483",
    "1EAF", "16D0", "27B1", "2E8A", "03EB", "1D6B", "303A", "239A",
    "2B04", "28E9", "2FE3", "1FC9", "3343",
}
_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)
$items = @(Get-PnpDevice -PresentOnly | Where-Object {
    $_.Class -eq 'Ports' -or $_.InstanceId -match '^(USB|FTDIBUS)\\VID_'
} | Select-Object Class,FriendlyName,Status,InstanceId)
ConvertTo-Json -InputObject $items -Compress
"""


def select_serial_target(data, ports, *, connected=None):
    """Only a present, explicitly selected COM may be opened, and never implicitly."""
    if data.get("confirmado") is not True:
        raise ValueError("Confirme a autorização para abrir a porta física selecionada.")
    port = str(data.get("porta") or "").upper()
    if not COM.fullmatch(port):
        raise ValueError("Selecione uma porta COM física antes de continuar.")
    if connected:
        raise ValueError("Desconecte a sessão atual antes dessa operação.")
    for candidate in ports:
        if str(candidate.get("porta", "")).upper() == port:
            return candidate
    raise ValueError("A porta selecionada não está mais presente no inventário do sistema.")


def classify_pnp(rows):
    """Filter present PnP data to candidate serial bridges; omit raw instance IDs."""
    if isinstance(rows, dict):
        rows = [rows]
    if not isinstance(rows, list):
        raise ValueError("Resposta PnP inválida.")
    devices = []
    seen = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        cls, name, status, instance = (
            str(row.get(key) or "") for key in ("Class", "FriendlyName", "Status", "InstanceId")
        )
        match = re.search(r"VID_([0-9A-F]{4}).*?PID_([0-9A-F]{4})", instance, re.I)
        vid, pid = (match[1].upper(), match[2].upper()) if match else ("", "")
        if cls.lower() != "ports" and vid not in KNOWN_VIDS:
            continue
        if instance in seen:
            continue
        seen.add(instance)
        devices.append({
            "nome": (name or "Dispositivo serial / ponte USB")[:180],
            "classe": cls[:60],
            "status": (status or "Desconhecido")[:50],
            "vid": vid, "pid": pid,
        })
    return devices


def deep_inventory(_data=None, *, platform=None, run=subprocess.run):
    """Read only PnP metadata. No COM handle, firmware command, driver installation or network scan."""
    if (sys.platform if platform is None else platform) != "win32":
        return {"suportado": False, "dispositivos": [], "aviso": "Inventário PnP profundo disponível apenas no Windows."}
    powershell = os.path.join(os.environ.get("SystemRoot", r"C:\Windows"),
                              "System32", "WindowsPowerShell", "v1.0", "powershell.exe")
    try:
        result = run(
            [powershell, "-NoLogo", "-NoProfile", "-NonInteractive", "-Command", _SCRIPT],
            capture_output=True, text=True, encoding="utf-8-sig", errors="replace",
            timeout=20, check=True, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return {"suportado": True, "dispositivos": classify_pnp(json.loads(result.stdout))}
    except subprocess.TimeoutExpired as exc:
        raise RuntimeError("Consulta PnP excedeu 20 s. Repita ou confira o Gerenciador de Dispositivos.") from exc
    except (OSError, subprocess.CalledProcessError, ValueError) as exc:
        raise RuntimeError("Não foi possível consultar o inventário PnP do Windows. Confira o Gerenciador de Dispositivos.") from exc
