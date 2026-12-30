import unittest,tempfile,json,re
from pathlib import Path
from post_flash import PostFlashSurvey,scale_check,READS,is_calibration_frame_request,is_calibration_frame_gcode
from primeira_camada import generate
class Fake:
    def __init__(self):
        self.porta=object();self.info={"porta":"COM3","baud":250000};self.pos=(0,-5,10);self.sent=[];self.step=160;self.target=0;self.temp=162.63
    def situacao(self):return {"conectado":True,"imprimindo":False,"info":self.info}
    def comando(self,c,timeout,expected_port):
        assert expected_port is self.porta and c in READS
        self.sent.append(c)
        return {"M115":["FIRMWARE_NAME:Marlin 2.0.9.3","ok"],
          "M503":[f"echo: M92 X{self.step} Y160 Z400 E415","echo: M206 X0 Y0 Z0","echo: M420 S0","ok"],
          "M211":["M211 S1 ; ON","Min: X0 Y-5 Z0 Max: X235 Y235 Z280","ok"],
          "M114":["X:%s Y:%s Z:%s E:0 Count X:0 Y:0 Z:0"%self.pos,"ok"],
          "M119":["x_min: triggered","y_min: triggered","z_min: open","ok"],
          "M105":[f"ok T:{self.temp} /{self.target} B:25 /0"]}[c]
class TestPostFlash(unittest.TestCase):
    def setUp(self):self.c=Fake();self.s=PostFlashSurvey()
    def op(self,op,**d):
        s=self.s.public();return self.s.action(self.c,{"acao":op,"id":s.get("id"),"rev":s.get("rev"),**d})
    def survey(self,x=180,y=160):
        self.op("diagnosticar",confirmado=True)
        self.c.temp=25.0
        for pos in [(10,15,10),(190,15,10),(190,175,10),(10,175,10),(100,95,10)]:
            self.c.pos=pos;self.op("registrar",visual_confirmado=True,**({"folga_fisica_mm":10} if pos==(100,95,10) else {}))
        self.c.pos=(100,95,20);self.op("registrar_altura_z",visual_confirmado=True,folga_fisica_mm=20)
        return self.op("validar",medidas_confirmadas=True,plano_z_confirmado=True,medido_x=x,medido_y=y,altura_util=280)
    def data(self):
        s=self.s.public();return {"calibracao_id":s["id"],"calibracao_rev":s["rev"],"revalidar_leitura":True,"mesa":[235,235,280]}
    def test_report_real_format_and_cold_targets_hot_no_motion(self):
        r=self.op("diagnosticar",confirmado=True)
        self.assertEqual(r["baud"],250000);self.assertEqual(r["configuracao"]["passos"],{"X":160.,"Y":160.,"Z":400.,"E":415.})
        self.assertEqual(r["configuracao"]["limites_logicos"]["min"],[0.,-5.,0.]);self.assertEqual(r["posicao_logica"],[0.,-5.,10.]);self.assertEqual(r["temperatura"]["bico"],162.63)
        self.assertEqual(set(self.c.sent),set(READS))
    def test_no_authorization_no_read(self):
        with self.assertRaises(ValueError):self.op("diagnosticar",confirmado=False)
        self.assertEqual(self.c.sent,[])
    def test_confirmed_five_points_not_nominal_center(self):
        r=self.survey();self.assertEqual(r["estado"],"validada");self.assertEqual(r["centro_logico_mm"],[100.,95.])
        self.assertEqual(self.s.generation_center(self.c,self.data()),[100.,95.])
        self.assertFalse(r["perfil_alterado"])
        self.assertEqual(set(self.c.sent),set(READS))
    def test_wrong_scale_blocks_export_estimate_only(self):
        r=self.survey(360,160);self.assertEqual(r["estado"],"divergente");self.assertEqual(r["eixos"]["X"]["passos_estimativa_apenas"],80)
        with self.assertRaises(ValueError):self.s.generation_center(self.c,self.data())
    def test_persist_observations_not_profile(self):
        with tempfile.TemporaryDirectory() as d:
            self.s=PostFlashSurvey(d);r=self.survey()
            saved=json.loads((Path(d)/r["arquivo_observacao"]).read_text(encoding="utf8"))
            self.assertFalse(saved["perfil_alterado"]);self.assertEqual(saved["centro_logico_mm"],[100.,95.])
            self.assertEqual(PostFlashSurvey(d).public()["estado"],"sem_sessao")
    def test_z_origin_and_scale_divergence_block(self):
        self.survey()
        # New reading with deliberate logical origin error, separate from XY.
        self.op("diagnosticar",confirmado=True);self.c.temp=25
        for pos in [(10,15,10),(190,15,10),(190,175,10),(10,175,10),(100,95,10)]:
            self.c.pos=pos;self.op("registrar",visual_confirmado=True,**({"folga_fisica_mm":8} if pos==(100,95,10) else {}))
        self.c.pos=(100,95,20);self.op("registrar_altura_z",visual_confirmado=True,folga_fisica_mm=18)
        r=self.op("validar",medidas_confirmadas=True,plano_z_confirmado=True,medido_x=180,medido_y=160,altura_util=280)
        self.assertEqual(r["estado"],"divergente");self.assertEqual(r["eixos"]["Z"]["origem_logica_estimada_plano_mm"],2)
        with self.assertRaises(ValueError):self.s.generation_center(self.c,self.data())
    def test_missing_plane_confirmation_blocks(self):
        self.survey()
        with self.assertRaises(ValueError):self.op("validar",medidas_confirmadas=True,plano_z_confirmado=False,medido_x=180,medido_y=160,altura_util=280)
    def test_port_or_settings_change_invalidates(self):
        self.survey();self.c.step=80
        with self.assertRaises(ValueError):self.s.generation_center(self.c,self.data())
        self.assertEqual(self.s.public()["estado"],"divergente")
    def test_hot_measurement_blocked_without_motion(self):
        self.op("diagnosticar",confirmado=True);before=list(self.c.sent)
        with self.assertRaisesRegex(ValueError,"esfriarem"):self.op("registrar",visual_confirmado=True)
        self.assertEqual(self.c.sent[len(before):],["M105"])
    def test_heat_target_blocks_without_command(self):
        self.survey();self.c.target=200
        with self.assertRaises(ValueError):self.s.generation_center(self.c,self.data())
        self.assertTrue(set(self.c.sent)<=set(READS))
    def test_calibration_model_names_route_to_dedicated_gate(self):
        for motor in ("prusa","scan3d","local","avancado"):
            self.assertTrue(is_calibration_frame_request({"motor":motor,"pecas":[{"nome":"Moldura conectada.STL"}]}))
        self.assertTrue(is_calibration_frame_request({"nome":"moldura20-mm.gcode","pecas":[]}))
        self.assertFalse(is_calibration_frame_request({"nome":"moldura decorativa 200mm","pecas":[]}))
        self.assertTrue(is_calibration_frame_gcode("; printing object moldura20.stl\nG28","generic.gcode"))
        self.assertFalse(is_calibration_frame_gcode("; regular cube\nG28","cube.gcode"))
    def test_frame_and_mini_use_confirmed_center(self):
        self.survey();center=self.s.generation_center(self.c,self.data())
        for mode,size,n in [("moldura20",20,2),("economica20",20,2),("mini",5,3)]:
            d={"modo":mode,"lado_mm":size,"camadas":n,"perfil_confirmado":True,"material":"PLA","mesa":[235,235,280],"bico":.4,"filamento":1.75,"temp_bico":200,"temp_mesa":60,"vel_primeira":15,"centro_confirmado_mm":center,"area_confirmada_mm":[10,190,15,175]}
            result=generate(d);p=result["contorno_xy_mm"];xs=[v[0] for v in p];ys=[v[1] for v in p]
            self.assertAlmostEqual((min(xs)+max(xs))/2,100);self.assertAlmostEqual((min(ys)+max(ys))/2,95)
            self.assertTrue(result["preflight"]["aprovado_estatico"])
            self.assertNotIn("; apresenta a peça",result["texto_gcode"])
            rows=[s.split(";",1)[0].strip() for s in result["texto_gcode"].splitlines()]
            home=rows.index("G28");firstxy=next(i for i,r in enumerate(rows) if re.match(r"^G[01] ",r) and re.search(r"[XY][-+0-9.]",r))
            self.assertGreater(firstxy,home)
            self.assertIn("G1 Z5 F600",rows[home+1:firstxy])
            self.assertFalse(any(re.match(r"^(M104|M140|M109|M190) ",r) for r in rows[:firstxy]))
            self.assertFalse(any(re.match(r"^G[01] ",r) and re.search(r"E[-+0-9.]",r) for r in rows[:firstxy+1]))
            first_deposit=next(i for i,r in enumerate(rows) if re.match(r"^G[01] ",r) and re.search(r"[XY][-+0-9.]",r) and re.search(r"E[+0-9.]",r))
            self.assertIn("M109 S200",rows[firstxy+1:first_deposit])
            self.assertTrue(any(re.match(r"^G1 Z0\.20* ",r) for r in rows[firstxy+1:first_deposit]))
if __name__=="__main__":unittest.main()
