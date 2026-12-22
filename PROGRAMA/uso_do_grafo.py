# -*- coding: utf-8 -*-
"""Atalho do grafo de aprendizado para ligar num programa com uma linha por ponto de decisão.

    uso = UsoDoGrafo(pasta_de_dados / "grafo-aprendizado.sqlite", "Mesa3D")
    uso.passo("fatiar", True)                 # parte sozinho do último estado gravado
    uso.passo("correcao:z_offset", False, origem="sintoma:aderencia", destino="piorou")
    uso.sugerir()                             # próximos passos que mais deram certo
    uso.exportar_mnemos()

`passo` nunca levanta erro: aprender não pode derrubar a operação que o usuário pediu.
O banco é aberto e fechado a cada chamada, então serve para qualquer fio do programa.
"""
from contextlib import contextmanager

try:
    from .grafo_aprendizado import GrafoAprendizado
except ImportError:
    from grafo_aprendizado import GrafoAprendizado

INICIO = "inicio"


class UsoDoGrafo:
    def __init__(self, caminho, projeto):
        self.caminho, self.projeto = caminho, projeto

    @contextmanager
    def grafo(self):
        g = GrafoAprendizado(self.caminho, self.projeto)
        try:
            yield g
        finally:
            g.fechar()

    @staticmethod
    def _estado(g):
        arestas = g.arestas()
        return max(arestas, key=lambda a: a["ultimo"])["destino"] if arestas else INICIO

    def passo(self, acao, sucesso, origem=None, destino=None, evento_id=None):
        """Grava um passo; devolve o id do evento ou None se não deu para gravar."""
        try:
            with self.grafo() as g:
                return g.registrar(origem or self._estado(g), acao,
                                   destino or f"{acao}:{'certo' if sucesso else 'errado'}",
                                   bool(sucesso), evento_id=evento_id)
        except Exception:
            return None

    def sugerir(self, origem=None, limite=3):
        with self.grafo() as g:
            return g.sugerir(origem or self._estado(g), limite)

    def exportar_mnemos(self):
        with self.grafo() as g:
            return g.exportar_mnemos()
