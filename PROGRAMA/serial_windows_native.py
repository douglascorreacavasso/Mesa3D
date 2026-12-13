# -*- coding: utf-8 -*-
"""Porta serial no Windows SEM biblioteca instalada (só ctypes + winreg). Escrito pelo Claude em 02/12/2026 (infraestrutura).

Por quê: o .venv não tem o pyserial e baixar pacote precisa do OK do doug. Este arquivo faz o mínimo que o pyserial faz
(listar portas com fabricante/VID/PID, abrir, ler e escrever linhas) usando as mesmas chamadas do Windows.
Usado pela Impressora 3D (achar e conversar com a impressora) e pelo OS - Olha Sonar (Arduino do radar).
"""
import ctypes
import hashlib
import re
import time
import winreg
from ctypes import wintypes

k32 = ctypes.WinDLL("kernel32", use_last_error=True)
GENERIC_RW = 0x80000000 | 0x40000000
OPEN_EXISTING = 3
INVALID = ctypes.c_void_p(-1).value


class DCB(ctypes.Structure):
    _fields_ = [("DCBlength", wintypes.DWORD), ("BaudRate", wintypes.DWORD), ("flags", wintypes.DWORD),
                ("wReserved", wintypes.WORD), ("XonLim", wintypes.WORD), ("XoffLim", wintypes.WORD),
                ("ByteSize", ctypes.c_ubyte), ("Parity", ctypes.c_ubyte), ("StopBits", ctypes.c_ubyte),
                ("XonChar", ctypes.c_char), ("XoffChar", ctypes.c_char), ("ErrorChar", ctypes.c_char),
                ("EofChar", ctypes.c_char), ("EvtChar", ctypes.c_char), ("wReserved1", wintypes.WORD)]


class TIMEOUTS(ctypes.Structure):
    _fields_ = [(n, wintypes.DWORD) for n in ("ReadIntervalTimeout", "ReadTotalTimeoutMultiplier", "ReadTotalTimeoutConstant",
                                               "WriteTotalTimeoutMultiplier", "WriteTotalTimeoutConstant")]


k32.CreateFileW.restype = wintypes.HANDLE
k32.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
k32.ReadFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
k32.WriteFile.argtypes = [wintypes.HANDLE, ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(wintypes.DWORD), ctypes.c_void_p]
k32.CloseHandle.argtypes = [wintypes.HANDLE]
k32.GetCommState.argtypes = [wintypes.HANDLE, ctypes.POINTER(DCB)]
k32.SetCommState.argtypes = [wintypes.HANDLE, ctypes.POINTER(DCB)]
k32.BuildCommDCBW.argtypes = [wintypes.LPCWSTR, ctypes.POINTER(DCB)]
k32.SetCommTimeouts.argtypes = [wintypes.HANDLE, ctypes.POINTER(TIMEOUTS)]
k32.PurgeComm.argtypes = [wintypes.HANDLE, wintypes.DWORD]
k32.EscapeCommFunction.argtypes = [wintypes.HANDLE, wintypes.DWORD]

# Placas USB-serial conhecidas (VID:PID). Tabela juntada das listas públicas de OctoPrint, Printrun, Arduino IDE e Klipper.
USB_CONHECIDOS = {
    "2341": "Arduino (placa original)", "2A03": "Arduino (placa original)", "1A86": "CH340/CH341 (Arduino clone, Creality, Anycubic, Elegoo, Sovol)",
    "0403": "FTDI (Arduino antigo, RAMPS, impressoras antigas)", "10C4": "CP210x Silicon Labs (Flashforge, Artillery, Tronxy, ESP32)",
    "2C99": "Prusa Research (MK3/MK4/MINI/XL)", "1D50": "Klipper / Marlin em placa STM32 (código aberto)", "0483": "STM32 (SKR, Creality 4.2.x, BTT)",
    "1EAF": "Maple/STM32 (Marlin)", "16D0": "Ultimaker", "27B1": "Ultimaker", "2E8A": "Raspberry Pi Pico / RP2040", "03EB": "Atmel/Microchip (Duet antigo, Due)",
    "1D6B": "Linux gadget (Raspberry/Octo)", "303A": "Espressif ESP32-S2/S3", "239A": "Adafruit", "2B04": "Particle", "28E9": "GigaDevice (placas Creality novas)",
    "2FE3": "BTT/Bigtreetech (alguns)", "1FC9": "NXP LPC (SKR 1.3/1.4)", "3343": "Anycubic Kobra (alguns)",
}
IMPRESSORA_PROVAVEL = {"2C99", "1D50", "0483", "1EAF", "16D0", "27B1", "1FC9", "28E9", "2FE3", "3343"}


def listar_portas():
    """[{porta, nome, vid, pid, fabricante, provavel}] lidos do registro do Windows (sem abrir nenhuma porta)."""
    portas = {}
    instancias = {}
    try:
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DEVICEMAP\SERIALCOMM") as k:
            i = 0
            while True:
                try:
                    _, valor, _ = winreg.EnumValue(k, i)
                except OSError:
                    break
                portas[str(valor)] = {"porta": str(valor), "nome": "", "vid": "", "pid": "", "fabricante": "porta serial", "provavel": ""}
                i += 1
    except OSError:
        pass
    for raiz in (r"SYSTEM\CurrentControlSet\Enum\USB", r"SYSTEM\CurrentControlSet\Enum\FTDIBUS"):
        try:
            usb = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, raiz)
        except OSError:
            continue
        for i in range(4000):
            try:
                disp = winreg.EnumKey(usb, i)
            except OSError:
                break
            m = re.search(r"VID_([0-9A-F]{4}).*PID_([0-9A-F]{4})", disp.upper())
            try:
                kd = winreg.OpenKey(usb, disp)
            except OSError:
                continue
            for j in range(50):
                try:
                    inst = winreg.EnumKey(kd, j)
                except OSError:
                    break
                try:
                    with winreg.OpenKey(kd, inst + r"\Device Parameters") as kp:
                        nome_porta = winreg.QueryValueEx(kp, "PortName")[0]
                except OSError:
                    continue
                if nome_porta not in portas:
                    continue
                try:
                    with winreg.OpenKey(kd, inst) as ki:
                        amigo = winreg.QueryValueEx(ki, "FriendlyName")[0]
                except OSError:
                    amigo = ""
                vid, pid = (m.group(1), m.group(2)) if m else ("", "")
                p = portas[nome_porta]
                # Registry instance is OS evidence, not a hardware serial or proof of identity.
                digest = hashlib.sha256('\\'.join((raiz, disp, inst)).casefold().encode('utf-8')).hexdigest()
                instancias.setdefault(nome_porta, set()).add(digest)
                p.update(nome=amigo, vid=vid, pid=pid, fabricante=USB_CONHECIDOS.get(vid, p["fabricante"]),
                         provavel="impressora" if vid in IMPRESSORA_PROVAVEL else ("arduino" if vid in ("2341", "2A03") else ""))
    for porta, ids in instancias.items():
        if len(ids) == 1:
            portas[porta]['instancia_usb_sha256'] = next(iter(ids))
    return sorted(portas.values(), key=lambda p: int(re.sub(r"\D", "", p["porta"]) or 0))


class Porta:
    """Porta COM aberta. ler_linhas() não trava (devolve o que chegou)."""

    def __init__(self, nome, baud=115200, reset=True):
        self.nome, self.baud, self._buf = nome, baud, b""
        self.h = k32.CreateFileW("\\\\.\\" + nome, GENERIC_RW, 0, None, OPEN_EXISTING, 0, None)
        if self.h in (None, INVALID):
            raise OSError("não abriu %s (ocupada por outro programa ou desconectada) erro %d" % (nome, ctypes.get_last_error()))
        dcb = DCB()
        dcb.DCBlength = ctypes.sizeof(DCB)
        k32.GetCommState(self.h, ctypes.byref(dcb))
        if not k32.BuildCommDCBW("baud=%d parity=N data=8 stop=1 dtr=on rts=on" % baud, ctypes.byref(dcb)) or not k32.SetCommState(self.h, ctypes.byref(dcb)):
            self.fechar()
            raise OSError("%s não aceitou %d baud" % (nome, baud))
        t = TIMEOUTS(0xFFFFFFFF, 0, 0, 0, 2000)
        k32.SetCommTimeouts(self.h, ctypes.byref(t))
        if reset:                                   # DTR baixo e alto = reinicia a placa (igual Arduino IDE e OctoPrint)
            k32.EscapeCommFunction(self.h, 6)       # CLRDTR
            time.sleep(0.1)
            k32.EscapeCommFunction(self.h, 5)       # SETDTR
        k32.PurgeComm(self.h, 0x0008 | 0x0004)

    def escrever(self, texto):
        dados = texto.encode("ascii", "replace") if isinstance(texto, str) else texto
        n = wintypes.DWORD(0)
        if not k32.WriteFile(self.h, dados, len(dados), ctypes.byref(n), None):
            raise OSError("Falha de escrita em %s: erro %d" % (self.nome, ctypes.get_last_error()))
        if n.value != len(dados):
            raise OSError("Escrita serial incompleta em %s (%d/%d bytes)" % (self.nome, n.value, len(dados)))
        return n.value

    def ler(self):
        buf = ctypes.create_string_buffer(4096)
        n = wintypes.DWORD(0)
        if not k32.ReadFile(self.h, buf, 4096, ctypes.byref(n), None):
            raise OSError("%s desconectou" % self.nome)
        return buf.raw[:n.value]

    def ler_linhas(self):
        self._buf += self.ler()
        *linhas, self._buf = self._buf.split(b"\n")
        return [l.decode("utf-8", "replace").strip("\r") for l in linhas]

    def esperar(self, condicao, segundos):
        """Lê até `condicao(linha)` ser verdadeira ou o tempo acabar. Devolve todas as linhas lidas."""
        fim, todas = time.time() + segundos, []
        while time.time() < fim:
            ls = self.ler_linhas()
            todas += ls
            if any(condicao(l) for l in ls):
                break
            time.sleep(0.03)
        return todas

    def fechar(self):
        if self.h not in (None, INVALID):
            k32.CloseHandle(self.h)
        self.h = None
