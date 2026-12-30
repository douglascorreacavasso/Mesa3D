import ast, io, json, tempfile, unittest, zipfile
from pathlib import Path
from unittest.mock import patch
import firmware_catalog as fc
from test_robin_family_xy import Fake,adapter,req

def observed(board="MKS Robin Nano V1.2",chip="STM32F103VET6"):
    return {"modelo":{"valor":"BLU-3 V2","origem":"relato_operador"},
            "placa":{"valor":board,"origem":"foto_legivel"},
            "mcu":{"valor":chip,"origem":"foto_legivel"},
            "drivers_xy":{"valor":"2xTMC2225-SA","origem":"inferido"},
            "drivers_ze":{"valor":"2xA4988","origem":"inferido"},
            "display":{"valor":"MKS Robin TFT35 FSMC","origem":"relato_operador"}}

class CatalogTests(unittest.TestCase):
    def test_inferred_drivers_and_wrong_f4(self):
        s=fc.catalog(observed());v12,v13=s["pacotes"]
        self.assertEqual(v12["estado"],"candidato_para_inspecao")
        self.assertEqual(v13["estado"],"incompativel")
        self.assertIn("drivers_xy",v12["inferencias"])
        self.assertFalse(v12["instalacao_permitida"])
        self.assertFalse(s["firmware_instalavel_validado"])
    def test_model_alone_no_selection(self):
        s=fc.catalog({"modelo":{"valor":"BLU-3 V2","origem":"relato_operador"}})
        self.assertFalse(any(p["download_inspecao_permitido"] for p in s["pacotes"]))
    def test_conflicting_inference_needs_review(self):
        e=observed();e["drivers_xy"]={"valor":"2xTMC2208","origem":"inferido"}
        self.assertEqual(fc.catalog(e)["pacotes"][0]["estado"],"necessita_revisao")
    def test_fixed_online_identity(self):
        p=fc.catalog(observed())["pacotes"][0]
        self.assertIn(fc.COMMIT,p["url"])
        self.assertEqual(p["zip_sha256"],"41f9e9c2e83aaae99abfc22b19324aed9a9a66957d00b0b89e4079596541c57e")
        self.assertEqual(p["bin_sha256"],"9f55bd930e8c7a0eb26525c777ce9d365293d84fc048b311dea37978e0d9dc8b")
    def synthetic(self,extra=None,assets=True):
        p=dict(fc.PACKAGES["v12_f103_2225_a4988"]);root=p["arquivo"][:-4]
        binary=b"synthetic-not-firmware";mem=io.BytesIO()
        with zipfile.ZipFile(mem,"w") as z:
            z.writestr(root+"/Robin_nano35.bin",binary)
            if assets:z.writestr(root+"/assets/icon.bin",b"test")
            if extra:z.writestr(extra,b"bad")
        blob=mem.getvalue()
        p.update(zip_bytes=len(blob),zip_sha256=fc.digest(blob),bin_bytes=len(binary),bin_sha256=fc.digest(binary),entradas=1+int(assets)+int(bool(extra)))
        return p,blob
    def test_download_atomic_and_manifest(self):
        p,b=self.synthetic()
        with tempfile.TemporaryDirectory() as tmp,patch.dict(fc.PACKAGES,{"v12_f103_2225_a4988":p}):
            f=fc.FirmwareCatalog(tmp,fetcher=lambda _:b)
            r=f.download({"confirmado":True,"somente_inspecao":True,"pacote":"v12_f103_2225_a4988","evidencias":observed()})
            self.assertEqual(Path(r["arquivo"]).read_bytes(),b)
            self.assertFalse(r["flash_executado"])
            m=json.loads(Path(r["manifesto"]).read_text(encoding="utf-8"))
            self.assertTrue(m["prova"]["recursos_completos"]);self.assertFalse(m["homologado"])
            self.assertEqual(len(list(Path(r["pasta"]).iterdir())),2)
    def test_bad_hash_missing_assets_and_traversal_rejected(self):
        p,b=self.synthetic()
        with self.assertRaises(ValueError):fc.validate_zip(b+b"x",p)
        for p,b in (self.synthetic(assets=False),self.synthetic(extra="../evil")):
            with self.assertRaises(ValueError):fc.validate_zip(b,p)
    def test_no_consent_and_incompatible_no_fetch(self):
        def reject(_):self.fail("Network fetch must not happen")
        with tempfile.TemporaryDirectory() as tmp:
            f=fc.FirmwareCatalog(tmp,reject)
            with self.assertRaises(ValueError):f.download({})
            with self.assertRaises(ValueError):f.download({"confirmado":True,"somente_inspecao":True,"pacote":"v13_f407_2208","evidencias":observed()})
    def test_server_catalog_entrypoints_without_starting_server(self):
        tree=ast.parse(Path(__file__).with_name("servidor.py").read_text(encoding="utf-8"))
        nodes=[]
        for n in tree.body:
            if isinstance(n,ast.Assign) and isinstance(n.targets[0],ast.Subscript) and isinstance(n.targets[0].slice,ast.Constant) and str(n.targets[0].slice.value).startswith("/api/firmware/catalogo"):
                nodes.append(n)
        class FakeExporter:
            def download(self,d):return {"test":d}
        env={"GET":{},"POST":{},"firmware_catalog":fc,"FIRMWARE_CATALOG":FakeExporter()}
        exec(compile(ast.Module(body=nodes,type_ignores=[]),"<isolated routes>","exec"),env)
        self.assertFalse(env["GET"]["/api/firmware/catalogo"]({})["homologado"])
        self.assertEqual(env["POST"]["/api/firmware/catalogo"]({"evidencias":observed()})["pacotes"][0]["estado"],"candidato_para_inspecao")
        self.assertEqual(env["POST"]["/api/firmware/catalogo/download"]({"fake":True}),{"test":{"fake":True}})

class ObservationTests(unittest.TestCase):
    def test_ack_and_no_anomaly_not_motor_validation(self):
        c=Fake();a=adapter();p=a.prepare(c,req());r=a.run(c,req(token=p["token"]))
        self.assertTrue(r["execucao_logica_confirmada"]);self.assertIsNone(r["movimento_fisico_observado"])
        s=a.observe(c,{"id_etapa":r["id_etapa"],"confirmado":True,"sem_anomalia":True})
        self.assertEqual(s["status"],"observacao_inconclusiva");self.assertFalse(s["motor_fisicamente_validado"])
    def test_visible_logical_delta_no_physical_motion_quarantines(self):
        c=Fake();a=adapter();p=a.prepare(c,req());r=a.run(c,req(token=p["token"]))
        a.observe(c,{"id_etapa":r["id_etapa"],"confirmado":True,"sem_anomalia":True,"movimento_fisico_observado":None})
        p=a.prepare(c,req(passo_mm=10,microetapa_observada=True))
        r=a.run(c,req(token=p["token"],microetapa_observada=True,trajeto_local_livre_30mm=True))
        s=a.observe(c,{"id_etapa":r["id_etapa"],"confirmado":True,"sem_anomalia":True,"movimento_fisico_observado":False})
        self.assertEqual(s["status"],"falha_observada");self.assertTrue(c._stream_uncertain)
        self.assertFalse(s["motor_fisicamente_validado"])

if __name__=="__main__":unittest.main()
