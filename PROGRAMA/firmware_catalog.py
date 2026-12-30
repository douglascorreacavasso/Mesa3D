"""Evidence-driven BLU-3 firmware catalog; downloads are inspect-only, never flash."""
import hashlib, io, json, os, re, secrets, stat, tempfile, zipfile
from pathlib import Path, PurePosixPath
from urllib.request import build_opener, HTTPRedirectHandler, Request

COMMIT="d286f0cb34e71bfb1f383ca4dfb67c2c2752cc2f"
BASE="https://raw.githubusercontent.com/zerofill1979/blu-03-marlin-LVGL/"+COMMIT+"/"
SOURCE="https://github.com/zerofill1979/blu-03-marlin-LVGL/tree/"+COMMIT
OFFICIAL="https://br.twotrees3d.com/pages/firmware-download"
MAKERBASE="https://github.com/makerbase-mks/MKS-Robin-Nano-V1.X#readme"
MARLIN_CONFIG="https://github.com/MarlinFirmware/Configurations/blob/release-2.1.2.5/config/examples/Two%20Trees/BlueR/BlueR%20V3/Configuration.h"

PACKAGES={
 "v12_f103_2225_a4988": {
    "arquivo":"Bluer__RobinNanoV1.2_2xTMC2225_2xA4988_LVGL_Marlin_2.0.9.3.zip",
    "placa":"MKS Robin Nano V1.2","mcu":"STM32F103VET6","drivers_xy":"2xTMC2225-SA","drivers_ze":"2xA4988",
    "display":"MKS Robin TFT35 FSMC","zip_bytes":660533,"zip_sha256":"41f9e9c2e83aaae99abfc22b19324aed9a9a66957d00b0b89e4079596541c57e",
    "bin_bytes":299244,"bin_sha256":"9f55bd930e8c7a0eb26525c777ce9d365293d84fc048b311dea37978e0d9dc8b","entradas":143},
 "v13_f407_2208": {
    "arquivo":"Bluer__RobinNanoV1.3_4xTMC2208_LVGL_Marlin_2.0.9.3.zip",
    "placa":"MKS Robin Nano V1.3","mcu":"STM32F407VET6","drivers_xy":"2xTMC2208","drivers_ze":"2xTMC2208",
    "display":"MKS Robin TFT35 FSMC","zip_bytes":646580,"zip_sha256":"877daf2cd5ce5201ce5d66b1d8e4682ac8a935cfd140cf10e7f2151af70fdfe6",
    "bin_bytes":296244,"bin_sha256":"271eba043d975c8f5d1dd97de763cf785a6594c03829d952feec3d34484f65c5","entradas":143},
}
FIELDS=("modelo","placa","mcu","drivers_xy","drivers_ze","display")
EVIDENCE=("foto_legivel","documentacao_fabricante","relato_operador","inferido","desconhecido")
STRONG=frozenset(("foto_legivel","documentacao_fabricante"))
LIMITATIONS=["Build comunitário Marlin 2.0.9.3 LVGL, não firmware certificado pela TwoTrees.",
             "Autor informa FILAMENT_RUNOUT_SENSOR e POWER_LOSS_RECOVERY não implementados.",
             "Hash comprova bytes do autor, não compatibilidade elétrica, proteção térmica ou movimento físico.",
             "Nenhum flash automático; não copiar para cartão da impressora a partir deste catálogo."]

def digest(b):return hashlib.sha256(b).hexdigest()

def evidence(raw):
    if not isinstance(raw,dict) or any(k not in FIELDS for k in raw):raise ValueError("Campos de identificação desconhecidos.")
    out={}
    for field in FIELDS:
        row=raw.get(field,{"valor":"","origem":"desconhecido"})
        if not isinstance(row,dict) or set(row)!={"valor","origem"} or not isinstance(row["valor"],str) or len(row["valor"])>100 or row["origem"] not in EVIDENCE:
            raise ValueError("Evidência inválida: "+field)
        value=row["valor"].strip()
        if not value and row["origem"]!="desconhecido":raise ValueError("Evidência sem valor: "+field)
        out[field]={"valor":value,"origem_declarada":row["origem"],"verificacao_independente_app":False}
    return out

def catalog(raw):
    e=evidence(raw)
    model=e["modelo"]["valor"]
    rows=[]
    for key,item in PACKAGES.items():
        reasons=[];unknown=[];inferred=[]
        if model and model.casefold() not in ("blu-3 v2","bluer v2","bluer v3","blu-3"):
            reasons.append("Modelo comercial declarado não coincide.")
        for field in FIELDS[1:]:
            row=e[field]
            if not row["valor"] or row["origem_declarada"]=="desconhecido":
                unknown.append(field)
            elif row["valor"].casefold()!=item[field].casefold():
                if row["origem_declarada"] in STRONG:reasons.append(field+" contraditório")
                else:unknown.append(field+" divergente, origem não comprovada")
            elif row["origem_declarada"] not in STRONG:
                inferred.append(field)
        board_match=all(e[f]["valor"].casefold()==item[f].casefold() and e[f]["origem_declarada"] in STRONG for f in ("placa","mcu"))
        status="incompativel" if reasons else "necessita_revisao" if any("divergente" in u for u in unknown) else "candidato_para_inspecao" if board_match else "hardware_nao_confirmado"
        rows.append({"id":key,**item,"fonte":SOURCE,"url":BASE+item["arquivo"],"estado":status,
                     "divergencias":reasons,"pendencias":unknown,"inferencias":inferred,
                     "download_inspecao_permitido":status=="candidato_para_inspecao",
                     "instalacao_permitida":False,"homologado":False})
    return {"evidencias":e,"pacotes":rows,"homologado":False,"firmware_instalavel_validado":False,
            "observacao":"BlueR V2 comercial pode ser V3 de configuração; revisão/chip físicos prevalecem. Cor do dissipador e passos/mm são pistas, não prova de driver.",
            "referencias":{"fabricante_impressora":OFFICIAL,"fabricante_placa":MAKERBASE,"perfil_fonte_marlin":MARLIN_CONFIG},
            "limitacoes":LIMITATIONS,"alimentacao_nominal_referencia":"24V (confirmar rótulo físico)",
            "motor_referencia":"Usongshine US-17HS4401S (rótulo deve ser conferido; não comprova microsteps)",
            "factory_original":None}

class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self,*args,**kwargs):return None

def fetch_package(item):
    # Fixed pinned HTTPS URL; do not accept user-provided domains or redirects.
    req=Request(BASE+item["arquivo"],headers={"User-Agent":"Mesa3D-FirmwareCatalog/1.0"})
    with build_opener(NoRedirect()).open(req,timeout=30) as res:
        if res.geturl()!=req.full_url:raise ValueError("Origem inesperada.")
        payload=res.read(item["zip_bytes"]+1)
    return payload

def validate_zip(blob,item):
    if type(blob) is not bytes or len(blob)!=item["zip_bytes"] or digest(blob)!=item["zip_sha256"]:
        raise ValueError("Tamanho/SHA256 do ZIP não corresponde à publicação fixada.")
    root=item["arquivo"][:-4]
    with zipfile.ZipFile(io.BytesIO(blob)) as z:
        infos=z.infolist()
        if len(infos)!=item["entradas"] or sum(i.file_size for i in infos)>20*1024*1024:
            raise ValueError("Estrutura/tamanho extraído inesperado.")
        names=set()
        for i in infos:
            p=PurePosixPath(i.filename)
            if not p.parts or p.parts[0]!=root or p.is_absolute() or ".." in p.parts or "\\" in i.filename or i.filename in names or stat.S_ISLNK(i.external_attr>>16):
                raise ValueError("Entrada não segura no pacote.")
            names.add(i.filename)
        binpath=root+"/Robin_nano35.bin"
        files=[i.filename for i in infos if not i.is_dir()]
        if binpath not in files or not any(n.startswith(root+"/assets/") for n in files):
            raise ValueError("Pacote incompleto; faltam binário ou recursos assets.")
        firmware=z.read(binpath)
        if len(firmware)!=item["bin_bytes"] or digest(firmware)!=item["bin_sha256"] or z.testzip():
            raise ValueError("Binário/CRC não comprova pacote completo.")
        return {"quantidade_entradas":len(infos),"arquivos":len(files),"binario_sha256":digest(firmware),
                "zip_sha256":digest(blob),"recursos_completos":True,
                "arquivos_manifesto":[{"nome":i.filename,"bytes":i.file_size,"crc32":f"{i.CRC:08x}"} for i in infos]}

class FirmwareCatalog:
    def __init__(self,output_directory,fetcher=fetch_package):
        self.output_directory=Path(output_directory).resolve()
        self.fetcher=fetcher
    def download(self,data):
        if data.get("confirmado") is not True or data.get("somente_inspecao") is not True:
            raise ValueError("Autorize download isolado para inspeção, não instalação/flash.")
        selection=catalog(data.get("evidencias",{}))
        selected=next((p for p in selection["pacotes"] if p["id"]==data.get("pacote")),None)
        if not selected or not selected["download_inspecao_permitido"]:
            raise ValueError("Placa/chip não correspondem ou identificação é insuficiente; não baixar.")
        item=PACKAGES[selected["id"]]
        blob=self.fetcher(item)
        proof=validate_zip(blob,item)
        parent=self.output_directory/"Firmware_Catalogo"
        parent.mkdir(parents=True,exist_ok=True)
        if parent.resolve()!=self.output_directory/"Firmware_Catalogo":raise ValueError("Destino não seguro.")
        # Never extract or write directly to SD/removable target. Fixed local directory,
        # atomic rename and no overwrite. Manifest preserves uncertainty and source.
        root=parent/("inspecao-"+secrets.token_hex(8))
        manifest={"schema":"mesa3d.firmware_catalog.v1","pacote":selected,"evidencias":selection["evidencias"],
                  "prova":proof,"homologado":False,"instalacao_permitida":False,"flash_executado":False}
        with tempfile.TemporaryDirectory(prefix=".temp-",dir=parent) as tmp:
            stage=Path(tmp)/"pacote";stage.mkdir()
            (stage/item["arquivo"]).write_bytes(blob)
            (stage/"manifesto.json").write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding="utf-8")
            os.rename(stage,root)
        return {"pasta":str(root),"arquivo":str(root/item["arquivo"]),"manifesto":str(root/"manifesto.json"),
                "sha256":proof["zip_sha256"],"recursos_completos":True,"instalacao_permitida":False,"flash_executado":False}
