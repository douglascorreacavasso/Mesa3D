# -*- coding: utf-8 -*-
"""Perfis (presets) no jeito do PrusaSlicer, lidos do pacote da impressora do doug. Claude, 07/12/2026 (infraestrutura).

Fonte: D:\\PROGRAMAS\\MY_AI\\08_HARDWARE_MAQUINAS_E_INTEGRACOES\\TwoTrees BLU-3 V2\\Perfil PrusaSlicer - TwoTrees BLU-3 V2.ini
(o mesmo "config bundle" que o PrusaSlicer 2.9.5 importa). Cada perfil é resolvido pelo "inherits" e traduzido para os
ajustes do motor de fatiar (scan3d.fatiador). Os nomes das opções na tela são os do PrusaSlicer em português (pt_BR).
"""
import os
import re

PACOTE = r"D:\PROGRAMAS\MY_AI\08_HARDWARE_MAQUINAS_E_INTEGRACOES\TwoTrees BLU-3 V2\Perfil PrusaSlicer - TwoTrees BLU-3 V2.ini"
PACOTE = os.environ.get("IMP3D_PERFIS", PACOTE)
if not os.path.isfile(PACOTE):
    PACOTE = os.path.join(os.path.dirname(__file__), "perfil_local.ini")
PADRAO_IMPRESSORA = "TwoTrees BLU-3 V2 - Direct Drive (0.4mm nozzle)"   # doug confirmou em 07/12: extrusora direto no bico
NOME_TELA = {"TwoTrees BLU-3 V2 - Direct Drive (0.4mm nozzle)": "TwoTrees BLU-3 V2 i3 · extrusora no bico (a sua)",
             "TwoTrees BLU-3 V2 - Bowden (0.4mm nozzle)": "TwoTrees BLU-3 V2 i3 · Bowden (tubo)"}
PADROES = {"grid": "grade", "rectilinear": "linhas", "alignedrectilinear": "linhas", "line": "linhas", "monotonic": "linhas",
           "gyroid": "giroide", "honeycomb": "colmeia", "3dhoneycomb": "colmeia", "triangles": "triangulos", "stars": "triangulos",
           "cubic": "cubico", "adaptivecubic": "cubico", "supportcubic": "cubico", "concentric": "concentrico",
           "lightning": "grade", "hilbertcurve": "linhas", "archimedeanchords": "concentrico", "octagramspiral": "concentrico"}


def _ler(caminho=PACOTE):
    secoes, atual = {}, None
    for linha in open(caminho, encoding="utf-8", errors="replace"):
        linha = linha.rstrip("\n")
        if not linha.strip() or linha.lstrip().startswith("#"):
            continue
        m = re.match(r"^\[(.+)\]\s*$", linha)
        if m:
            atual = secoes.setdefault(m.group(1), {})
            continue
        if atual is not None and "=" in linha:
            k, v = linha.split("=", 1)
            atual[k.strip()] = v.strip()
    return secoes


def _resolver(secoes, nome):
    tipo = nome.split(":")[0]
    s = dict(secoes.get(nome, {}))
    pais = [p.strip().strip('"') for p in s.pop("inherits", "").split(";") if p.strip()]
    base = {}
    for p in pais:
        base.update(_resolver(secoes, tipo + ":" + p))
    base.update(s)
    return base


def _num(v, padrao=0.0, ref=None):
    v = str(v).strip().strip('"')
    try:
        if v.endswith("%"):
            return float(v[:-1]) * (ref if ref is not None else 1) / (100.0 if ref is not None else 1)
        return float(v.split(",")[0])
    except ValueError:
        return padrao


def traduzir(imp, pr, fil):
    """Três perfis do PrusaSlicer (impressora, impressão, filamento) -> ajustes do nosso motor."""
    bico = _num(imp.get("nozzle_diameter", 0.4), 0.4)
    xs, ys = [], []
    for par in imp.get("bed_shape", "0x0,235x0,235x235,0x235").split(","):
        x, y = par.split("x")
        xs.append(float(x))
        ys.append(float(y))
    h = _num(pr.get("layer_height", 0.2), 0.2)
    larg = _num(pr.get("extrusion_width", 0), 0, ref=h) or 1.125 * bico
    a = dict(
        perfil="blu3_bowden" if "Bowden" in imp.get("_nome", "") else "blu3_direct",
        mesa=[max(xs) - min(xs), max(ys) - min(ys), _num(imp.get("max_print_height", 280), 280)],
        bico=bico, largura_linha=round(larg, 3), altura_camada=h,
        primeira_camada=_num(pr.get("first_layer_height", h), h, ref=h),
        paredes=int(_num(pr.get("perimeters", 3), 3)), camadas_topo=int(_num(pr.get("top_solid_layers", 5), 5)),
        camadas_base=int(_num(pr.get("bottom_solid_layers", 4), 4)),
        preenchimento=_num(pr.get("fill_density", "15%").rstrip("%"), 15),
        padrao=PADROES.get(pr.get("fill_pattern", "grid").lower(), "grade"),
        vel_parede=_num(pr.get("perimeter_speed", 40), 40),
        vel_preenchimento=_num(pr.get("infill_speed", 50), 50), vel_viagem=_num(pr.get("travel_speed", 150), 150),
        vel_ponte=_num(pr.get("bridge_speed", 25), 25), fluxo_ponte=_num(pr.get("bridge_flow_ratio", 0.95), 0.95),
        saia=_num(pr.get("skirts", 1), 1) > 0, aba=_num(pr.get("brim_width", 0), 0),
        suporte=str(pr.get("support_material", "0")) == "1",
        # 07/12: "nearest/aligned/rear" do PrusaSlicer escondem a costura; o nosso jeito de esconder é "atras". Só "random" espalha.
        costura="solta" if pr.get("seam_position", "aligned") == "random" else "atras",
        preencher_vaos=str(pr.get("gap_fill_enabled", "1")) != "0", pontes=True,
        pe_elefante=_num(pr.get("elefant_foot_compensation", 0), 0),
        temp_bico=int(_num(fil.get("temperature", 205), 205)), temp_bico_primeira=int(_num(fil.get("first_layer_temperature", 205), 205)),
        temp_mesa=int(_num(fil.get("bed_temperature", 60), 60)), temp_bico_espera=int(_num(fil.get("idle_temperature", 0), 0)),
        filamento=_num(fil.get("filament_diameter", 1.75), 1.75), densidade_material=_num(fil.get("filament_density", 1.24), 1.24) or 1.24,
        ventoinha=_num(fil.get("max_fan_speed", 100), 100) if str(fil.get("cooling", "1")) == "1" else 0,
        ventoinha_desde=int(_num(fil.get("disable_fan_first_layers", 1), 1)),
        retracao=_num(imp.get("retract_length", 1.5), 1.5), vel_retracao=_num(imp.get("retract_speed", 35), 35),
        salto_z=_num(imp.get("retract_lift", 0.2), 0.2), viagem_min_retracao=_num(imp.get("retract_before_travel", 2), 2),
        purga=True, manter_posicao=True,
    )
    ext = pr.get("external_perimeter_speed", "0")
    a["vel_externa"] = _num(ext, 0, ref=a["vel_parede"]) if str(ext).endswith("%") else _num(ext, 0)
    a["vel_primeira"] = _num(pr.get("first_layer_speed", 20), 20, ref=a["vel_parede"])
    a["vel_topo"] = _num(pr.get("top_solid_infill_speed", 0), 0, ref=a["vel_preenchimento"])
    a["custo_kg"] = _num(fil.get("filament_cost", 0), 0)
    a["cor_filamento"] = fil.get("filament_colour", "#DDDDDD")
    # 07/12: limites da máquina (para a estimativa de tempo da Visualização, como o PrusaSlicer faz)
    a["acel"] = _num(imp.get("machine_max_acceleration_extruding", 500), 500)
    a["acel_viagem"] = _num(imp.get("machine_max_acceleration_travel", 0), 0) or a["acel"]
    a["jerk_xy"] = _num(imp.get("machine_max_jerk_x", 8), 8)
    return a


def listar(caminho=PACOTE):
    """Os perfis do pacote para os três seletores da tela, com os valores originais (chaves do PrusaSlicer) e traduzidos."""
    if not os.path.isfile(caminho):
        return dict(erro="pacote de perfis não achado: " + caminho, impressoras=[], impressao=[], filamento=[])
    sec = _ler(caminho)
    out = {"impressoras": [], "impressao": [], "filamento": [], "fonte": caminho, "padrao": {}}
    for nome in sec:
        tipo, _, resto = nome.partition(":")
        if resto.startswith("*") or tipo not in ("printer", "print", "filament"):
            continue
        cfg = _resolver(sec, nome)
        cfg["_nome"] = resto
        chave = {"printer": "impressoras", "print": "impressao", "filament": "filamento"}[tipo]
        out[chave].append(dict(nome=resto, tela=NOME_TELA.get(resto, resto), cfg=cfg))
    imp = next((p for p in out["impressoras"] if p["nome"] == PADRAO_IMPRESSORA), out["impressoras"][0] if out["impressoras"] else None)
    if imp:
        out["padrao"] = dict(impressora=imp["nome"], impressao=imp["cfg"].get("default_print_profile", "").strip('"'),
                             filamento=imp["cfg"].get("default_filament_profile", "").strip('"'))
    return out


def ajustes(impressora, impressao, filamento, caminho=PACOTE):
    sec = _ler(caminho)
    imp = _resolver(sec, "printer:" + impressora)
    imp["_nome"] = impressora
    r = traduzir(imp, _resolver(sec, "print:" + impressao), _resolver(sec, "filament:" + filamento))
    for k, v in dict(ajuste_z=0.0, fluxo=100, fluxo_primeira=100, purga_extra=0.0, reforco_borda_mm=0.0, reforco_borda=0).items():
        r.setdefault(k, v)   # 07/12 tarde: calibração e reforço (neutros até a calibração guiada mudar)
    return r


if __name__ == "__main__":
    import json
    l = listar()
    print(json.dumps(l["padrao"], ensure_ascii=False), [p["nome"] for p in l["impressao"]], [p["nome"] for p in l["filamento"]])
    print(json.dumps(ajustes(l["padrao"]["impressora"], l["padrao"]["impressao"], l["padrao"]["filamento"]), ensure_ascii=False))
