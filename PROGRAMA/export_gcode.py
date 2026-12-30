# -*- coding: utf-8 -*-
"""Confirmada exportação local de G-code, sem comunicação com impressoras."""
import ctypes
import hashlib
import os
from pathlib import Path
import re
import sys
import unicodedata
import uuid

SIM_MARK = "; MESA3D_SIMULACAO_NAO_IMPRIMIR"
MAX_BYTES = 40_000_000
_WINDOWS_RESERVED = {"CON", "PRN", "AUX", "NUL", *("COM%d" % i for i in range(1, 10)), *("LPT%d" % i for i in range(1, 10))}


def _windows_downloads():
    # FOLDERID_Downloads, honors Windows user relocation/OneDrive.
    from ctypes import wintypes

    class GUID(ctypes.Structure):
        _fields_ = [("Data1", wintypes.DWORD), ("Data2", wintypes.WORD),
                    ("Data3", wintypes.WORD), ("Data4", ctypes.c_ubyte * 8)]

    guid = GUID.from_buffer_copy(uuid.UUID("374DE290-123F-4565-9164-39C4925E467B").bytes_le)
    result = ctypes.c_void_p()
    shell = ctypes.WinDLL("shell32", use_last_error=True)
    ole = ctypes.WinDLL("ole32")
    shell.SHGetKnownFolderPath.argtypes = [
        ctypes.POINTER(GUID), wintypes.DWORD, wintypes.HANDLE, ctypes.POINTER(ctypes.c_void_p)
    ]
    shell.SHGetKnownFolderPath.restype = ctypes.c_long
    ole.CoTaskMemFree.argtypes = [ctypes.c_void_p]
    try:
        hr = shell.SHGetKnownFolderPath(ctypes.byref(guid), 0, None, ctypes.byref(result))
        if hr != 0 or not result.value:
            raise OSError("Não foi possível localizar a pasta Downloads do Windows (0x%08x)." % (hr & 0xffffffff))
        return Path(ctypes.wstring_at(result.value))
    finally:
        if result.value:
            ole.CoTaskMemFree(result)


def downloads_folder():
    if sys.platform == "win32":
        return _windows_downloads()
    home = Path.home()
    if sys.platform.startswith("linux"):
        config = Path(os.environ.get("XDG_CONFIG_HOME", str(home / ".config"))) / "user-dirs.dirs"
        if config.is_file():
            for line in config.read_text(encoding="utf-8").splitlines():
                match = re.fullmatch(r'\s*XDG_DOWNLOAD_DIR="([^"\n]*)"\s*', line)
                if match:
                    value = match.group(1)
                    if value == "$HOME":
                        return home
                    if value.startswith("$HOME/"):
                        return home / value[6:]
                    if Path(value).is_absolute() and "$" not in value:
                        return Path(value)
                    raise ValueError("Pasta Downloads XDG não reconhecida.")
    return home / "Downloads"


def _name(value):
    if not isinstance(value, str) or not value:
        raise ValueError("Informe um nome para o G-code.")
    value = unicodedata.normalize("NFC", value)
    # Reject paths, rather than rewriting them into a different name.
    if any(c in value for c in '/\\:<>|?*"') or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError("Nome de arquivo inválido; não informe caminhos.")
    stem = value[:-6] if value.lower().endswith(".gcode") else value
    stem = stem.strip(" .")
    if not stem or stem.split(".")[0].upper() in _WINDOWS_RESERVED or len(stem.encode("utf-8")) > 180:
        raise ValueError("Nome G-code inválido ou muito longo.")
    return stem


def _digest(path):
    h = hashlib.sha256()
    length = 0
    with path.open("rb") as reader:
        while True:
            block = reader.read(1024 * 1024)
            if not block:
                break
            length += len(block)
            h.update(block)
    return length, h.hexdigest()


def export_gcode(request, folder=None):
    """Only exports bytes; does not inspect/activate hardware or execute G-code."""
    if not isinstance(request, dict):
        raise ValueError("Solicitação de exportação inválida.")
    stem = _name(request.get("nome"))
    text = request.get("texto_gcode")
    if not isinstance(text, str) or not text.strip() or "\x00" in text:
        raise ValueError("G-code vazio ou inválido.")
    if SIM_MARK in text:
        raise ValueError("Prévia experimental não pode ser exportada.")
    data = text.encode("utf-8")
    if len(data) > MAX_BYTES:
        raise ValueError("G-code excede 40 MB.")
    expected = hashlib.sha256(data).hexdigest()
    reported = request.get("sha256")
    if not isinstance(reported, str) or not re.fullmatch(r"[0-9a-fA-F]{64}", reported) or reported.lower() != expected:
        raise ValueError("O hash do conteúdo não corresponde; exportação cancelada.")
    return _write_verified(data, stem, ".gcode", folder)


CATALOG_STL = {
    "labirinto": "labirinto.stl",
    "rolamento": "rolamento.stl",
    "piramide": "piramide.stl",
    "cupula": "cupula.stl",
}


def export_catalog_stl(request, catalog_dir, folder=None):
    """Export only one of the four official fixed catalog entries, as original bytes."""
    if not isinstance(request, dict):
        raise ValueError("Solicitação STL inválida.")
    model = request.get("id")
    if not isinstance(model, str) or model not in CATALOG_STL:
        raise ValueError("Modelo STL não pertence ao catálogo de quatro peças.")
    name = CATALOG_STL[model]
    catalog = Path(catalog_dir).resolve(strict=True)
    source = catalog / name
    if source.is_symlink() or not source.is_file() or source.resolve().parent != catalog:
        raise ValueError("STL original do catálogo indisponível.")
    if not 0 < source.stat().st_size <= MAX_BYTES:
        raise ValueError("STL do catálogo vazio ou grande demais.")
    data = source.read_bytes()
    if not 0 < len(data) <= MAX_BYTES:
        raise ValueError("STL do catálogo vazio ou grande demais.")
    result = _write_verified(data, name[:-4], ".stl", folder)
    result["id"] = model
    return result


def _write_verified(data, stem, extension, folder):
    expected = hashlib.sha256(data).hexdigest()
    base = Path(folder) if folder is not None else downloads_folder()
    if not base.is_absolute() or not base.is_dir():
        raise OSError("A pasta Downloads resolvida não está disponível: %s" % base)
    base = base.resolve(strict=True)
    for count in range(10000):
        suffix = "" if count == 0 else " (%d)" % count
        target = base / (stem + suffix + extension)
        try:
            stream = target.open("xb")
        except FileExistsError:
            continue
        try:
            with stream:
                stream.write(data)
                stream.flush()
                os.fsync(stream.fileno())
            size, digest = _digest(target)
            if size != len(data) or digest != expected:
                raise OSError("Falha ao confirmar os bytes gravados.")
        except Exception:
            # Do not falsely confirm or overwrite a later file on failure.
            # A partial file, if present, is deliberately retained for diagnosis.
            raise OSError("Exportação não confirmada: %s" % target)
        return {"ok": True, "caminho": str(target), "nome": target.name, "bytes": size, "sha256": digest}
    raise OSError("Não foi possível reservar um nome de arquivo exclusivo.")
