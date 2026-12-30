"""Bancada de evidência offline; não envia G-code, não muda perfil nem firmware."""
from pathlib import Path
import configparser, hashlib, json, math, tempfile, time, uuid
from subprocess import TimeoutExpired
import gcode_preflight
import teste_guiado

ROOT=Path(__file__).resolve().parent
SOURCES=ROOT/"motores_embutidos"/"FATIADORES-FONTES.json"
ENGINES=("SCAN3D","PrusaSlicer","OrcaSlicer","CuraEngine")
MAX_GCODE=3_000_000
MAX_MESH=4_000_000

def catalog():
    return json.loads(SOURCES.read_text(encoding="utf8"))

def reference():
    """Leitura exclusiva de perfil distribuído. Não carrega caminhos D:/ ou ambiente do usuário."""
    cfg=configparser.ConfigParser(interpolation=None)
    cfg.read(ROOT/"perfil_local.ini",encoding="utf8")
    p=cfg["printer:TwoTrees BLU-3 V2 - Direct Drive (0.4mm nozzle)"]
    xy=[tuple(float(t) for t in v.split("x")) for v in p["bed_shape"].split(",")]
    ref=catalog()["referencia_usuario"]
    fields={"mesa_mm":[max(x[0] for x in xy)-min(x[0] for x in xy),max(x[1] for x in xy)-min(x[1] for x in xy),float(p["max_print_height"])],
            "firmware":p["gcode_flavor"].title(),"bico_mm":float(p["nozzle_diameter"]),"filamento_mm":float(p["filament_diameter"]),"retracao_mm":float(p["retract_length"]),"retracao_mm_s":float(p["retract_speed"])}
    if fields["mesa_mm"]!=ref["mesa_mm"]:
        raise ValueError("Referência de bancada diverge do catálogo; revise sem promover automaticamente.")
    return {**ref,**fields,"perfil_sha256":hashlib.sha256((ROOT/"perfil_local.ini").read_bytes()).hexdigest()}

def assessment(preset, ref=None):
    ref=ref or reference()
    reasons=[];alerts=[]
    if str(preset.get("firmware","")).casefold()!=str(ref["firmware"]).casefold():
        reasons.append("dialeto de firmware diferente")
    size=preset.get("mesa_mm")
    if not isinstance(size,list) or len(size)!=3 or not all(isinstance(x,(int,float)) and not isinstance(x,bool) and math.isfinite(x) and x>0 for x in size):
        reasons.append("envelope ausente ou inválido")
    elif any(x>y+1e-8 for x,y in zip(size,ref["mesa_mm"])):
        reasons.append("envelope excede o perfil declarado")
    elif size!=ref["mesa_mm"]:
        alerts.append("envelope menor/diferente; comparação apenas conservadora")
    for k,t in (("bico_mm",.01),("filamento_mm",.01),("retracao_mm",.5),("retracao_mm_s",5)):
        v=preset.get(k)
        if not isinstance(v,(int,float)) or isinstance(v,bool) or not math.isfinite(v) or v<=0:
            alerts.append(k+" sem evidência")
        elif abs(v-ref[k])>t:
            reasons.append(k+" diverge do perfil direct drive declarado")
    return {"id":preset.get("id"),"nome":preset.get("nome"),"bloqueios":reasons,"ressalvas":alerts,
            "comparacao_nominal_possivel":not reasons,"validacao_fisica":False,"permitir_envio":False,
            "aviso":"Comparação documental; não prova firmware, extrusora, placa, calibração ou limites reais."}

def status_componentes():
    """Read-only integrity check of fixed internal candidates. No runtime launch or download."""
    rows=[]
    for engine in ("OrcaSlicer","CuraEngine"):
        row={"motor":engine,"arquivos_presentes":False,"materializado":False,"integridade_verificada":False,
             "manifesto_sha256":None,"arquivos_runtime":0,"bytes_runtime":0,"validacao_fisica":False,"permitir_envio":False}
        try:
            import staged_slicer_lab as staged
            root=staged.component_root(engine)
            row["arquivos_presentes"]=root.is_dir()
            if root.is_dir():
                m=staged.verify(root,engine)
                notice=json.loads((root/"NOTICE.json").read_text(encoding="utf8"))
                row.update(materializado=True,integridade_verificada=True,manifesto_sha256=hashlib.sha256((root/"manifest.json").read_bytes()).hexdigest(),
                           arquivos_runtime=m["runtime_files"],bytes_runtime=m["runtime_bytes"],variante=notice.get("layout","candidato interno"),
                           aviso="Integridade de arquivos confirmada; não é homologação física.")
        except (ValueError,OSError,ImportError,KeyError,RuntimeError) as e:
            row["erro"]=str(e)[:350]
        rows.append(row)
    return rows

def fontes():
    c=catalog();r=reference()
    return {"schema":c["schema"],"referencia":r,"fontes":c["fontes"],"artefatos":c["artefatos"],"componentes_experimentais":status_componentes(),"presets":[{**p,"avaliacao":assessment(p,r)} for p in c["presets"]],
            "recomendações":["Não usar SK1/SP-5 Klipper em BlueR Marlin.","Não importar retração 8 mm do Cura BlueR genérico no direct drive.","Confirmar revisão de placa, drivers e firmware na máquina antes de qualquer ação física."]}

def inspect_candidate(engine,text,provenance="declarado"):
    if engine not in ENGINES:raise ValueError("Motor não catalogado.")
    if not isinstance(text,str) or not text.strip() or len(text.encode("utf8"))>MAX_GCODE:
        raise ValueError("G-code vazio ou maior que 3 MB.")
    ref=reference()
    static=gcode_preflight.audit(text,tuple(ref["mesa_mm"]),max_nozzle=ref["limite_preflight_bico_c"],max_bed=ref["limite_preflight_mesa_c"])
    metrics=teste_guiado.inspect_gcode(text)
    return {"motor":engine,"proveniencia":provenance,"sha256":hashlib.sha256(text.encode("utf8")).hexdigest(),
            "preflight":static,"metricas":metrics,"candidato_estatico":bool(static["aprovado_estatico"] and metrics["depositos"] and metrics["extrusao_xy_descontada_retracao_mm"]>0),
            "validacao_fisica":False,"permitir_envio":False}

def compare(d):
    """Importa G-codes textuais explicitamente fornecidos, não busca pastas nem reenvia ao firmware."""
    if not isinstance(d,dict) or set(d)!={"candidatos"}:raise ValueError("Informe somente candidatos.")
    rows=d["candidatos"]
    if not isinstance(rows,list) or not 1<=len(rows)<=4:raise ValueError("Use de 1 a 4 candidatos.")
    results=[]
    for row in rows:
        if not isinstance(row,dict) or set(row)!={"motor","texto"}:raise ValueError("Cada candidato contém motor e texto.")
        results.append(inspect_candidate(row["motor"],row["texto"]))
    return {"schema":"mesa3d.lab-gcode.v1","resultados":results,"validacao_fisica":False,"automatico_envio":False,
            "comparavel_mesma_peca":False,"aviso":"Origem/mesmo modelo foram declarados, não verificados; não eleger vencedor físico."}

def benchmark(d):
    """Experimenta os motores já integrados com a mesma malha e parâmetros de laboratório.
    Não publica G-code, não instala dependência, não acessa portas ou perfil externo.
    """
    if not isinstance(d,dict) or set(d)-{"pecas","altura_camada","otimizar_trajetos"}:raise ValueError("Laboratório aceita peças, altura de camada e opção experimental.")
    optimize=d.get("otimizar_trajetos",False)
    if type(optimize) is not bool:raise ValueError("Opção experimental de trajetos exige booleano.")
    p=d.get("pecas")
    if not isinstance(p,list) or not 1<=len(p)<=8 or sum(len(json.dumps(x)) for x in p)>MAX_MESH:raise ValueError("Use até 8 peças/4 MB.")
    h=d.get("altura_camada",.2)
    if isinstance(h,bool) or not isinstance(h,(int,float)) or not math.isfinite(h) or not .1<=h<=.32:raise ValueError("Altura de laboratório fora de 0,1–0,32 mm.")
    ref=reference()
    from fatiador_local import decode
    meshes=[decode(x) for x in p]
    v=[pt for verts,faces in meshes for pt in verts]
    if not v or any(x<-.0001 or x>ref["mesa_mm"][i]+.0001 for pt in v for i,x in enumerate(pt)):
        raise ValueError("Geometria fora da bancada declarada.")
    n=math.ceil(max(pt[2] for pt in v)/h)
    if not 1<=n<=500 or n*sum(len(faces) for verts,faces in meshes)>2_000_000:
        raise ValueError("Complexidade acima do limite do laboratório; escolha amostra menor.")
    a=dict(mesa=ref["mesa_mm"],bico=ref["bico_mm"],filamento=ref["filamento_mm"],altura_camada=h,primeira_camada=h,largura_linha=.42,
           paredes=2,camadas_topo=4,camadas_base=3,preenchimento=15,padrao="grade",retracao=ref["retracao_mm"],vel_retracao=ref["retracao_mm_s"],
           temp_bico=205,temp_bico_primeira=205,temp_mesa=60,vel_parede=40,vel_preenchimento=50,vel_viagem=120,vel_primeira=20,suporte=False,saia=False,manter_posicao=True)
    r=[]
    import embedded_scan, prusa_local
    with tempfile.TemporaryDirectory(prefix="mesa3d-lab-slicer-") as temp:
        for name,fn in (
            ("SCAN3D",lambda:embedded_scan.slicer().fatiar(p,a)["gcode"]),
            ("PrusaSlicer",lambda:prusa_local.slice_model(p,a,temp)["texto_gcode"]),
        ):
            t=time.monotonic()
            try:
                if name=="PrusaSlicer":
                    # In Windows, do not run a separate installed slicer from PATH.
                    if not prusa_local.engine_info().get("embutido"):raise ValueError("Motor portátil interno ainda indisponível para esta plataforma.")
                row=inspect_candidate(name,fn(),"motor interno efetivamente executado em laboratório")
            except (ValueError,ImportError,OSError,KeyError,TimeoutExpired) as e:
                row={"motor":name,"erro":str(e)[:500],"candidato_estatico":False,"validacao_fisica":False,"permitir_envio":False}
            row["segundos_lab"]=round(time.monotonic()-t,3)
            r.append(row)
    for name in ("OrcaSlicer","CuraEngine"):
        t=time.monotonic()
        try:
            import staged_slicer_lab as staged
            if not staged.component_root(name).is_dir():
                raise ValueError("Componente experimental ainda não presente neste pacote.")
            row=staged.run_benchmark_candidate(name,p,a,n)
        except (ValueError,ImportError,OSError,RuntimeError,KeyError,TimeoutExpired) as e:
            row={"motor":name,"erro":str(e)[:500],"candidato_estatico":False,"validacao_fisica":False,"permitir_envio":False}
        row["segundos_lab"]=round(time.monotonic()-t,3)
        r.append(row)
    if optimize:
        t=time.monotonic()
        try:
            candidate={**a,"otimizar_trajetos":True}
            row=inspect_candidate("SCAN3D",embedded_scan.slicer().fatiar(p,candidate)["gcode"],"motor interno com opção de trajetos conservadores")
        except (ValueError,ImportError,OSError,RuntimeError,KeyError,TimeoutExpired) as e:
            row={"motor":"SCAN3D","erro":str(e)[:500],"candidato_estatico":False,"validacao_fisica":False,"permitir_envio":False}
        row["variante"]="trajetos conservadores experimental"
        row["ajuste_variante"]={"otimizar_trajetos":True}
        row["segundos_lab"]=round(time.monotonic()-t,3)
        r.append(row)
    geometry=hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    params=hashlib.sha256(json.dumps(a,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
    return {"schema":"mesa3d.lab-fatiadores.v1","geometria_sha256":geometry,"parametros_sha256":params,"ajustes_lab":a,"resultados":r,
            "comparavel_mesma_peca":True,"paridade_exata_estrategias":False,"validacao_fisica":False,"automatico_envio":False,
            "aviso":"Mesmos valores nominais, motores podem usar estratégias diferentes. Nenhum resultado é um print físico confirmado."}

def receipt(report, root):
    """Histórico de evidência local, sem G-code bruto nem cópia de perfil/configuração.
    Só os observáveis do laboratório, nunca o sucesso físico; sem promoção automática.
    """
    if report.get("schema")!="mesa3d.lab-fatiadores.v1" or report.get("validacao_fisica") is not False or report.get("automatico_envio") is not False:
        raise ValueError("Recibo de laboratório inválido.")
    folder=Path(root).resolve()/"laboratorio-fatiadores"
    folder.mkdir(parents=True,exist_ok=True)
    token=uuid.uuid4().hex
    target=folder/(token+".json")
    body=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False).encode()
    if len(body)>1_000_000:raise ValueError("Recibo grande demais.")
    with target.open("xb") as fh:fh.write(body)
    return {"id":token,"sha256":hashlib.sha256(body).hexdigest(),"tipo":"resultado de laboratório, nunca homologação física"}
