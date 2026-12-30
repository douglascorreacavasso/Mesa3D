"""Exercise staged candidate through actual Mesa3D HTTP endpoint, never serial."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import threading
import urllib.request
from http.server import ThreadingHTTPServer
from unittest.mock import patch
from test_pesquisa_fatiadores import cube
import staged_slicer_lab as E

def test(engine):
    root=E.component_root(engine)
    E.verify(root,engine)
    unexpected=root/"test-unexpected-file"
    unexpected.write_bytes(b"negative control")
    try:
        try:E.verify(root,engine)
        except ValueError:pass
        else:raise AssertionError("Unexpected staged file accepted")
    finally:unexpected.unlink()
    with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"MESA3D_DATA":d,"IMP3D_PORTA":"0","IMP3D_GEP":str(Path(d)/"local-gep.sqlite"),"IMP3D_GEP_SCAN":str(Path(d)/"local-scan.sqlite"),"IMP3D_FORJA_GEP":str(Path(d)/"sem-grafo")}):
        spec=importlib.util.spec_from_file_location("mesa3d_staged_fixture",Path(__file__).with_name("servidor.py"))
        service=importlib.util.module_from_spec(spec);spec.loader.exec_module(service)
        service.aprender=lambda *a,**k:None
        with ThreadingHTTPServer(("127.0.0.1",0),service.H) as srv,patch.object(service.CON,"situacao",return_value={"imprimindo":False}):
            service.PORTA=srv.server_address[1];url=f"http://127.0.0.1:{service.PORTA}"
            thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
            try:
                with urllib.request.urlopen(url+"/api/pesquisa/fatiadores",timeout=120) as resp:status=json.load(resp)
                row_status=next(x for x in status["componentes_experimentais"] if x["motor"]==engine)
                assert row_status["materializado"] and row_status["integridade_verificada"] and len(row_status["manifesto_sha256"])==64,row_status
                assert not row_status["validacao_fisica"] and not row_status["permitir_envio"],row_status
                q=urllib.request.Request(url+"/api/pesquisa/bancada",json.dumps({"pecas":[cube()],"altura_camada":.2}).encode(),{"Content-Type":"application/json","Origin":url})
                with urllib.request.urlopen(q,timeout=240) as resp:r=json.load(resp)
                assert not r["validacao_fisica"] and not r["automatico_envio"]
                row=next(x for x in r["resultados"] if x["motor"]==engine)
                assert row["candidato_estatico"] and row["experimental"] and row["perfis_locais"],row
                assert not row["permitir_envio"] and not row["validacao_fisica"],row
                assert Path(d,"DADOS","laboratorio-fatiadores",r["recibo"]["id"]+".json").is_file()
                return {"engine":engine,"passed":True,"result":row,"status_component":row_status,"recibo":r["recibo"],"negative_control_rejected":True,"physical_validation":False}
            finally:srv.shutdown();thread.join(3)

if __name__=="__main__":
    import sys
    result=test(sys.argv[1]);Path(sys.argv[2]).write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf8")
    print(json.dumps(result,indent=2,ensure_ascii=True))
