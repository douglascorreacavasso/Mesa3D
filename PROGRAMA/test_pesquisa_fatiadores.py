"""Teste de bancada real sem impressora; G-code jamais enviado."""
import base64
import hashlib
import json
import struct
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import pesquisa_fatiadores as L

GOOD="G21\nG90\nM83\nG28\nM109 S205\nG1 Z0.2 F600\nG1 X10 Y10 F3000\nG1 X20 Y10 E0.4 F1200\nM104 S0\nM140 S0\n"
def cube():
    vertices=[(10,10,0),(20,10,0),(20,20,0),(10,20,0),(10,10,2),(20,10,2),(20,20,2),(10,20,2)]
    faces=[(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)]
    pack=lambda fmt,a:base64.b64encode(struct.pack("<"+fmt*len(a),*a)).decode()
    return {"posicoes":pack("f",[t for x,y,z in vertices for t in (x,z,-y)]),"indices":pack("I",[i for face in faces for i in face])}

class Pesquisa(unittest.TestCase):
    def test_status_verifica_componente_e_nao_aprova_fisico(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);(root/"manifest.json").write_text("{}");(root/"NOTICE.json").write_text('{"layout":"teste isolado"}')
            with patch("staged_slicer_lab.component_root",return_value=root),patch("staged_slicer_lab.verify",return_value={"runtime_files":3,"runtime_bytes":10}):
                a=L.fontes()["componentes_experimentais"]
                self.assertTrue(all(x["materializado"] and x["integridade_verificada"] and len(x["manifesto_sha256"])==64 for x in a))
                self.assertTrue(all(not x["validacao_fisica"] and not x["permitir_envio"] for x in a))
            with patch("staged_slicer_lab.component_root",return_value=root),patch("staged_slicer_lab.verify",side_effect=ValueError("hash divergente")):
                a=L.fontes()["componentes_experimentais"]
                self.assertTrue(all(x["arquivos_presentes"] and not x["materializado"] and not x["integridade_verificada"] for x in a))
    def test_referencia(self):
        r=L.reference()
        self.assertEqual(r["mesa_mm"],[235,235,280]);self.assertEqual(r["retracao_mm"],1.5)
        self.assertFalse(r["validacao_fisica"])
    def test_perfis_de_marca_nao_sao_maquina(self):
        ps={p["id"]:p["avaliacao"] for p in L.fontes()["presets"]}
        self.assertTrue(ps["mesa-local"]["comparacao_nominal_possivel"])
        self.assertFalse(ps["cura-bluer-generic"]["comparacao_nominal_possivel"])
        self.assertIn("retracao_mm diverge do perfil direct drive declarado",ps["cura-bluer-generic"]["bloqueios"])
        self.assertFalse(ps["orca-sk1"]["comparacao_nominal_possivel"])
        self.assertFalse(ps["orca-sp5"]["comparacao_nominal_possivel"])
        self.assertTrue(all(not p["permitir_envio"] and not p["validacao_fisica"] for p in ps.values()))
    def test_preflight_estatico_nunca_homologa(self):
        a=L.inspect_candidate("CuraEngine",GOOD)
        self.assertTrue(a["candidato_estatico"],a)
        self.assertFalse(a["permitir_envio"]);self.assertFalse(a["validacao_fisica"])
        b=L.inspect_candidate("OrcaSlicer",GOOD.replace("X20","X999"))
        self.assertFalse(b["candidato_estatico"])
        c=L.inspect_candidate("OrcaSlicer","START_PRINT\n"+GOOD)
        self.assertFalse(c["candidato_estatico"])
    def test_importacao_nao_verifica_mesma_peca(self):
        r=L.compare({"candidatos":[{"motor":"OrcaSlicer","texto":GOOD},{"motor":"CuraEngine","texto":GOOD}]})
        self.assertFalse(r["comparavel_mesma_peca"])
        self.assertFalse(r["automatico_envio"])
        self.assertEqual(len(r["resultados"]),2)
    def test_limites(self):
        for invalid in ({"candidatos":[]},{"candidatos":[{"motor":"externo","texto":GOOD}]},{"candidatos":[{"motor":"SCAN3D","texto":"x"*(L.MAX_GCODE+1)}]},{"candidatos":[{"motor":"SCAN3D","texto":GOOD,"caminho":"C:/"}]}):
            with self.subTest(invalid=type(invalid)),self.assertRaises(ValueError):L.compare(invalid)
        for d in ({"pecas":[]},{"pecas":[cube()],"altura_camada":.01},{"pecas":[cube()],"comando":"G28"}):
            with self.assertRaises(ValueError):L.benchmark(d)
    def test_real_scan3d_e_checkpoint(self):
        with patch("prusa_local.engine_info",return_value={"embutido":False}):
            r=L.benchmark({"pecas":[cube()],"altura_camada":.25})
        self.assertTrue(r["resultados"][0]["candidato_estatico"],r)
        self.assertGreater(r["resultados"][0]["metricas"]["depositos"],0)
        self.assertFalse(r["resultados"][1]["candidato_estatico"])
        self.assertFalse(r["validacao_fisica"]);self.assertFalse(r["paridade_exata_estrategias"])
        self.assertEqual(len(r["resultados"]),4)
        with tempfile.TemporaryDirectory() as d:
            rec=L.receipt(r,d)
            p=Path(d,"laboratorio-fatiadores",rec["id"]+".json")
            b=p.read_bytes();self.assertEqual(hashlib.sha256(b).hexdigest(),rec["sha256"])
            self.assertNotIn("texto_gcode",json.loads(b))
            self.assertFalse(json.loads(b)["validacao_fisica"])
    def test_scan3d_conservative_is_explicit_opt_in_and_never_sends(self):
        with patch("prusa_local.engine_info",return_value={"embutido":False}):
            result=L.benchmark({"pecas":[cube()],"altura_camada":.25,"otimizar_trajetos":True})
        self.assertEqual(len(result["resultados"]),5)
        candidate=result["resultados"][-1]
        self.assertEqual(candidate["motor"],"SCAN3D")
        self.assertEqual(candidate["variante"],"trajetos conservadores experimental")
        self.assertTrue(candidate["candidato_estatico"],candidate)
        self.assertFalse(candidate["permitir_envio"])
        self.assertFalse(candidate["validacao_fisica"])
        self.assertNotIn("otimizar_trajetos",result["ajustes_lab"])
        with self.assertRaises(ValueError):L.benchmark({"pecas":[cube()],"otimizar_trajetos":"true"})
    def test_rotas_http_reais_sem_hardware(self):
        import importlib.util, os, threading, urllib.request
        from http.server import ThreadingHTTPServer
        with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{"MESA3D_DATA":d,"IMP3D_PORTA":"0","IMP3D_GEP":str(Path(d)/"local-gep.sqlite"),"IMP3D_GEP_SCAN":str(Path(d)/"local-scan.sqlite"),"IMP3D_FORJA_GEP":str(Path(d)/"sem-grafo")}):
            spec=importlib.util.spec_from_file_location("mesa3d_pesquisa_fixture",Path(__file__).with_name("servidor.py"))
            service=importlib.util.module_from_spec(spec);spec.loader.exec_module(service)
            service.aprender=lambda *a,**k:None
            with ThreadingHTTPServer(("127.0.0.1",0),service.H) as srv,patch.object(service.CON,"situacao",return_value={"imprimindo":False}):
                service.PORTA=srv.server_address[1]
                url=f"http://127.0.0.1:{service.PORTA}";thread=threading.Thread(target=srv.serve_forever,daemon=True);thread.start()
                def get(path):
                    with urllib.request.urlopen(url+path,timeout=15) as reply:return json.load(reply)
                def post(path,data):
                    q=urllib.request.Request(url+path,json.dumps(data).encode(),{"Content-Type":"application/json","Origin":url})
                    with urllib.request.urlopen(q,timeout=15) as reply:return json.load(reply)
                try:
                    self.assertEqual(get("/api/pesquisa/fatiadores")["referencia"]["mesa_mm"],[235,235,280])
                    a=post("/api/pesquisa/avaliar_gcodes",{"candidatos":[{"motor":"OrcaSlicer","texto":GOOD}]})
                    self.assertFalse(a["automatico_envio"])
                    with patch("prusa_local.engine_info",return_value={"embutido":False}):
                        r=post("/api/pesquisa/bancada",{"pecas":[cube()],"altura_camada":.25})
                    self.assertTrue(r["resultados"][0]["candidato_estatico"],r)
                    self.assertFalse(r["validacao_fisica"])
                    self.assertTrue(Path(d,"DADOS","laboratorio-fatiadores",r["recibo"]["id"]+".json").is_file())
                finally:
                    srv.shutdown();thread.join(3)
    def test_recibo_falso_recusado(self):
        with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):L.receipt({"schema":"mesa3d.lab-fatiadores.v1","validacao_fisica":True,"automatico_envio":False},d)

if __name__=="__main__":unittest.main()
