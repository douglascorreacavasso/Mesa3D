"""Contrato HTTP do mesmo backend/rotas Mesa3D, sem hardware e sem grafo externo."""
from http.server import ThreadingHTTPServer
import json, os, tempfile, threading, unittest, urllib.request
from pathlib import Path
from unittest.mock import patch
from test_autonomia import cube

class EmbeddedHTTP(unittest.TestCase):
    def test_installed_routes(self):
        import importlib.util
        import sys
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ,{"MESA3D_DATA":d,"IMP3D_GEP":str(Path(d)/"local-gep.sqlite"),"IMP3D_GEP_SCAN":str(Path(d)/"local-scan.sqlite"),"IMP3D_FORJA_GEP":str(Path(d)/"missing-integrations"),"IMP3D_PORTA":"0"}):
            spec=importlib.util.spec_from_file_location("mesa3d_embedded_fixture",Path(__file__).with_name("servidor.py"))
            service=importlib.util.module_from_spec(spec)
            spec.loader.exec_module(service)
            service.aprender=lambda *a,**k:None
            with ThreadingHTTPServer(("127.0.0.1",0),service.H) as srv:
                service.PORTA=srv.server_address[1]
                base=f"http://127.0.0.1:{service.PORTA}"
                t=threading.Thread(target=srv.serve_forever,daemon=True);t.start()
                def get(path):
                    with urllib.request.urlopen(base+path,timeout=10) as r:return json.load(r)
                def post(path,data):
                    q=urllib.request.Request(base+path,json.dumps(data).encode(),{"Content-Type":"application/json","Origin":base})
                    with urllib.request.urlopen(q,timeout=10) as r:return json.load(r)
                try:
                    stat=get("/api/estado")
                    self.assertTrue(stat["scan3d"],stat)
                    self.assertTrue(stat["scan3d_foto"],stat)
                    self.assertTrue(stat["scan3d_video"],stat)
                    r=post("/api/fatiar",{"motor":"auto","pecas":[cube()],"ajustes":{"mesa":[235,235,280],"altura_camada":.25,"primeira_camada":.25,"manter_posicao":True,"saia":False},"nome":"teste","sem_previa":True})
                    self.assertEqual(r["motor"],"SCAN3D integrado")
                    self.assertTrue(r["preflight"]["aprovado_estatico"],r)
                    self.assertTrue(Path(r["gcode"]).is_relative_to(Path(d)/"SAIDA"))
                    self.assertTrue(Path(r["gcode"]).is_file())
                    self.assertFalse(r["experimental"])
                    r2=post("/api/fatiar",{"motor":"local","pecas":[cube()],"ajustes":{}})
                    self.assertTrue(r2["experimental"])
                    self.assertIsNone(r2["gcode"])
                    with patch.object(service.embedded_scan,"slicer",side_effect=ValueError("Motor indisponível")):
                        with self.assertRaises(urllib.error.HTTPError) as fail:post("/api/fatiar",{"motor":"auto","pecas":[cube()]})
                        self.assertEqual(fail.exception.code,400)
                    self.assertEqual(len(list(Path(d,"SAIDA").glob("*.gcode"))),1)
                finally:
                    srv.shutdown()
                    t.join(3)

if __name__=="__main__": unittest.main()
