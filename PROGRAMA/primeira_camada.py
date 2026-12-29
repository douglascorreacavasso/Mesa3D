"""Contorno de primeira camada: geração isolada, sem comunicação com a impressora."""
import base64
import math
import struct
import hashlib
import re

import embedded_scan
import gcode_preflight

DEFAULT_SIZE = 5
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
    count = data.get('camadas', 3)
    if type(count) is not int or count not in (2, 3):
        raise ValueError('Escolha 2 ou 3 camadas.')
    size = data.get('lado_mm', DEFAULT_SIZE)
    if type(size) is not int or not 5 <= size <= 10:
        raise ValueError('Escolha lado inteiro de 5 a 10 mm.')
    height = round(count * LAYER, 2)
    width = bico * 1.125
    # Coordenação do visor: X, altura, -Y. Motor centraliza e fatia a placa.
    v = [(0,0,0),(size,0,0),(size,0,-size),(0,0,-size),
         (0,height,0),(size,height,0),(size,height,-size),(0,height,-size)]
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
    # Validate each actual sliced perimeter, and independently the deposited G-code.
    layers = result["camadas"]
    expected_z = [round((i+1)*LAYER, 3) for i in range(count)]
    if len(layers) != count:
        raise ValueError("Número de camadas diferente da seleção.")
    expected = size-width
    paths = []
    lengths = []
    for z,layer in zip(expected_z,layers):
        if abs(layer["z"]-z)>1e-6 or len(layer["caminhos"])!=1:
            raise ValueError("O motor não produziu um único contorno por camada.")
        kind,path = layer["caminhos"][0]
        points = [[round(float(p[0]),3), round(float(p[1]),3)] for p in path]
        if kind!="parede_ext" or len(points)<5 or points[0]!=points[-1]:
            raise ValueError("Contorno fechado não confirmado.")
        xs,ys = zip(*points)
        if abs(max(xs)-min(xs)-expected)>.01 or abs(max(ys)-min(ys)-expected)>.01:
            raise ValueError("Dimensão do contorno incompatível.")
        length = sum(math.dist(a,b) for a,b in zip(points,points[1:]))
        if abs(length-4*expected)>.02 or any(abs(a[0]-b[0])>.001 and abs(a[1]-b[1])>.001 for a,b in zip(points,points[1:])):
            raise ValueError("Trajetória quadrada incompatível.")
        paths.append(points)
        lengths.append(length)
    gcode = f"; Mesa3D - moldura {size} x {size} x {height:.2f} mm; {count} camadas; material {material}\n" + result["gcode"]
    audit = gcode_preflight.audit(gcode,mesa)
    if not audit["aprovado_estatico"] or audit["depositos"] != sum(len(p)-1 for p in paths) or abs((audit["primeiro_z_mm"] or 0)-LAYER)>1e-6:
        raise ValueError("Pré-checagem estática rejeitou o G-code gerado.")
    # Read actual movements (SCAN3D emits G90/M83), track each XY deposit at distinct Z.
    # The syntactic/thermal/bounds gate above already passed.
    xyz=[0.,0.,0.]
    deposited={}
    e_total=0.0
    for line in gcode.splitlines():
        cmd=line.split(';',1)[0].strip()
        if not re.match(r"^G[01] ",cmd): continue
        a={k:float(v) for k,v in re.findall(r"([XYZEF])([-+0-9.]+)",cmd)}
        old=xyz[:]
        for i,k in enumerate("XYZ"):
            if k in a: xyz[i]=a[k]
        if a.get("E",0)>0 and math.dist(old[:2],xyz[:2])>1e-6:
            e_total+=a["E"]
            points=deposited.setdefault(round(xyz[2],3),[])
            if not points:points.append(old[:2])
            if points[-1]!=old[:2]:raise ValueError("Deposição descontínua.")
            points.append(xyz[:2])
    if sorted(deposited)!=expected_z or any(deposited[z]!=p for z,p in zip(expected_z,paths)):
        raise ValueError("Comandos não correspondem aos contornos e alturas previstos.")
    if e_total<=0:raise ValueError("Extrusão comandada ausente.")
    # O motor arredonda estimativas de peças minúsculas a zero; mantenha precisão do G-code.
    density=1.24 if material=="PLA" else 1.27
    summary=dict(result["resumo"],filamento_mm=round(e_total,5),filamento_m=e_total/1000,gramas=round(e_total*math.pi*(diam/2)**2*density/1000,6))
    return {"texto_gcode":gcode,"preflight":audit,"resumo":summary,"contorno_xy_mm":paths[0],"contornos_xy_mm":paths,"alturas_deposicao_mm":expected_z,
            "comprimento_contorno_mm":round(lengths[0],3),"comprimento_total_mm":round(sum(lengths),3),"material":material,"perfil":ajustes,
            "lado_mm":size,"largura_linha_mm":round(width,4),"nome":f"moldura-{size}mm-{count}camadas-{material.lower()}.gcode",
            "sha256":hashlib.sha256(gcode.encode()).hexdigest(),
            "aviso":"Somente candidato exportável. A auditoria é estática: confirme firmware, material, nivelamento e origem antes de imprimir."}
