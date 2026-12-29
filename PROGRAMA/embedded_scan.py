"""Integração in-process dos motores próprios SCAN3D; sem outro servidor."""
from pathlib import Path
import importlib, base64, json, math, uuid, tempfile
from functools import lru_cache

def _load(name):
    try:
        return importlib.import_module("motores_embutidos.scan3d." + name)
    except ImportError as e:
        raise ValueError("Motor SCAN3D integrado incompleto; repare a instalação Mesa3D: " + str(e)) from e

def slicer():
    return _load("fatiador")

def inversion():
    return _load("inversao")

@lru_cache(maxsize=1)
def status():
    available=dict(scan3d=False,scan3d_foto=False,scan3d_video=False,erros={})
    try:
        slicer()
        available["scan3d"]=True
    except ValueError as e:
        available["erros"]["scan3d"]=str(e)
    try:
        for name in ("contorno","modelagem","reconstrucao","linhas","render"):
            _load(name)
        import skimage.measure
        available["scan3d_foto"]=True
    except (ValueError,ImportError) as e:
        available["erros"]["scan3d_foto"]=str(e)
    if available["scan3d_foto"]:
        try:
            _load("escanear"); _load("rastreio")
            available["scan3d_video"]=True
        except ValueError as e:
            available["erros"]["scan3d_video"]=str(e)
    return available

def _image(value, C):
    s=str(value or "")
    if "," in s[:100]:
        s=s.split(",",1)[1]
    if len(s)>40_000_000:
        raise ValueError("Imagem excede o limite de 30 MB.")
    try:
        data=base64.b64decode(s,validate=True)
    except (TypeError,ValueError) as e:
        raise ValueError("Imagem em base64 inválida.") from e
    img,_=C.ler_imagem(data)
    if img.shape[0]*img.shape[1]>16_000_000:
        raise ValueError("Imagem excede 16 megapixels.")
    return img

def photo(d,outdir):
    """Silhuetas/fotos em memória; sem serviços, diretórios externos ou hardware."""
    import cv2
    C,M,RC=(_load(n) for n in ("contorno","modelagem","reconstrucao"))
    extras=d.get("extras",[]) or []
    if not isinstance(extras,list) or len(extras)>5:
        raise ValueError("Use no máximo seis fotos.")
    h=float(d.get("altura_mm",100))
    if not math.isfinite(h) or not .5<=h<=5000:
        raise ValueError("Altura entre 0,5 e 5000 mm.")
    img=_image(d.get("imagem"),C)
    seg=C.segmentar(img,caixa=d.get("caixa"),ponto=d.get("ponto"))
    def angle(v):
        x=float(v)
        if not math.isfinite(x) or abs(x)>360:
            raise ValueError("Ângulo inválido.")
        return x
    fotos=[RC.Vista(seg["mascara"],img,angle(d.get("yaw",0)),angle(d.get("pitch",10)),nome="foto1")]
    for k,extra in enumerate(extras):
        im2=_image(extra.get("imagem"),C)
        s2=C.segmentar(im2,caixa=extra.get("caixa"),ponto=extra.get("ponto"))
        fotos.append(RC.Vista(s2["mascara"],im2,angle(extra.get("yaw",90)),angle(extra.get("pitch",10)),yaw_aproximado=bool(extra.get("aproximado",True)),nome="foto%d"%(k+2)))
    malha,rel=RC.reconstruir(fotos,altura_mm=h,res=int(max(48,min(128,int(d.get("res",112))))),simetria=bool(d.get("simetria",True)),nome="foto3d")
    rot,nomes=RC.camadas_da_malha(malha)
    malha.rotulos=rot
    base=Path(outdir).resolve()
    path=base/("scan3d_foto_"+uuid.uuid4().hex)
    path.mkdir(parents=True)
    arqs=M.exportar_tudo(malha,str(path),"foto3d",formatos=("stl","obj","dxf","ply"),nomes_rotulos=nomes)
    links={}
    for key,val in arqs.items():
        generated=Path(val).resolve()
        if not generated.is_relative_to(path) or not generated.is_file():
            raise ValueError("Arquivo do SCAN3D fora da saída permitida.")
        links[key]="/saida/"+generated.relative_to(base).as_posix()
    ok,preview=cv2.imencode(".png",C.desenhar(img,seg))
    if not ok:
        raise ValueError("Falha ao codificar prévia.")
    return dict(modelo=malha.para_visor(),evidencia=RC.malha_evidencia(malha).para_visor(),relatorio=json.loads(json.dumps(rel,default=lambda o:o.tolist() if hasattr(o,"tolist") else str(o))),
                recorte="data:image/png;base64,"+base64.b64encode(preview.tobytes()).decode(),confianca_recorte=seg["confianca"],arquivos=links,motor="SCAN3D integrado",experimental=True,avisos=["Reconstrução por silhuetas; validação geométrica e física pendente."])

def video(d,outdir):
    """Motor próprio SCAN3D sobre um vídeo enviado, amostrado; jamais abre câmera."""
    import cv2
    sc,RC=(_load(n) for n in ("escanear","reconstrucao"))
    if set(d)-{"video","formato","altura_mm","volta_graus","res","pitch"}:
        raise ValueError("Parâmetros de vídeo desconhecidos.")
    ext=str(d.get("formato") or "").lower()
    if ext not in (".mp4",".avi",".mkv",".mov",".webm",".m4v"):
        raise ValueError("Formato de vídeo inválido.")
    s=str(d.get("video") or "")
    if "," in s[:100]:s=s.split(",",1)[1]
    if not s or len(s)>28_000_000:
        raise ValueError("Use um vídeo com até 20 MB.")
    try: data=base64.b64decode(s,validate=True)
    except (TypeError,ValueError) as e:raise ValueError("Vídeo em base64 inválido.") from e
    if not data or len(data)>20_000_000:
        raise ValueError("Use um vídeo com até 20 MB.")
    signatures={".avi":data[:4]==b"RIFF" and data[8:12]==b"AVI ", ".mp4":data[4:8]==b"ftyp", ".mov":data[4:8]==b"ftyp", ".m4v":data[4:8]==b"ftyp", ".mkv":data[:4]==bytes.fromhex("1a45dfa3"), ".webm":data[:4]==bytes.fromhex("1a45dfa3")}
    if not signatures[ext]:raise ValueError("Conteúdo não corresponde ao formato de vídeo declarado.")
    altura=float(d.get("altura_mm",100));volta=float(d.get("volta_graus",360));pitch=float(d.get("pitch",10))
    if not all(math.isfinite(n) for n in (altura,volta,pitch)) or not .5<=altura<=5000 or not 30<=volta<=720 or not -45<=pitch<=45:
        raise ValueError("Altura, volta ou inclinação inválida.")
    quadros=[]
    with tempfile.TemporaryDirectory(prefix="mesa3d-video-") as temp:
        p=Path(temp)/("video"+ext)
        p.write_bytes(data)
        cap=cv2.VideoCapture(str(p),cv2.CAP_FFMPEG)
        try:
            if not cap.isOpened():raise ValueError("Não consegui abrir o arquivo de vídeo.")
            meta=cap.get(cv2.CAP_PROP_FRAME_COUNT);w=cap.get(cv2.CAP_PROP_FRAME_WIDTH);h=cap.get(cv2.CAP_PROP_FRAME_HEIGHT)
            if not all(math.isfinite(n) for n in (meta,w,h)) or not 6<=meta<=600 or not 8<=w<=4096 or not 8<=h<=4096 or w*h>16_000_000:
                raise ValueError("Use trecho com 6–600 quadros e resolução até 4096 px/16 megapixels.")
            step=max(1,math.ceil(meta/48));total=0
            while True:
                ok,im=cap.read()
                if not ok:break
                total+=1
                if total>600:raise ValueError("Vídeo excede 600 quadros.")
                if im.shape[0]*im.shape[1]>16_000_000:raise ValueError("Quadro grande demais.")
                if (total-1)%step==0:
                    h0,w0=im.shape[:2];scale=min(1.0,640.0/max(h0,w0))
                    if len(quadros)>=48:raise ValueError("Amostragem acima do limite previsto.")
                    quadros.append(cv2.resize(im,(max(1,int(w0*scale)),max(1,int(h0*scale))),interpolation=cv2.INTER_AREA) if scale<1 else im)
        finally:cap.release()
    if len(quadros)<6:raise ValueError("Poucos quadros válidos para análise.")
    base=Path(outdir).resolve();path=base/("scan3d_video_"+uuid.uuid4().hex)
    path.mkdir(parents=True)
    logs=[]
    malha,rel=sc.escanear(quadros,str(path),altura_mm=altura,n_chaves=10,volta_graus=volta,pitch=pitch,res=int(max(48,min(96,int(d.get("res",64))))),passo=1,max_quadros=len(quadros),ao_progredir=logs.append)
    mev=RC.malha_evidencia(malha)
    links={}
    for k,name in {"stl":"escaneado.stl","obj":"escaneado.obj","dxf":"escaneado.dxf","ply":"escaneado.ply","contrato":"contrato_geometria.json","relatorio":"relatorio_escaneamento.json","preview":"preview_yaw0.png"}.items():
        generated=(path/name).resolve()
        if generated.is_relative_to(path) and generated.is_file():links[k]="/saida/"+generated.relative_to(base).as_posix()
    if "stl" not in links:raise ValueError("Reconstrução não gerou STL.")
    # Report only same-instance links; never publish the temporary input path.
    rel["arquivos"]=links;rel["quadros_decodificados"]=total;rel["quadros_amostrados"]=len(quadros)
    return dict(modelo=malha.para_visor(),evidencia=mev.para_visor(),relatorio=json.loads(json.dumps(rel,default=lambda o:o.tolist() if hasattr(o,"tolist") else str(o))),arquivos=links,motor="SCAN3D integrado",experimental=True,etapas=logs,
                avisos=["Reconstrução por silhuetas de quadros amostrados; não equivale a fotogrametria métrica nem a validação física."])
