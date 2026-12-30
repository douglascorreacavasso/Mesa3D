# -*- coding: utf-8 -*-
"""TESTE DE INVERSÃO do fatiador (Claude, 06/12/2026; infraestrutura, fora do Nerael).

A ideia: o G-code é a "tradução" da peça para a impressora. Se a tradução está certa, dá para fazer o caminho de volta:
ler o G-code, refazer o contorno de cada camada pela parede de fora (o bico passa a meia largura de linha para dentro da
borda) e comparar com o corte da peça original na mesma altura. Faz isso para o NOSSO fatiador e para o PrusaSlicer (o
fatiador que já foi testado na impressora do doug, com o perfil dela), nas peças de teste dela.

Mede, por peça e por fatiador:
- contorno_iou_pct: quanto o contorno refeito do G-code bate com o corte da peça (média das camadas);
- erro_borda_mm: distância média entre a borda refeita e a borda certa;
- tamanho_mm vs tamanho da peça (X, Y, Z);
- camadas, filamento (m) e tempo estimado (min) dos dois fatiadores;
- cobertura_casca_pct: quanto da faixa de 1 mm junto da borda de cada camada fica coberta de plástico (as linhas lidas
  do G-code, com a largura que o fio cobre de verdade). Parede fina que o fatiador não imprime, ou fresta entre
  paredes, derruba esse número; o contorno sozinho não vê isso;
- plastico_fora_pct: quanto do plástico cai fora da peça (mais de 0,1 mm além da borda);
- ponte_ancorada_pct: nas camadas com área sobre o vazio (ponte), quanto do comprimento das linhas retas que cruzam o
  vazio tem as DUAS pontas apoiadas na camada de baixo. Linha solta no ar numa ponta cai; é o que o fatiador de mercado
  evita escolhendo a direção da ponte.

Uso: python testes/teste_inversao_gcode.py [--pasta PASTA_DE_STL] [--perfil blu3_direct]
Saída: testes/resultados/inversao_<perfil>.json (+ .md com a tabela).
"""
import argparse
import base64
import json
import math
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
import time

import numpy as np
from shapely.geometry import LineString, Point, Polygon
from shapely.ops import unary_union



from . import fatiador as FT
from . import modelagem as M





# ------------------------------------------------------------------ perfil do PrusaSlicer achatado (o pacote tem "inherits")
def perfil_prusa_plano(ini, impressora, impressao, filamento):
    secoes, atual = {}, None
    for linha in open(ini, encoding="utf-8", errors="replace"):
        linha = linha.rstrip("\n")
        m = re.match(r"^\[(.+)\]\s*$", linha)
        if m:
            atual = m.group(1)
            secoes[atual] = {}
            continue
        if atual and "=" in linha and not linha.lstrip().startswith("#"):
            k, v = linha.split("=", 1)
            secoes[atual][k.strip()] = v.strip()

    def resolver(nome):
        s = dict(secoes[nome])
        pai = s.pop("inherits", None)
        if pai:
            base = resolver(nome.split(":")[0] + ":" + pai.strip())
            base.update(s)
            return base
        return s
    plano = {}
    for nome in ("printer:" + impressora, "print:" + impressao, "filament:" + filamento):
        plano.update(resolver(nome))
    for k in ("printer_model", "printer_variant", "printer_notes", "default_print_profile", "default_filament_profile",
              "compatible_printers", "compatible_printers_condition", "compatible_prints", "compatible_prints_condition", "inherits"):
        plano.pop(k, None)
    return plano


# ------------------------------------------------------------------ ler G-code de volta

def ler_gcode(caminho, segmentos=None):
    """Devolve {z: [(tipo, [(x, y), ...]), ...]} só com movimentos que põem plástico, e o total de E.
    segmentos (dict opcional): recebe {z: [(tipo, x0, y0, x1, y1, e_mm)]} para medir a largura real de cada trecho."""
    camadas, x, y, z, e_abs, rel = {}, 0.0, 0.0, 0.0, 0.0, False
    tipo, caminho_atual, e_total = "?", None, 0.0
    for linha in Path(caminho).read_text(encoding="utf-8", errors="replace").splitlines(keepends=True):
        s = linha.split(";", 1)
        cmd = s[0].strip()
        if len(s) > 1 and s[1].startswith("TYPE:"):
            tipo = s[1][5:].strip()
            caminho_atual = None
        if not cmd:
            continue
        p = cmd.split()
        g = p[0].upper()
        if g == "M83":
            rel = True
        elif g == "M82":
            rel = False
        elif g == "G92":
            for t in p[1:]:
                if t[0] in "Ee":
                    e_abs = float(t[1:])
        elif g in ("G0", "G1"):
            nx, ny, nz, de, tem_e = x, y, z, 0.0, False
            for t in p[1:]:
                c, v = t[0].upper(), t[1:]
                try:
                    v = float(v)
                except ValueError:
                    continue
                if c == "X":
                    nx = v
                elif c == "Y":
                    ny = v
                elif c == "Z":
                    nz = v
                elif c == "E":
                    de = v if rel else v - e_abs
                    e_abs = e_abs + v if rel else v
                    tem_e = True
            andou = abs(nx - x) + abs(ny - y) > 1e-6
            # trecho curtinho de curva sai com E0.00000 (arredondado) e continua sendo parede: não quebra o caminho
            if tem_e and de >= 0 and andou and nz == z and (de > 0 or caminho_atual is not None):
                e_total += de
                if segmentos is not None:
                    segmentos.setdefault(round(z, 3), []).append((tipo, x, y, nx, ny, de))
                lst = camadas.setdefault(round(z, 3), [])
                if caminho_atual is None or caminho_atual[1][-1] != (x, y) or caminho_atual[0] != tipo:
                    caminho_atual = (tipo, [(x, y)])
                    lst.append(caminho_atual)
                caminho_atual[1].append((nx, ny))
            elif andou or nz != z or de < 0:            # parado no lugar com um tiquinho de E não quebra o caminho
                caminho_atual = None
            x, y, z = nx, ny, nz
    return camadas, e_total



def _externa(tipo):
    t = tipo.lower()
    return t in ("parede_ext", "external perimeter")



def contorno_da_camada(caminhos, largura):
    """Anéis da parede de fora -> polígono (par/ímpar para furos) alargado meia linha = borda da peça."""
    aneis = []
    for tipo, pts in caminhos:
        if _externa(tipo) and len(pts) >= 4:
            pg = Polygon(pts).buffer(0)
            if not pg.is_empty and pg.area > 1e-3:
                aneis.append(pg)
    if not aneis:
        return Polygon()
    aneis.sort(key=lambda g: -g.area)
    reg = Polygon()
    for g in aneis:
        reg = reg.symmetric_difference(g)
    # cada anel está meia linha para dentro da borda (furos: meia linha para fora); alargar fecha os dois casos
    return reg.buffer(largura / 2, join_style=2)


_NAO_PECA = ("saia", "aba", "suporte", "skirt/brim", "support material", "support material interface", "custom", "wipe tower", "")


AREA_FIO = math.pi * (1.75 / 2) ** 2



def plastico_da_camada(segs, altura):
    """Cada trecho vira uma faixa com a largura que o plástico dele cobre de verdade: (E x seção do filamento) / (comprimento x
    altura da camada). Vale igual para os dois fatiadores, inclusive para linha de largura variável (preencher vão)."""
    faixas = []
    for t, x0, y0, x1, y1, e in segs:
        if t.lower() in _NAO_PECA:
            continue
        d = math.hypot(x1 - x0, y1 - y0)
        if d < 1e-4 or e <= 0:
            continue
        larg = min(3.0, e * AREA_FIO / (d * altura))
        faixas.append(LineString([(x0, y0), (x1, y1)]).buffer(larg / 2, quad_segs=4))
    return unary_union(faixas) if faixas else Polygon()



def cobertura(certo, plastico, faixa=1.0):
    if certo.is_empty:
        return None
    casca = certo.difference(certo.buffer(-faixa))
    if casca.area < 1e-6:
        return None
    cob = casca.intersection(plastico).area / casca.area
    fora = plastico.difference(certo.buffer(0.1)).area / max(plastico.area, 1e-9) if not plastico.is_empty else 0.0
    return cob, fora


_PAREDES = ("parede", "parede_ext", "vao", "perimeter", "external perimeter", "overhang perimeter", "gap fill")



def pontes_da_camada(segs, certo, apoio):
    """(comprimento ancorado, comprimento total) das linhas retas (> 1 mm) de miolo que cruzam o vazio desta camada."""
    if certo.is_empty or apoio.is_empty:
        return 0.0, 0.0
    vazio = certo.difference(apoio.buffer(0.05)).buffer(-0.3)
    if vazio.is_empty or vazio.area < 1.0:
        return 0.0, 0.0
    ancora = apoio.buffer(0.5)
    ok = tot = 0.0
    for t, x0, y0, x1, y1, e in segs:
        if t.lower() in _NAO_PECA or t.lower() in _PAREDES:
            continue
        ln = LineString([(x0, y0), (x1, y1)])
        if ln.length < 1.0 or not ln.intersects(vazio):
            continue
        n_ar = ln.intersection(vazio).length
        tot += n_ar
        if ancora.contains(Point(x0, y0)) and ancora.contains(Point(x1, y1)):
            ok += n_ar
    return ok, tot



def comparar(certo, refeito):
    if certo.is_empty and refeito.is_empty:
        return None
    if certo.is_empty or refeito.is_empty:
        return dict(iou=0.0, borda=None)
    inter = certo.intersection(refeito).area
    uni = certo.union(refeito).area
    a, b = certo.boundary, refeito.boundary
    pa = [a.interpolate(t, normalized=True) for t in np.linspace(0, 1, 120, endpoint=False)]
    d = float(np.mean([b.distance(p) for p in pa]))
    return dict(iou=inter / max(uni, 1e-9), borda=d)


# ------------------------------------------------------------------ uma peça

def conferir_gcode(gcode, P, F, w, hcam):
    """Teste de inversão de UM G-code contra a peça já posta na mesa (P em mm, Z para cima). Devolve as mesmas medidas de
    rodar_peca e, por camada, o quanto bate (para a tela pintar as camadas ruins)."""
    segs = {}
    camadas, e_total = ler_gcode(gcode, segs)
    zs = sorted(z for z in camadas if any(_externa(t) for t, _ in camadas[z]))
    ious, bordas, cobs, foras, por_camada = [], [], [], [], []
    ponte_ok = ponte_tot = 0.0
    for z in zs:
        ref = contorno_da_camada(camadas[z], w)
        certo = FT.corte_na_altura(P, F, max(0.05, z - 0.1))
        cb = cobertura(certo, plastico_da_camada(segs.get(z, []), hcam))
        if z - hcam > 0.05:
            po, pt = pontes_da_camada(segs.get(z, []), certo, FT.corte_na_altura(P, F, max(0.05, z - hcam - 0.1)))
            ponte_ok += po
            ponte_tot += pt
        if cb is not None:
            cobs.append(cb[0])
            foras.append(cb[1])
        c = comparar(certo, ref)
        if c is None:
            continue
        ious.append(c["iou"])
        if c["borda"] is not None:
            bordas.append(c["borda"])
        por_camada.append(dict(z=z, contorno_pct=round(100 * c["iou"], 1), casca_pct=round(100 * cb[0], 1) if cb else None))
    ruins = sorted(por_camada, key=lambda d: d["contorno_pct"])[:5]
    return dict(camadas_lidas=len(zs), contorno_iou_pct=round(100 * float(np.mean(ious)), 2) if ious else None,
                erro_borda_mm=round(float(np.mean(bordas)), 3) if bordas else None,
                cobertura_casca_pct=round(100 * float(np.mean(cobs)), 2) if cobs else None,
                plastico_fora_pct=round(100 * float(np.mean(foras)), 2) if foras else None,
                ponte_ancorada_pct=round(100 * ponte_ok / ponte_tot, 1) if ponte_tot > 0 else None,
                ponte_mm=round(ponte_tot, 1), filamento_lido_m=round(e_total / 1000, 2),
                piores_camadas=ruins, por_camada=por_camada)



def resumo_gcode(gcode):
    """Filamento (m), camadas e tempo de um G-code: lê os comentários do PrusaSlicer e os nossos, e o E de verdade."""
    txt = Path(gcode).read_text(encoding="utf-8", errors="replace")
    camadas, e_total = ler_gcode(gcode)
    r = dict(camadas=len(camadas), filamento_m=round(e_total / 1000, 2))
    m = re.search(r"estimated printing time \(normal mode\) = (.+)", txt)
    if m:
        r["tempo_texto"] = m.group(1).strip()
    m = re.search(r"tempo estimado[^0-9]*([0-9.,]+) ?min", txt, re.I)
    if m:
        r["tempo_min"] = float(m.group(1).replace(",", "."))
    m = re.search(r"filament used \[g\] = ([\d.]+)", txt)
    if m:
        r["filamento_g"] = float(m.group(1))
    return r


