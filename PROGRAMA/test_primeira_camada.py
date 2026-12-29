import unittest
from unittest.mock import patch
import primeira_camada as P

def profile():
    return {"material":"PLA","mesa":[235,235,280],"bico":.4,"filamento":1.75,"temp_bico":205,"temp_mesa":60,"vel_primeira":15,"perfil_confirmado":True}

class FirstLayer(unittest.TestCase):
    def test_real_embedded_slicer(self):
        r=P.generate(profile())
        self.assertTrue(r["preflight"]["aprovado_estatico"],r)
        self.assertEqual(r["resumo"]["camadas"],3)
        self.assertEqual(r["alturas_deposicao_mm"],[.2,.4,.6])
        self.assertAlmostEqual(r["preflight"]["primeiro_z_mm"],.2)
        self.assertEqual(r["preflight"]["depositos"],12)
        self.assertGreater(r["resumo"]["filamento_mm"],0)
        self.assertGreater(r["resumo"]["gramas"],0)
        self.assertEqual(r["contorno_xy_mm"][0],r["contorno_xy_mm"][-1])
        self.assertAlmostEqual(r["comprimento_contorno_mm"],18.2,places=2)
        self.assertNotIn(";TYPE:topo",r["texto_gcode"])
        self.assertNotIn(";TYPE:preenchimento",r["texto_gcode"])
        self.assertNotIn(";TYPE:saia",r["texto_gcode"])
        self.assertNotIn("purga\n",r["texto_gcode"])
        self.assertEqual(r["texto_gcode"].count(";LAYER:"),3)
        self.assertTrue(all(p[0]==p[-1] for p in r["contornos_xy_mm"]))
        self.assertIn("M104 S0",r["texto_gcode"])
        self.assertIn("M140 S0",r["texto_gcode"])
    def test_two(self):
        p=profile();p["camadas"]=2;r=P.generate(p)
        self.assertEqual(r["resumo"]["camadas"],2)
        self.assertEqual(r["alturas_deposicao_mm"],[.2,.4])
        self.assertEqual(r["preflight"]["depositos"],8)
        self.assertEqual(r["texto_gcode"].count(";LAYER:"),2)
    def test_max10(self):
        p=profile();p["lado_mm"]=10;r=P.generate(p)
        self.assertEqual(r["lado_mm"],10)
        self.assertAlmostEqual(r["comprimento_contorno_mm"],38.2,places=2)
        self.assertEqual(r["alturas_deposicao_mm"],[.2,.4,.6])
        self.assertAlmostEqual(r["largura_linha_mm"],.45)
        self.assertEqual(r["preflight"]["depositos"],12)
    def test_petg(self):
        p=profile();p.update(material="PETG",temp_bico=235,temp_mesa=75)
        self.assertTrue(P.generate(p)["preflight"]["aprovado_estatico"])
    def test_invalid(self):
        for key,val in [("material","ABS"),("temp_bico",260),("temp_bico",None),("temp_mesa",90),("mesa",[15,235,280]),("bico",.1),("filamento",True),("perfil_confirmado",False),("vel_primeira",99),("camadas",1),("camadas",4),("lado_mm",4),("lado_mm",11)]:
            p=profile();p[key]=val
            with self.subTest(key=key),self.assertRaises(ValueError):P.generate(p)
    def test_fail_closed_on_wrong_trajectory(self):
        with patch.object(P.embedded_scan.slicer(),"fatiar",return_value={"camadas":[]}):
            with self.assertRaises(ValueError):P.generate(profile())
if __name__=="__main__":unittest.main()
