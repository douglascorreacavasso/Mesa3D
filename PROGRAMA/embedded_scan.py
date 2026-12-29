"""Integração in-process dos motores próprios SCAN3D; sem outro servidor."""
from pathlib import Path
import importlib, base64, json, math, uuid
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
