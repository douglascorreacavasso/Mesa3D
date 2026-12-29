"""Contorno de primeira camada: geração isolada, sem comunicação com a impressora."""
import base64
import math
import struct
import hashlib

import embedded_scan
import gcode_preflight

SIZE = 20.0
LAYER = 0.20
MATERIALS = {"PLA": (185, 230, 0, 75), "PETG": (215, 250, 55, 90)}

def _number(data, key, lo, hi):
    v = data.get(key)
    if type(v) not in (float, int) or not math.isfinite(v) or not lo <= v <= hi:
        raise ValueError("Informe valor confirmado para " + key)
    return float(v)

def generate(data):
    """Gera somente um candidato exportável. Não recebe ou usa porta/firmware."""
    if not isinstance(data, dict) or data.get("perfil_confirmado") is not True:
        raise ValueError("Confirme perfil cartesiano, origem, dimensão, bico e material.")
    material = data.get("material")
    if not isinstance(material,str) or material not in MATERIALS:
        raise ValueError("Selecione PLA ou PETG; outros materiais requerem perfil homologado.")
    mesa = data.get("mesa")
    if not isinstance(mesa, list) or len(mesa) != 3 or any(type(x) not in (int,float) or not math.isfinite(x) or not 40 <= x <= 1000 for x in mesa):
        raise ValueError("Confirme dimensões reais da mesa em mm, incluindo altura.")
    bico = _number(data, "bico", .25, .8)
    diam = _number(data, "filamento", 1.65, 2.95)
    low, high, low_bed, high_bed = MATERIALS[material]
    temp = _number(data, "temp_bico", low, high)
    bed = _number(data, "temp_mesa", low_bed, high_bed)
    if temp != int(temp) or bed != int(bed):
        raise ValueError("Informe temperaturas inteiras em °C.")
    speed = _number(data, "vel_primeira", 5, 25)
    width = bico * 1.125
    # Coordenação do visor: X, altura, -Y. Motor centraliza e fatia a placa.
    v = [(0,0,0),(SIZE,0,0),(SIZE,0,-SIZE),(0,0,-SIZE),
         (0,LAYER,0),(SIZE,LAYER,0),(SIZE,LAYER,-SIZE),(0,LAYER,-SIZE)]
    f = [(0,2,1),(0,3,2),(4,5,6),(4,6,7),(0,1,5),(0,5,4),
         (1,2,6),(1,6,5),(2,3,7),(2,7,6),(3,0,4),(3,4,7)]
    mesh = {"posicoes":base64.b64encode(struct.pack("<24f",*(x for p in v for x in p))).decode(),
            "indices":base64.b64encode(struct.pack("<36I",*(x for tri in f for x in tri))).decode()}
    ajustes = {"mesa":mesa,"bico":bico,"filamento":diam,"altura_camada":LAYER,"primeira_camada":LAYER,
               "largura_linha":width,"paredes":1,"camadas_topo":0,"camadas_base":0,"preenchimento":0,
               "suporte":False,"saia":False,"aba":0,"preencher_vaos":False,"pontes":False,"purga":False,
               "purga_extra":0,"temp_bico_espera":0,"temp_bico":temp,"temp_bico_primeira":temp,"temp_mesa":bed,
               "vel_primeira":speed,"vel_parede":speed,"vel_externa":speed,"vel_viagem":40,
               "retracao":0,"salto_z":1.8,"pe_elefante":0,"ajuste_z":0,"fluxo":100,"fluxo_primeira":100,
               "manter_posicao":False,"ventoinha":0,"ventoinha_desde":0,"perfil":"generica"}
    result = embedded_scan.slicer().fatiar([mesh], ajustes)
    # Fail closed if the embedded motor ever changes the contour/layer contract.
    layers = result["camadas"]
    if len(layers) != 1 or abs(layers[0]["z"] - LAYER) > 1e-6 or len(layers[0]["caminhos"]) != 1:
        raise ValueError("O motor produziu trajetória diferente de um contorno em uma camada.")
    kind, path = layers[0]["caminhos"][0]
    points = [[round(float(x[0]),3),round(float(x[1]),3)] for x in path]
    if kind != "parede_ext" or len(points) < 5 or points[0] != points[-1]:
        raise ValueError("Contorno fechado não confirmado.")
    xs,ys=zip(*points)
    expected = SIZE-width
    if abs(max(xs)-min(xs)-expected)>.01 or abs(max(ys)-min(ys)-expected)>.01:
        raise ValueError("Dimensão do contorno incompatível.")
    for a,b in zip(points,points[1:]):
        if abs(a[0]-b[0])>.001 and abs(a[1]-b[1])>.001:
            raise ValueError("Contorno contém segmento diagonal inesperado.")
    length=sum(math.dist(a,b) for a,b in zip(points,points[1:]))
    if abs(length-4*expected)>.02:
        raise ValueError("Comprimento do contorno incompatível.")
    gcode = "; Mesa3D - contorno de teste 20 x 20 x 0.20 mm; material " + material + "\n" + result["gcode"]
    audit = gcode_preflight.audit(gcode,mesa)
    if not audit["aprovado_estatico"] or audit["depositos"] != len(points)-1 or abs((audit["primeiro_z_mm"] or 0)-LAYER)>1e-6:
        raise ValueError("Pré-checagem estática rejeitou o G-code gerado.")
    return {"texto_gcode":gcode,"preflight":audit,"resumo":result["resumo"],"contorno_xy_mm":points,
            "comprimento_contorno_mm":round(length,3),"material":material,"perfil":ajustes,
            "nome":"primeira-camada-quadrado-20mm-"+material.lower()+".gcode",
            "sha256":hashlib.sha256(gcode.encode()).hexdigest(),
            "aviso":"Somente candidato exportável. A auditoria é estática: confirme firmware, material, nivelamento e origem antes de imprimir."}
