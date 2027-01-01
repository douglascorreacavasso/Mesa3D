# -*- coding: utf-8 -*-
"""IMPRESSORA 3D (Mesa 3D) — programa de verdade das telas desenhadas em TELAS_V2. Claude, 02/12/2026 (infraestrutura).

Abre com INICIAR_IMPRESSORA_3D.bat. Porta 8862 (só nesta máquina, 127.0.0.1).
O motor de fatiar e Foto → 3D são módulos próprios SCAN3D incorporados ao processo Mesa3D.
O que se aprende vai para E:\\NERAEL_GEP\\impressora3d.gep.sqlite (contrato GEP V1).
"""
import base64
import hashlib
import json
import math
import os
import sys
import threading
import time
import traceback
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlparse

AQUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, AQUI)
import impressoras as IMP  # noqa: E402
import perfis as PF  # noqa: E402
import frota_api
import sensores
import teste_guiado
import fatiador_local
import fatiador_avancado
import prusa_local
import pesquisa_fatiadores
import embedded_scan
import gcode_preflight
import primeira_camada
import calibracao_labirinto
import printer_setup
import printer_discovery
import robin_qualification
import robin_family_xy
import firmware_library
import firmware_catalog
import bed_calibration
import post_flash
import frame_usb
import recovery_lab
import recovery_archive
import virtual_planner
import parada_local
import octoprint_integrado
import usb_direto_r9
import print_monitor_projection
import print_profile_identity
from gerencia import Manager
from continuidade_local import Continuity
from conhecimento import Knowledge
import serial_win as SW  # noqa: E402

WEB = os.path.join(AQUI, "web")
SIMU = os.path.join(AQUI, "SIMULACAO")
BIBLIOTECA_IMPORTADA = os.path.realpath(os.path.join(AQUI, "..", "PARA_IMPRESSORA"))
USERDATA = os.environ.get("MESA3D_DATA", AQUI)
SAIDA = os.path.join(USERDATA, "SAIDA")
DADOS = os.path.join(USERDATA, "DADOS")
SCAN3D = os.path.join(AQUI, "motores_embutidos")
GEP_ARQ = os.environ.get("IMP3D_GEP", os.path.join(USERDATA, "DADOS", "impressora3d.gep.sqlite"))
GEP_SCAN = os.environ.get("IMP3D_GEP_SCAN", os.path.join(USERDATA, "DADOS", "scan3d.gep.sqlite"))
FORJA_GEP = os.environ.get("IMP3D_FORJA_GEP", os.path.join(AQUI, "integracoes", "gep"))
PORTA = int(os.environ.get("IMP3D_PORTA", "8862"))
VERSAO = "3.3B"   # 07/12: tela nova no jeito do PrusaSlicer 2.9.5, especializada na BLU-3 V2 i3
PECAS_TESTE = os.environ.get("IMP3D_PECAS_TESTE", os.path.join(AQUI, "PECAS_TESTE"))
# Executável PrusaSlicer resolvido no adaptador interno.
ULTIMO = {}   # última peça fatiada (para Conferir G-code e Comparar com o PrusaSlicer)
TIPOS = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".mjs": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8", ".json": "application/json",
         ".png": "image/png", ".jpg": "image/jpeg", ".svg": "image/svg+xml", ".stl": "model/stl", ".gcode": "text/plain; charset=utf-8",
         ".obj": "text/plain; charset=utf-8", ".3mf": "application/octet-stream", ".md": "text/plain; charset=utf-8", ".ico": "image/x-icon"}
for p in (SAIDA, DADOS):
    os.makedirs(p, exist_ok=True)

MANAGER = Manager(os.path.join(DADOS,"gerencia"), SCAN3D)
CONT = Continuity(os.path.join(DADOS,"gerencia"))
KNOW = Knowledge(DADOS)
try:
    with open(os.path.join(AQUI,"aprendizado_fdm_r9.json"),encoding="utf8") as f:KNOW.importar_caso_fdm(json.load(f))
except Exception:traceback.print_exc()  # advisory seed never blocks startup
CON = IMP.Conexao()
PARADA = parada_local.Stop(CON, parada_local.Octo(DADOS))
CON.journal = printer_setup.PrintJournal(os.path.join(DADOS, "print_recovery.sqlite"))
MACHINE_LOCK = threading.RLock()
OCTO_R8 = octoprint_integrado.Controller(DADOS, CON.situacao)
USB_R9 = usb_direto_r9.Owner(DADOS,CON,lambda:bool(OCTO_R8.run))
BED_CALIBRATION = bed_calibration.BedCalibration(os.path.join(DADOS, 'calibracao_mesa'))
POST_FLASH = post_flash.PostFlashSurvey(os.path.join(DADOS, 'perfil_pos_flash'))
FRAME_USB = frame_usb.FrameUSB(POST_FLASH)
ROBIN_QUALIFICATION = robin_qualification.Qualification(IMP.ler_m115)
ROBIN_FAMILY_XY = robin_family_xy.RobinFamilyXY(IMP.ler_m115)
FIRMWARE_LIBRARY = firmware_library.FirmwareLibrary(SAIDA, IMP.ler_m115, SW.valid_ack, VERSAO)
FIRMWARE_CATALOG = firmware_catalog.FirmwareCatalog(SAIDA)
PROBE_LOCK = threading.Lock()
RECOVERY_LAB_LOCK = threading.Lock()
ACHADAS = {"serial": [], "rede": [], "portas_sistema": [], "procurando": False, "quando": ""}
TRAVA_PESADA = threading.Semaphore(1)


# ---------------------------------------------------------------- aprendizado (grafo GEP)
def gep():
    try:
        if FORJA_GEP not in sys.path:
            sys.path.insert(0, FORJA_GEP)
        import gep as G
        return G.GEP("impressora3d", GEP_ARQ, versao_programa=VERSAO, autor="programa")
    except Exception:
        return None


def aprender(tipo, texto, nos=(), arquivo=None):
    linha = dict(quando=time.strftime("%Y-%m-%d %H:%M:%S"), tipo=tipo, texto=texto, nos=list(nos))
    with open(os.path.join(DADOS, "aprendizado.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(linha, ensure_ascii=False) + "\n")
    try:
        KNOW.observe(tipo, texto, nos)
    except Exception:
        traceback.print_exc()  # learning must not interrupt machine operations
    g = gep()
    if g:
        try:
            import re as _re
            tipos_ok = getattr(sys.modules.get("gep"), "TIPOS_NO", ())
            ids = []
            for n, t, tp, cm in nos:     # 07/12: id fora do padrão do contrato (espaço, acento) ou tipo velho derrubavam o registro todo
                pre, _, resto = n.partition(":")
                n = pre[:40].lower() + ":" + (_re.sub(r"[^a-z0-9_.\-]+", "_", resto.lower()).strip("_")[:120] or "x")
                tp = tp if tp in tipos_ok else {"objeto": "entidade"}.get(tp, "conceito")
                ids.append(g.no(n, t, tipo=tp, camada=cm))
            for a, b in zip(ids, ids[1:]):
                g.aresta(a, b, "coativacao", 1.0)
            g.episodio(entrada="%s: %s" % (tipo, texto), saida_arquivo=arquivo if arquivo and os.path.isfile(arquivo) else None, nos=ids)
            g.fechar()
        except Exception:
            traceback.print_exc()


def grafo(_d=None):
    """Nós e arestas do grafo desta impressora + os do SCAN3D (mesmo motor), para o desenho na aba Aprendizado."""
    import sqlite3
    local = KNOW.graph()
    nos, arestas = local["nos"], local["arestas"]
    for arq, fonte in ((GEP_ARQ, "impressora"), (GEP_SCAN, "scan3d")):
        if not os.path.isfile(arq):
            continue
        c = sqlite3.connect("file:%s?mode=ro" % arq, uri=True)
        try:
            for i, t, tp, cm, ms in c.execute("select id, texto, tipo, camada, massa from gep_nos where estado='ativo' order by massa desc limit 260"):
                nos.append(dict(id=i, texto=t[:160], tipo=tp, camada=cm, massa=ms, fonte=fonte))
            ids = {n["id"] for n in nos}
            for de, para, tp, peso, usos in c.execute("select de, para, tipo, peso, usos from gep_arestas where estado='ativa' order by peso desc limit 1500"):
                if de in ids and para in ids:
                    arestas.append(dict(de=de, para=para, tipo=tp, peso=peso, usos=usos))
            eps = c.execute("select count(*) from gep_episodios").fetchone()[0]
        except sqlite3.Error:
            continue  # optional external graph may use a different schema
        finally:
            c.close()
        nos.append(dict(id="fonte:" + fonte, texto="%s: %d episódios" % (fonte, eps), tipo="fonte", camada="fonte", massa=3, fonte=fonte))
    return dict(nos=nos, arestas=arestas, episodios=local["episodios"])


# ---------------------------------------------------------------- impressoras
def _vigia_portas():
    """Inventário passivo a cada 4 s. O startup nunca abre COM nem sonda firmware."""
    while True:
        try:
            atuais = SW.listar_portas()
            ACHADAS["portas_sistema"] = atuais
            nomes = {p["porta"] for p in atuais}
            ACHADAS["serial"] = [x for x in ACHADAS["serial"] if x["porta"] in nomes]
            ACHADAS["quando"] = time.strftime("%H:%M:%S")
        except Exception:
            traceback.print_exc()
        time.sleep(4)


def procurar(d):
    with MACHINE_LOCK, PROBE_LOCK:
        if CON.situacao().get("imprimindo") or (CON.trab and CON.trab.is_alive()):
            raise ValueError("Não sonde portas durante impressão.")
        if d.get("rede"):
            raise ValueError("A descoberta de rede requer a central de frota dedicada.")
        return _procurar(d)


def _procurar(d):
    atuais = SW.listar_portas()
    target = printer_discovery.select_serial_target(d, atuais, connected=CON.info.get("porta"))
    ACHADAS["procurando"] = True
    try:
        ACHADAS["portas_sistema"] = atuais
        # Only the explicitly authorized target. Opening COM may reset its controller.
        result = IMP.sondar_porta(target)
        names = {p["porta"] for p in atuais}
        ACHADAS["serial"] = [p for p in ACHADAS["serial"]
                              if p["porta"] in names and p["porta"] != target["porta"]] + [result]
        ACHADAS["quando"] = time.strftime("%H:%M:%S")
    finally:
        ACHADAS["procurando"] = False
    return impressoras()


def impressoras(_d=None):
    return dict(ACHADAS, portas_sistema=SW.listar_portas(), ip=IMP.meu_ip(), conectado=CON.info)


def conectar(d):
    with MACHINE_LOCK, PROBE_LOCK:
        if CON.situacao().get('imprimindo') or (CON.trab and CON.trab.is_alive()): raise ValueError('Aguarde o encerramento do envio anterior.')
        mesa=printer_setup.checked_dimensions(d.get('mesa') or (220,220,250))
        porta = d.get("porta", "VIRTUAL")
        if porta != "VIRTUAL":
            porta = printer_discovery.select_serial_target(d, SW.listar_portas(), connected=CON.info.get("porta"))["porta"]
        info = CON.conectar(porta, d.get('baud',115200), mesa)
        info['mesa_configurada']=list(mesa)
        info['conexao_confirmada_em']=time.time()
        if info.get('porta') != 'VIRTUAL':
            evidence = next((p for p in SW.listar_portas() if p.get('porta') == info.get('porta')), {})
            if evidence.get('instancia_usb_sha256'):
                info['instancia_usb_sha256'] = evidence['instancia_usb_sha256']
    aprender("conectar", "conectou em %s (%s)" % (info.get("porta"), info.get("firmware", "")))
    return info


def comando(d):
    with MACHINE_LOCK:
        return _comando(d)

def _comando(d):
    linha = str(d.get("linha", "")).strip()
    if not printer_setup.manual_command_allowed(CON.info, linha):
        raise ValueError(printer_setup.active_firmware_error(CON.info))
    if linha.upper().startswith(("M502", "M997", "M500")) and not d.get("confirmado"):
        raise ValueError("%s mexe na memória/firmware da impressora: confirme antes" % linha.split()[0])
    return dict(resposta=CON.comando(linha, float(d.get("espera", 4))))


def imprimir(d):
    with MACHINE_LOCK:
        return _imprimir(d)

def _imprimir(d):
    texto = d.get("gcode") or ""
    if d.get("arquivo"):
        cam = _arquivo_permitido(d["arquivo"])
        texto = open(cam, encoding="utf-8", errors="strict", newline="").read()
    if fatiador_local.MARKER in texto:
        raise ValueError("Trajetória experimental: impressão física bloqueada.")
    if not texto.strip():
        raise ValueError("nenhum G-code")
    verificar_envio(texto,d)
    direct=bool(USB_R9.selected)
    if direct:
        if not all(d.get(k) is True for k in ("area_livre","perfil_confirmado","supervisao")):raise ValueError("Confirme área livre, perfil e supervisão antes do USB direto.")
        CON.imprimir_direto(texto,d.get("nome") or "peça",tuple(d.get("mesa") or (220,220,250)),compatibilidade_usb_sha256=d.get("compatibilidade_usb_sha256"))
    else:CON.imprimir(texto, d.get("nome") or "peça")
    aprender("imprimir", "começou %s em %s" % (d.get("nome") or "peça", CON.info.get("porta")))
    result=CON.situacao()
    result["sha256_arquivo_recebido"]=hashlib.sha256(texto.encode("utf-8")).hexdigest()
    result["fonte_envio_sha256"]=result.get("sha256_usb") if direct else result["sha256_arquivo_recebido"]
    return result


def verificar_envio(texto,d):
    s=CON.situacao()
    if not s.get('conectado') or s.get('imprimindo') or (CON.trab and CON.trab.is_alive()): raise ValueError('Conecte uma impressora ociosa e aguarde o encerramento do envio anterior.')
    info=s.get('info',{})
    if info.get('porta')=='VIRTUAL': return
    if post_flash.is_calibration_frame_gcode(texto," ".join(str(d.get(k) or "") for k in ("nome","arquivo","modelo"))):
        raise ValueError("Moldura de calibração: somente candidato exportado pelo cartão dedicado pós-flash; envio USB genérico bloqueado.")
    if info.get('firmware')!='Marlin':
        raise ValueError(printer_setup.active_firmware_error(info))
    if d.get('perfil_cartesiano_confirmado') is not True:
        raise ValueError('Envio físico USB exige perfil Marlin cartesiano confirmado; outros firmwares precisam de adaptador homologado.')
    mesa=printer_setup.checked_dimensions(info.get('mesa_configurada'))
    if tuple(printer_setup.checked_dimensions(d.get('mesa'))) != mesa: raise ValueError('Mesa do projeto difere da conexão. Reconecte com dimensões reais.')
    if 'identidade_esperada' in d:
        print_profile_identity.assert_ready(s,getattr(CON,'_stream_uncertain',False))
        print_profile_identity.assert_expected(info,d['identidade_esperada'],SW.listar_portas())
        if d.get('sha256_arquivo_confirmado')!=hashlib.sha256(texto.encode('utf-8')).hexdigest():raise ValueError('Arquivo alterado após confirmação; revise novamente.')
    audit=gcode_preflight.audit(texto,mesa)
    if not audit['aprovado_estatico']:
        raise ValueError('Envio bloqueado: '+str(audit['total_alertas'])+' alertas. '+ '; '.join(x['erro'] for x in audit['alertas'][:4]))

def teste_iniciar(d):
    with MACHINE_LOCK:
        return _teste_iniciar(d)

def _teste_iniciar(d):
    modelo=d.get("modelo")
    if modelo not in ("labirinto","rolamento","piramide","cupula"): raise ValueError("modelo inválido")
    if d.get("confirmado") is not True: raise ValueError("confirme a revisão do arquivo e da impressora")
    texto=d.get("gcode", "")
    if not isinstance(texto,str) or not texto.strip() or fatiador_local.MARKER in texto: raise ValueError("G-code vazio ou experimental bloqueado")
    if not CON.porta or CON.estado["imprimindo"]: raise ValueError("conecte uma impressora ociosa")
    check=teste_guiado.inspect_gcode(texto)
    if not check["depositos"]:raise ValueError("nenhuma deposição linear reconhecida; revise o arquivo")
    perfil=d.get("perfil") or {}
    if not isinstance(perfil,dict):raise ValueError("perfil inválido")
    h=perfil.get("altura_camada")
    verificar_envio(texto,d)
    test_meta={"modelo":modelo,"perfil":{"altura_camada":h if isinstance(h,(int,float)) and math.isfinite(h) else None}}
    if USB_R9.selected:CON.imprimir_direto(texto,"Teste universal: "+modelo,tuple(d.get("mesa") or (220,220,250)),test_meta,compatibilidade_usb_sha256=d.get("compatibilidade_usb_sha256"))
    else:CON.imprimir(texto,"Teste universal: "+modelo,teste=test_meta)
    return CON.situacao()

def teste_diagnosticar(d):
    if not CON.job_test or not CON.job_text:raise ValueError("nenhum teste guiado registrado")
    s=CON.situacao()
    if s["imprimindo"] and not s.get("pausa_confirmada"):raise ValueError("aguarde confirmação de pausa do envio; movimentos enfileirados ainda podem continuar")
    report=teste_guiado.diagnose(CON.job_text,s,d.get("sintoma"),CON.job_test["perfil"])
    obs=d.get("observacao", "")
    if not isinstance(obs,str) or len(obs)>2000:raise ValueError("observação inválida (máximo 2000 caracteres)")
    report.update(observacao=obs,modelo=CON.job_test["modelo"],impressora=dict(CON.info),data=time.strftime("%Y-%m-%dT%H:%M:%S%z"),linha_enviada=s.get("linha"))
    from pathlib import Path
    import uuid
    dest=Path(DADOS)/"testes_guiados";dest.mkdir(parents=True,exist_ok=True)
    ident=uuid.uuid4().hex;tmp=dest/(ident+".tmp");final=dest/(ident+".json")
    report["registro"]=ident
    tmp.write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding="utf8");tmp.replace(final)
    return report


def _arquivo_permitido(cam):
    cam = os.path.abspath(cam)
    for base in (SAIDA, SIMU, BIBLIOTECA_IMPORTADA):
        if cam.startswith(os.path.abspath(base) + os.sep):
            return cam
    raise ValueError("só arquivos das pastas SAIDA e SIMULACAO do programa")


# ---------------------------------------------------------------- fatiar (motor do SCAN3D)
def fatiar(d):
    if post_flash.is_calibration_frame_request(d):
        raise ValueError("Modelo de calibração: use Testes universais > Moldura e o perfil pós-flash. Prusa/Orca/Cura ficam disponíveis para comparação offline sem exportação física desta moldura.")
    if (d.get("ajustes") or {}).get("fluxo_por_camada") and d.get("motor") not in (None, "auto", "scan3d"):
        raise ValueError("Fluxo por camada disponível somente no fatiador SCAN3D.")
    if d.get("motor") not in (None, "auto", "scan3d", "prusa", "local", "avancado"):
        raise ValueError("Motor de fatiamento desconhecido.")
    if d.get("motor") == "prusa":
        with TRAVA_PESADA:
            return prusa_local.slice_model(d.get("pecas") or [], d.get("ajustes") or {}, SAIDA)
    if d.get("motor") in ("local", "avancado"):
        with TRAVA_PESADA:
            motor = fatiador_avancado if d.get("motor") == "avancado" else fatiador_local
            r=motor.fatiar(d.get("pecas") or [],d.get("ajustes") or {})
        return dict(resumo=r["resumo"],ajustes=r["ajustes"],previa=None,previa_cortada=False,gcode=None,texto_gcode=r["gcode"],experimental=True,avisos=r["avisos"])
    FT = embedded_scan.slicer()
    with TRAVA_PESADA:
        r = FT.fatiar(d.get("pecas") or [], d.get("ajustes") or {})
    preflight = gcode_preflight.audit(r["gcode"], r["ajustes"]["mesa"])
    if not preflight["aprovado_estatico"]:
        raise ValueError("G-code SCAN3D não passou na pré-checagem: " + str(preflight["alertas"][:3]))
    nome = "".join(c for c in (d.get("nome") or "peca") if c.isalnum() or c in "-_")[:40] or "peca"
    gc = os.path.join(SAIDA, time.strftime("%Y%m%d_%H%M%S_") + nome + ".gcode")
    if not d.get("aula"):
        with open(gc, "w", encoding="utf-8") as out:
            out.write(r["gcode"])
        a = r["ajustes"]
        aprender("fatiar", "%s: %s camadas, %s g, %s%% %s, %s paredes" % (nome, r["resumo"]["camadas"], r["resumo"]["gramas"], a["preenchimento"], a["padrao"], a["paredes"]),
                 [("peca:" + nome, "peça " + nome, "objeto", "pecas"), ("padrao:" + a["padrao"], "preenchimento " + a["padrao"], "conceito", "ajustes"),
                  ("dens:%d" % (int(a["preenchimento"]) // 10 * 10), "densidade perto de %d%%" % (int(a["preenchimento"]) // 10 * 10), "variavel", "ajustes")], gc)
    prev, cortada = (None, False) if d.get("sem_previa") else FT.previa(r["camadas"])
    return dict(resumo=r["resumo"], ajustes=r["ajustes"], previa=prev, previa_cortada=cortada, gcode=None if d.get("aula") else gc,
                texto_gcode=r["gcode"] if len(r["gcode"]) < 40_000_000 else "", preflight=preflight, motor="SCAN3D integrado", experimental=False,
                avisos=["G-code candidato: revisão de parâmetros e homologação física obrigatórias."])


def _fatiar_guardando(d):
    r = fatiar(d)
    ULTIMO.clear()
    ULTIMO.update(pecas=d.get("pecas") or [], ajustes=r["ajustes"], gcode=r.get("gcode"), nome=d.get("nome") or "peca", resumo=r["resumo"], motor=r.get("motor"), experimental=r.get("experimental", False))
    return r


# ---------------------------------------------------------------- 07/12: perfis, peças de teste e as ferramentas a mais
def perfis(_d=None):
    return PF.listar()


def ajustes_perfil(d):
    return PF.ajustes(d["impressora"], d["impressao"], d["filamento"])


def pecas_teste(_d=None):
    if not os.path.isdir(PECAS_TESTE):
        return [dict(nome=n[:-4], url="/simulacao/" + n) for n in sorted(os.listdir(SIMU)) if n.lower().endswith(".stl")]
    return [dict(nome=n[:-4], url="/teste/" + n) for n in sorted(os.listdir(PECAS_TESTE)) if n.lower().endswith(".stl")]


def _stl_temp(pecas, ajustes):
    """Peças do visor (Y para cima, já na posição da mesa) -> STL binário (Z para cima) para o PrusaSlicer."""
    import struct
    FT = embedded_scan.slicer()
    import numpy as np
    V, F = FT._tri_de_visor(pecas)
    P = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
    P[:, 2] -= P[:, 2].min()
    cam = os.path.join(SAIDA, "_comparar_prusa.stl")
    with open(cam, "wb") as f:
        f.write(b"Impressora3D comparar".ljust(80, b" ") + struct.pack("<I", len(F)))
        for a, b, c in F:
            n = np.cross(P[b] - P[a], P[c] - P[a])
            n = n / (np.linalg.norm(n) or 1)
            f.write(struct.pack("<12fH", *n, *P[a], *P[b], *P[c], 0))
    lo, hi = P.min(0), P.max(0)
    return cam, ((lo[0] + hi[0]) / 2, (lo[1] + hi[1]) / 2)


def comparar_prusa(d):
    """EXTRA: fatia a mesma peça no PrusaSlicer 2.9.5 de verdade (linha de comando, com o perfil da BLU-3) e devolve os
    números lado a lado com o nosso: filamento, tempo e o quanto o contorno e a casca batem com a peça (teste de inversão)."""
    if not ULTIMO.get("pecas"):
        raise ValueError("fatie uma peça primeiro")
    if not ULTIMO.get("gcode"):
        raise ValueError("Fatie primeiro com G-code revisável, não uma prévia.")
    TI = embedded_scan.inversion()
    with TRAVA_PESADA:
        t0 = time.time()
        r = prusa_local.slice_model(ULTIMO["pecas"], ULTIMO["ajustes"], SAIDA)
        seg = time.time() - t0
    out = r["gcode"]
    res = {"prusaslicer": dict(TI.resumo_gcode(out), segundos=round(seg,1), gcode=out), "nosso": dict(TI.resumo_gcode(ULTIMO["gcode"]), **ULTIMO.get("resumo", {}))}
    aprender("comparar_prusa", "%s: nosso %s m x PrusaSlicer %s m" % (ULTIMO["nome"], res["nosso"].get("filamento_m"), res["prusaslicer"].get("filamento_m")))
    return res


def conferir(d):
    """EXTRA (o PrusaSlicer não tem): TESTE DE INVERSÃO do G-code que acabou de sair. Lê o G-code, refaz cada camada e
    compara com o corte da peça: contorno, casca coberta, plástico fora e pontes apoiadas, camada por camada."""
    if not ULTIMO.get("gcode"):
        raise ValueError("fatie uma peça primeiro")
    TI = embedded_scan.inversion()
    FT = embedded_scan.slicer()
    import numpy as np
    with TRAVA_PESADA:
        V, F = FT._tri_de_visor(ULTIMO["pecas"])
        P = np.stack([V[:, 0], -V[:, 2], V[:, 1]], 1)
        P[:, 2] -= P[:, 2].min()
        if not ULTIMO["ajustes"].get("manter_posicao"):
            P = FT.na_mesa(V, ULTIMO["ajustes"]["mesa"])
        r = TI.conferir_gcode(ULTIMO["gcode"], P, F, float(ULTIMO["ajustes"]["largura_linha"]), float(ULTIMO["ajustes"]["altura_camada"]))
    aprender("conferir", "%s: contorno %s%%, casca %s%%" % (ULTIMO["nome"], r.get("contorno_iou_pct"), r.get("cobertura_casca_pct")))
    return r


def nivelamento(d):
    """EXTRA para a BLU-3 (nivelamento manual): G-code que leva o bico aos 4 cantos e ao centro, a 0 mm, parando em cada
    ponto (pega a folha de papel), e depois imprime 5 quadradinhos de 1 camada para conferir. Só gera o arquivo."""
    m = d.get("mesa") or [235, 235, 280]
    t = int(d.get("temp_bico") or 205)
    tm = int(d.get("temp_mesa") or 60)
    pausa = int(d.get("pausa_s") or 20)
    mx, my, k = float(m[0]), float(m[1]), 30.0
    pontos = [(k, k), (mx - k, k), (mx - k, my - k), (k, my - k), (mx / 2, my / 2)]
    L = ["; Nivelamento da mesa - TwoTrees BLU-3 V2 i3 (gerado pela Impressora 3D, %s)" % time.strftime("%d/%m/%Y %H:%M"),
         "; Em cada ponto o bico para %d s a 0 mm: passe uma folha de papel e gire o botão da mesa até o papel raspar." % pausa,
         "G90", "M83", "M140 S%d" % tm, "M104 S%d" % t, "G28", "M190 S%d" % tm, "M109 S%d" % t]
    for volta in range(2):
        for i, (x, y) in enumerate(pontos):
            L += ["G1 Z5 F600", "G1 X%.1f Y%.1f F3000" % (x, y), "G1 Z0 F300", "M117 Ponto %d de 5 (volta %d)" % (i + 1, volta + 1), "G4 S%d" % pausa]
    L += ["G1 Z5 F600", "; quadradinhos de 1 camada (20 x 20 mm) para conferir o esmagamento", "G92 E0"]
    area = math.pi * (1.75 / 2) ** 2
    secao = (0.45 - 0.2) * 0.2 + math.pi * 0.1 ** 2
    for x, y in pontos:
        L += ["G1 X%.1f Y%.1f F3000" % (x - 10, y - 10), "G1 Z0.2 F600"]
        yy = y - 10
        dirx = 1
        while yy <= y + 10 + 1e-6:
            xa, xb = (x - 10, x + 10) if dirx > 0 else (x + 10, x - 10)
            L.append("G1 X%.2f Y%.2f E%.5f F1200" % (xb, yy, 20 * secao / area))
            yy += 0.42
            if yy <= y + 10:
                L.append("G1 X%.2f Y%.2f E%.5f F1200" % (xb, yy, 0.42 * secao / area))
            dirx = -dirx
        L += ["G1 E-1.5 F2100", "G1 Z2 F600", "G1 E1.5 F2100"]
    L += ["G1 Z10 F600", "G1 X5 Y%.0f F3000" % (my * 0.85), "M104 S0", "M140 S0", "M84"]
    cam = os.path.join(SAIDA, time.strftime("%Y%m%d_%H%M%S_") + "nivelamento_BLU3.gcode")
    open(cam, "w", encoding="utf-8").write("\n".join(L) + "\n")
    aprender("nivelamento", "gerou G-code de nivelamento")
    return dict(gcode=cam, texto_gcode="\n".join(L) + "\n")


def abrir_3mf(d):
    """3MF (zip) -> triângulos, um objeto por <object>. Coordenadas em mm, Z para cima."""
    import io
    import zipfile
    import xml.etree.ElementTree as ET
    z = zipfile.ZipFile(io.BytesIO(base64.b64decode(d["b64"])))
    nomes = [n for n in z.namelist() if n.lower().endswith(".model")]
    objs = []
    for n in nomes:
        raiz = ET.fromstring(z.read(n))
        for o in raiz.iter():
            if not o.tag.endswith("object"):
                continue
            vs, ts = [], []
            for e in o.iter():
                if e.tag.endswith("vertex"):
                    vs.append([float(e.get("x")), float(e.get("y")), float(e.get("z"))])
                elif e.tag.endswith("triangle"):
                    ts.append([int(e.get("v1")), int(e.get("v2")), int(e.get("v3"))])
            if vs and ts:
                tri = [c for t in ts for i in t for c in vs[i]]
                objs.append(dict(nome=o.get("name") or os.path.basename(d.get("nome", "objeto")), tri=tri))
    if not objs:
        raise ValueError("o 3MF não tem malha")
    return dict(objetos=objs)


def cartoes(_d=None):
    """Cartões SD e pendrives ligados (unidades removíveis do Windows), para "Exportar para o cartão SD"."""
    if os.name != "nt":
        return []
    import ctypes
    import string
    out = []
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    for i, letra in enumerate(string.ascii_uppercase):
        if mask & (1 << i):
            raiz = letra + ":\\"
            if ctypes.windll.kernel32.GetDriveTypeW(raiz) == 2:          # DRIVE_REMOVABLE
                livre = ctypes.c_ulonglong(0)
                ok = ctypes.windll.kernel32.GetDiskFreeSpaceExW(raiz, None, None, ctypes.byref(livre))
                out.append(dict(unidade=raiz, livre_mb=round(livre.value / 2 ** 20) if ok else None))
    return out


def gravar_cartao(d):
    """Copia o G-code fatiado para a raiz do cartão (só quando a pessoa clica)."""
    import shutil
    cam = _arquivo_permitido(d["arquivo"])
    card_text=open(cam,encoding="utf-8",errors="replace").read()
    if post_flash.is_calibration_frame_gcode(card_text,str(d.get("nome") or "")+" "+os.path.basename(cam)):
        raise ValueError("Moldura de calibração: gere e revise pelo cartão dedicado pós-flash; cópia SD genérica bloqueada.")
    if fatiador_local.MARKER in card_text:
        raise ValueError("Trajetória experimental: exportação para cartão bloqueada.")
    unidade = str(d.get("unidade", ""))
    if unidade not in [c["unidade"] for c in cartoes()]:
        raise ValueError("cartão não achado (tire e ponha de novo)")
    nome = "".join(c for c in (d.get("nome") or os.path.basename(cam)[16:] or "peca.gcode") if c.isalnum() or c in "-_.")[:60]
    if not nome.lower().endswith(".gcode"):
        nome += ".gcode"
    destino = os.path.join(unidade, nome)
    shutil.copyfile(cam, destino)
    aprender("cartao", "gravou %s no cartão %s" % (nome, unidade))
    return dict(arquivo=destino)


def salvar(d):
    if fatiador_local.MARKER in str(d.get("texto","")):
        raise ValueError("Trajetória experimental: salvamento como G-code bloqueado.")
    nome = "".join(c for c in (d.get("nome") or "arquivo") if c.isalnum() or c in "-_.")[:60]
    if not nome.lower().endswith((".stl", ".gcode", ".json", ".obj")):
        raise ValueError("tipo de arquivo não permitido")
    cam = os.path.join(SAIDA, time.strftime("%Y%m%d_%H%M%S_") + nome)
    if d.get("b64"):
        open(cam, "wb").write(base64.b64decode(d["b64"]))
    else:
        open(cam, "w", encoding="utf-8").write(d.get("texto", ""))
    aprender(d.get("tipo") or "salvar", "salvou %s" % os.path.basename(cam), [(("arquivo:" + nome), "arquivo " + nome, "arquivo", "pecas")], cam)
    return dict(arquivo=cam)


def foto3d(d):
    """Reconstrói fotos em processo; arquivos servidos pela mesma instância Mesa3D."""
    with TRAVA_PESADA:
        r = embedded_scan.photo(d, SAIDA)
    aprender("foto3d", "foto virou 3D, confiança do recorte %.2f" % r.get("confianca_recorte", 0))
    return r


def video3d(d):
    with TRAVA_PESADA:
        return embedded_scan.video(d,SAIDA)


def foto_exemplos(_d=None):
    pasta = os.path.join(SIMU, "fotos")
    return [dict(nome=n, url="/simulacao/fotos/" + n) for n in sorted(os.listdir(pasta))] if os.path.isdir(pasta) else []


def simulacoes(_d=None):
    out = []
    if os.path.isdir(SIMU):
        info = {}
        try:
            info = json.load(open(os.path.join(SIMU, "LEIA_ME.json"), encoding="utf-8"))
        except Exception:
            pass
        for n in sorted(os.listdir(SIMU)):
            cam = os.path.join(SIMU, n)
            if os.path.isfile(cam) and n.lower().endswith((".stl", ".gcode", ".obj")):
                out.append(dict(nome=n, url="/simulacao/" + n, tamanho=os.path.getsize(cam), caminho=cam, sobre=info.get(n, "")))
    return out


def biblioteca_importada(nome):
    """Serve only catalogued, byte-verified originals. Never sends G-code."""
    import hashlib
    with open(os.path.join(WEB,"biblioteca-importada.json"),encoding="utf-8") as f:
        catalogo=json.load(f)
    item=next((x for x in catalogo["itens"] if x["nome"]==nome and x["abertura"] in ("modelo","visualizacao")),None)
    if item is None or os.path.basename(nome)!=nome or "/" in nome or chr(92) in nome:
        raise ValueError("Arquivo não disponível para abertura na biblioteca.")
    cam=os.path.realpath(os.path.join(BIBLIOTECA_IMPORTADA,nome))
    if os.path.dirname(cam)!=BIBLIOTECA_IMPORTADA or not os.path.isfile(cam):
        raise ValueError("Original ausente. Atualize a instalação com os arquivos da biblioteca.")
    if not 0<item["bytes"]<=20_000_000 or os.path.getsize(cam)!=item["bytes"]:
        raise ValueError("Tamanho do original divergente.")
    with open(cam,"rb") as f:
        dados=f.read(20_000_001)
    digest=hashlib.sha1(("blob %d"%len(dados)).encode("ascii")+bytes(1)+dados).hexdigest()
    if len(dados)!=item["bytes"] or digest!=item["git_blob"]:
        raise ValueError("Integridade do original não confirmada.")
    return dados,TIPOS.get(os.path.splitext(nome)[1].lower(),"application/octet-stream")


def recentes(_d=None):
    out = []
    for n in sorted(os.listdir(SAIDA), reverse=True)[:30]:
        cam = os.path.join(SAIDA, n)
        out.append(dict(nome=n[16:] or n, arquivo=n, url="/saida/" + n, quando=time.strftime("%d/%m %H:%M", time.localtime(os.path.getmtime(cam))), caminho=cam))
    return out


def estado(_d=None):
    return dict(versao=VERSAO, **embedded_scan.status(), prusa=prusa_local.engine_info(), saida=SAIDA, simulacao=SIMU, gep=GEP_ARQ)


GET = {"/api/perfis": perfis, "/api/cartoes": cartoes, "/api/pecas_teste": pecas_teste, "/api/estado": estado, "/api/impressoras": impressoras, "/api/situacao": lambda d: CON.situacao(), "/api/grafo": grafo,
       "/api/simulacoes": simulacoes, "/api/recentes": recentes, "/api/foto_exemplos": foto_exemplos}
POST = {"/api/procurar": procurar, "/api/conectar": conectar, "/api/desconectar": lambda d: (CON.desconectar(), {"ok": True})[1],
        "/api/comando": comando, "/api/imprimir": imprimir, "/api/pausar": lambda d: (CON.pausar(d.get("sim", True)), CON.situacao())[1],
        "/api/cancelar": lambda d: (CON.cancelar(), CON.situacao())[1], "/api/emergencia": lambda d: (CON.emergencia(), CON.situacao())[1],
        "/api/fatiar": _fatiar_guardando, "/api/salvar": salvar, "/api/video3d": video3d, "/api/foto3d": foto3d, "/api/ajustes_perfil": ajustes_perfil,
        "/api/comparar_prusa": comparar_prusa, "/api/conferir": conferir, "/api/nivelamento": nivelamento, "/api/abrir_3mf": abrir_3mf, "/api/gravar_cartao": gravar_cartao,
        "/api/aprender": lambda d: (aprender(d.get("tipo", "uso"), d.get("texto", ""), [tuple(n) for n in d.get("nos", [])]), {"ok": True})[1]}


def usb_r9_select(d):
    with MACHINE_LOCK:return USB_R9.select(d)
def usb_r9_calibration(d):
    with MACHINE_LOCK:return USB_R9.calibration(d)
def usb_r9_feedback(d):
    with MACHINE_LOCK:return USB_R9.feedback(d)
def parada_estado(d):
    return USB_R9.stop_status() if USB_R9.selected else PARADA.status(d)
def parada_cancelar(d):
    with MACHINE_LOCK:
        return USB_R9.stop(d) if USB_R9.selected else OCTO_R8.legacy_stop(d,PARADA)
GET["/api/usb-direto/status"]=lambda d:USB_R9.status()
GET["/api/conhecimento/casos-fdm"]=KNOW.casos_fdm
POST.update({"/api/usb-direto/selecionar":usb_r9_select,"/api/usb-direto/calibracao-z":usb_r9_calibration,"/api/usb-direto/feedback":usb_r9_feedback})
GET["/api/parada/estado"] = parada_estado
POST["/api/parada/cancelar"] = parada_cancelar
def octo_preparar(d):
    with MACHINE_LOCK:
        f=ULTIMO.get("gcode")
        if not f or d.get("arquivo") != f or ULTIMO.get("motor") != "SCAN3D integrado" or ULTIMO.get("experimental"):
            raise ValueError("Fatie a cena atual com SCAN3D antes de preparar o gate.")
        path=os.path.realpath(f)
        if not path.startswith(os.path.realpath(SAIDA)+os.sep) or not path.lower().endswith(".gcode"):
            raise ValueError("Arquivo fora da saída local.")
        with open(path,"rb") as g: raw=g.read(20_000_001)
        if len(raw)>20_000_000: raise ValueError("Arquivo acima do limite.")
        text=raw.decode("utf-8")
        return OCTO_R8.prepare(text, ULTIMO["ajustes"]["mesa"], {**d,"nome":ULTIMO.get("nome")})
def octo_modo(d):
    with MACHINE_LOCK: return OCTO_R8.configure(d)
def octo_acao(d):
    with MACHINE_LOCK: return OCTO_R8.action(d)
def octo_z(d):
    with MACHINE_LOCK: return OCTO_R8.calibration(d)
GET["/api/octoprint/status"] = lambda d: {"mode":False,"telemetry":{"state":"usb_direto"},"queue":[],"message":"USB direto selecionado. OctoPrint não consultado."} if USB_R9.selected else OCTO_R8.status()
POST.update({"/api/octoprint/modo":octo_modo,"/api/octoprint/preparar":octo_preparar,
             "/api/octoprint/acao":octo_acao,"/api/octoprint/calibracao-z":octo_z})
# Nenhum comando USB em paralelo ao dono OctoPrint. Rotas de dados/fatiamento continuam independentes.
R8_SERIAL_ROUTES={"/api/procurar","/api/conectar","/api/desconectar","/api/comando","/api/imprimir","/api/pausar","/api/cancelar","/api/emergencia","/api/qualificacao/robin","/api/qualificacao/robin/frio","/api/assistente/acao","/api/calibracao/acao","/api/pos-flash/acao","/api/teste/primeira-camada/enviar","/api/teste/primeira-camada/parar","/api/teste/primeira-camada","/api/teste/iniciar","/api/teste/diagnosticar","/api/nivelamento"}
GET["/api/deteccao/pnp"] = printer_discovery.deep_inventory
def robin_status(d):
    with MACHINE_LOCK:
        return ROBIN_QUALIFICATION.status(CON)
def robin_action(d):
    with MACHINE_LOCK:
        return ROBIN_QUALIFICATION.action(CON,d)
GET["/api/qualificacao/robin"] = robin_status
POST["/api/qualificacao/robin"] = robin_action
def robin_cold_status(d):
    with MACHINE_LOCK:
        return ROBIN_FAMILY_XY.status(CON)
def robin_cold_action(d):
    with MACHINE_LOCK, CON.trava:
        if d.get("acao")=="diagnosticar":
            return ROBIN_FAMILY_XY.diagnostic(CON,d)
        if d.get("acao")=="preparar":
            return ROBIN_FAMILY_XY.prepare(CON,d)
        if d.get("acao")=="executar":
            return ROBIN_FAMILY_XY.run(CON,d)
        if d.get("acao")=="observar":
            return ROBIN_FAMILY_XY.observe(CON,d)
        raise ValueError("Ação de qualificação fria desconhecida.")
GET["/api/qualificacao/robin/frio"] = robin_cold_status
POST["/api/qualificacao/robin/frio"] = robin_cold_action
GET["/api/firmware/catalogo"] = lambda d: firmware_catalog.catalog({})
POST["/api/firmware/catalogo"] = lambda d: firmware_catalog.catalog(d.get("evidencias",{}))
POST["/api/firmware/catalogo/download"] = FIRMWARE_CATALOG.download

def instalacao_catalogo(_d=None):
    with MACHINE_LOCK:
        return FIRMWARE_LIBRARY.status(CON)

def instalacao_backup_config(d):
    with MACHINE_LOCK:
        return FIRMWARE_LIBRARY.capture_settings(CON,d)

GET["/api/instalacao/catalogo"] = instalacao_catalogo
POST["/api/instalacao/backup_config"] = instalacao_backup_config
GET.update({"/api/gerencia":MANAGER.info,"/api/sessao":MANAGER.session,"/api/sessao/anterior":MANAGER.previous})
POST.update({"/api/sessao":MANAGER.save,"/api/plugins/registrar":MANAGER.plugin})
GET.update({"/api/autosave":CONT.auto,"/api/autosave/anterior":CONT.previous})
GET["/api/sessao/status"] = lambda d: {**MANAGER.checkpoints(), **CONT.checkpoints()}
POST.update({"/api/autosave":CONT.save,"/api/vinculo/novo":CONT.issue,"/api/vinculo/entrar":CONT.exchange,"/api/vinculo/status":CONT.status,"/api/vinculo/revogar":CONT.revoke})
POST["/api/frota/diagnostico"] = frota_api.probe
POST.update({"/api/sensores/consulta":sensores.query,"/api/sensores/calibracao":sensores.calibrate})
GET.update({"/api/conhecimento":KNOW.summary,"/api/conhecimento/catalogo":KNOW.catalog})
POST.update({"/api/conhecimento/diagnostico":KNOW.diagnose,"/api/conhecimento/caso":KNOW.record,"/api/conhecimento/exportar":KNOW.export,"/api/conhecimento/sugestoes":KNOW.suggestions,"/api/conhecimento/exportar-mnemos":KNOW.export_mnemos})

def encerrar(_d):
    if OCTO_R8.run: raise ValueError("Aguarde o fim do trabalho OctoPrint supervisionado antes de fechar.")
    if CON.situacao().get("imprimindo") or CON.situacao().get("conectado"):
        raise ValueError("Desconecte a impressora e conclua qualquer trabalho antes de fechar.")
    threading.Timer(0.5, SERVIDOR.shutdown).start()
    return {"ok": True}
POST["/api/encerrar"] = encerrar
def primeira_camada_confirmada(d):
    with MACHINE_LOCK:
        center=POST_FLASH.generation_center(CON,d)
        result=primeira_camada.generate({**d,"centro_confirmado_mm":center,"area_confirmada_mm":POST_FLASH.public()["area_logica_mm"]})
        result["recibo_usb"]=FRAME_USB.register(CON,d,result)
        return result
def moldura_usb_enviar(d):
    with MACHINE_LOCK,CON.trava:
        return FRAME_USB.dispatch(CON,d)
def moldura_usb_parar(d):
    with MACHINE_LOCK:
        return FRAME_USB.stop(CON,d)
GET["/api/teste/primeira-camada/status"]=lambda d:FRAME_USB.status(CON)
POST.update({"/api/teste/primeira-camada":primeira_camada_confirmada,
             "/api/teste/primeira-camada/enviar":moldura_usb_enviar,
             "/api/teste/primeira-camada/parar":moldura_usb_parar})
def preflight_com_compatibilidade(d):
    texto=d.get("gcode","")
    mesa=tuple(map(float,d.get("mesa",[235,235,280])))
    report=gcode_preflight.audit(texto,mesa)
    if not USB_R9.selected or not report['aprovado_estatico']:
        return report
    try:
        _,result=usb_direto_r9.plan(texto,mesa,dict(CON.situacao().get("info",{})))
        return result
    except ValueError as exc:
        report['aprovado_estatico']=False
        report['total_alertas']+=1
        report['alertas'].append({'linha':0,'erro':str(exc)})
        report['compatibilidade_usb']={'bloqueado':True,'motivo':str(exc),'sha256_origem':report['sha256']}
        return report

POST.update({"/api/teste/labirinto-gcode":lambda d:calibracao_labirinto.generate(d.get("ajustes") or {},SAIDA),"/api/gcode/preflight":preflight_com_compatibilidade,"/api/teste/iniciar":teste_iniciar,"/api/teste/diagnosticar":teste_diagnosticar})
GET["/api/prusa/status"] = lambda d: prusa_local.engine_info()
# Pesquisa exclusivamente offline: sem ações na conexão, não retorna G-code de envio.
GET["/api/pesquisa/fatiadores"] = lambda d: pesquisa_fatiadores.fontes()
POST["/api/pesquisa/avaliar_gcodes"] = pesquisa_fatiadores.compare
def pesquisa_bancada(d):
    if CON.situacao().get("imprimindo"):
        raise ValueError("Aguarde o término da impressão para experimentar motores.")
    if not TRAVA_PESADA.acquire(blocking=False):
        raise ValueError("Há outra operação de geometria em andamento.")
    try:
        report=pesquisa_fatiadores.benchmark(d)
        report["recibo"]=pesquisa_fatiadores.receipt(report,DADOS)
        return report
    finally:
        TRAVA_PESADA.release()
POST["/api/pesquisa/bancada"] = pesquisa_bancada

def assistente_acao(d):
    with MACHINE_LOCK:
        return printer_setup.setup_action(CON,d)

def desconectar_seguro(d):
    with MACHINE_LOCK:
        if CON.situacao().get('imprimindo') or (CON.trab and CON.trab.is_alive()): raise ValueError('Conclua o encerramento do envio antes de desconectar.')
        CON.desconectar()
        return {'ok':True}

POST['/api/desconectar']=desconectar_seguro
POST['/api/assistente/acao']=assistente_acao

def calibracao_mesa_acao(d):
    with MACHINE_LOCK:
        return BED_CALIBRATION.action(CON,d)

POST['/api/calibracao/acao']=calibracao_mesa_acao
def pos_flash_acao(d):
    with MACHINE_LOCK:
        return POST_FLASH.action(CON,d)
GET['/api/pos-flash/status']=lambda d:pos_flash_acao({"acao":"status"})
POST['/api/pos-flash/acao']=pos_flash_acao
def recuperacao_identidade(report):
    checkpoint=report.get('checkpoint')
    current=dict(CON.info)
    if current.get('porta') and current.get('porta')!='VIRTUAL':
        evidence=next((p for p in SW.listar_portas() if p.get('porta')==current.get('porta')), {})
        # Never use an old fingerprint as evidence of a currently attached USB instance.
        current.pop('instancia_usb_sha256',None)
        if evidence.get('instancia_usb_sha256'):
            current['instancia_usb_sha256']=evidence['instancia_usb_sha256']
    if not CON.porta or current.get('porta')=='VIRTUAL':
        current={}
    report['identidade_impressora']=recovery_lab.compare_device(checkpoint.get('impressora') if checkpoint else None,current)
    return report

def recuperacao_ultimo(_d):
    return recuperacao_identidade(CON.journal.latest())

def recuperacao_detalhe(d):
    return recuperacao_identidade(CON.journal.detail(d.get('id')))

def recuperacao_historico(d):
    if not isinstance(d,dict) or set(d)-{'query','status','limit','cursor'}:
        raise ValueError('Filtros desconhecidos.')
    return CON.journal.history(**d)

def laboratorio_recuperacao(d):
    if not isinstance(d,dict) or set(d)-{'cenario','mesa'}:
        raise ValueError('Laboratório aceita apenas cenário e dimensões; não recebe comandos.')
    if not RECOVERY_LAB_LOCK.acquire(blocking=False):
        raise ValueError('Já existe um cenário de laboratório em execução.')
    try:
        scenario=d.get('cenario')
        mesa=d.get('mesa',[235,235,280])
        if scenario in virtual_planner.PLANNER_CASES:
            return virtual_planner.run_planner_case(scenario,mesa)
        return recovery_lab.run_virtual_recovery(scenario,mesa)
    finally:
        RECOVERY_LAB_LOCK.release()

def recuperacao_exportar(d):
    if not isinstance(d,dict) or set(d)-{'id'}:
        raise ValueError('Parâmetros de exportação inválidos.')
    return recovery_archive.export_archive(CON.journal,d.get('id'))

def recuperacao_importar(d):
    if not isinstance(d,dict) or set(d)!={'archive'}:
        raise ValueError('Pacote de importação inválido.')
    with MACHINE_LOCK:
        if CON.situacao().get('imprimindo') or (CON.trab and CON.trab.is_alive()):
            raise ValueError('Aguarde o encerramento do envio antes de importar o histórico.')
        return recovery_archive.import_archive(CON.journal,d['archive'])

POST['/api/recuperacao/exportar']=recuperacao_exportar
POST['/api/recuperacao/importar']=recuperacao_importar
GET['/api/recuperacao/ultimo']=recuperacao_ultimo
POST['/api/recuperacao/historico']=recuperacao_historico
POST['/api/recuperacao/detalhe']=recuperacao_detalhe
POST['/api/recuperacao/verificar']=lambda d:CON.journal.verify(d.get('id'))
GET['/api/recuperacao/armazenamento']=lambda d:CON.journal.storage()
POST['/api/recuperacao/laboratorio']=laboratorio_recuperacao
POST['/api/recuperacao/original']=lambda d:CON.journal.original(d.get('id'))
GET["/api/impressao/visualizacao"]=lambda d:print_monitor_projection.current_projection(CON)
GET["/api/teste/sintomas"] = lambda d: [{"id":k,"nome":v[0]} for k,v in teste_guiado.SYMPTOMS.items()]

class H(BaseHTTPRequestHandler):
    server_version = "Impressora3D/1.0"

    def log_message(self, *a):
        pass

    def _resp(self, cod, corpo, tipo="application/json; charset=utf-8"):
        if not isinstance(corpo, (bytes, bytearray)):
            corpo = json.dumps(corpo, ensure_ascii=False).encode("utf-8")
        self.send_response(cod)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(corpo)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(corpo)

    def _arquivo(self, base, rel):
        alvo = os.path.abspath(os.path.join(base, unquote(rel).lstrip("/\\")))
        if not alvo.startswith(os.path.abspath(base) + os.sep) or not os.path.isfile(alvo):
            return self._resp(404, {"erro": "não achei"})
        conteudo = open(alvo, "rb").read()
        if base == WEB and os.path.basename(alvo) in ("index.html", "central.html"):
            conteudo = conteudo.replace(b'<script src="preview.js">', b'<script>window.MESA_LOCAL_SERVER=true;</script><script src="preview.js">', 1)
        self._resp(200, conteudo, TIPOS.get(os.path.splitext(alvo)[1].lower(), "application/octet-stream"))

    def do_GET(self):
        if self.headers.get("Host") not in ("127.0.0.1:%d" % PORTA, "localhost:%d" % PORTA):
            return self._resp(403, {"erro": "host não permitido"})
        u = urlparse(self.path)
        try:
            if u.path == "/distribuicao/":
                # Redirect old bookmarks into the native app's internal installation modal.
                self.send_response(302)
                self.send_header("Location", "/?instalacao=1")
                self.send_header("Cache-Control", "no-store")
                self.end_headers()
                return
            if u.path in GET:
                return self._resp(200, GET[u.path]({}))
            if u.path.startswith("/biblioteca-importada/"):
                try:
                    dados,tipo=biblioteca_importada(unquote(u.path[len("/biblioteca-importada/"):]))
                except ValueError as e:
                    return self._resp(400,{"erro":str(e)})
                return self._resp(200,dados,tipo)
            if u.path.startswith("/simulacao/"):
                return self._arquivo(SIMU, u.path[len("/simulacao/"):])
            if u.path.startswith("/teste/"):
                return self._arquivo(PECAS_TESTE, u.path[len("/teste/"):])
            if u.path.startswith("/saida/"):
                return self._arquivo(SAIDA, u.path[len("/saida/"):])
            return self._arquivo(WEB, "index.html" if u.path in ("/", "") else u.path)
        except Exception as e:
            traceback.print_exc()
            self._resp(500, {"erro": str(e)})

    def do_POST(self):
        u = urlparse(self.path)
        if self.headers.get("Host") not in ("127.0.0.1:%d" % PORTA, "localhost:%d" % PORTA) or self.headers.get("Origin") not in (None, "http://127.0.0.1:%d" % PORTA, "http://localhost:%d" % PORTA):
            return self._resp(403, {"erro": "origem não permitida"})
        try: n = int(self.headers.get("Content-Length") or 0)
        except ValueError: return self._resp(400, {"erro": "tamanho inválido"})
        if n < 0: return self._resp(400, {"erro": "tamanho inválido"})
        if n > 120 * 2 ** 20:
            return self._resp(413, {"erro": "arquivo grande demais (máx. 120 MB)"})
        try:
            d = json.loads(self.rfile.read(n) or b"{}")
            if u.path not in POST:
                return self._resp(404, {"erro": "rota desconhecida"})
            if u.path.startswith("/api/octoprint/") and USB_R9.selected:raise ValueError("USB direto selecionado. Libere a conexão primeiro.")
            if u.path in R8_SERIAL_ROUTES:
                with MACHINE_LOCK:
                    if not USB_R9.selected:
                        gate=OCTO_R8.usb_gate()
                        if gate['blocked']:raise ValueError(gate['reason'])
                    result=POST[u.path](d)
                return self._resp(200,result)
            self._resp(200, POST[u.path](d))
        except Exception as e:
            traceback.print_exc()
            self._resp(400, {"erro": str(e)})


def main():
    threading.Thread(target=_vigia_portas, daemon=True).start()
    global SERVIDOR
    srv = SERVIDOR = ThreadingHTTPServer(("127.0.0.1", PORTA), H)
    print("Impressora 3D em http://127.0.0.1:%d" % PORTA)
    srv.serve_forever()


if __name__ == "__main__":
    main()
