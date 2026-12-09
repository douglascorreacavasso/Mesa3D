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
