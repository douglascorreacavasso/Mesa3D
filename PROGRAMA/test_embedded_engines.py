"""Smoke real de motores integrados, sem portas ou máquina física."""
import base64
import importlib
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import os
import sys
import embedded_scan as S
import prusa_local as P
import gcode_preflight
from test_autonomia import cube

class EmbeddedEngines(unittest.TestCase):
    def test_modulos_internos(self):
        stat=S.status()
        self.assertTrue(stat["scan3d"],stat)
        self.assertTrue(stat["scan3d_foto"],stat)
        self.assertTrue(stat["scan3d_video"],stat)
        self.assertTrue(Path(S.slicer().__file__).is_relative_to(Path(S.__file__).parent/"motores_embutidos"))

    def test_slicing_real_cube(self):
        r=S.slicer().fatiar([cube()],{"altura_camada":.25,"primeira_camada":.25,"manter_posicao":True,"mesa":[235,235,280],"suporte":False,"saia":False})
        self.assertGreater(r["resumo"]["camadas"],3)
        self.assertGreater(r["resumo"]["gramas"],0)
        self.assertIn("G1",r["gcode"])
        self.assertTrue(gcode_preflight.audit(r["gcode"],r["ajustes"]["mesa"])["aprovado_estatico"])
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"gcode.gcode"
            p.write_text(r["gcode"],encoding="utf8")
            self.assertGreater(S.inversion().resumo_gcode(str(p))["filamento_m"],0)

    def test_windows_never_uses_external_prusa(self):
        with patch.object(P.sys,"platform","win32"),patch.dict(os.environ,{"IMP3D_PRUSA":"external.exe"}),patch.object(P,"bundled_executable",return_value=None),patch.object(P.shutil,"which",side_effect=AssertionError("PATH must not be searched")):
            self.assertIsNone(P.executable())
            self.assertFalse(P.engine_info()["disponivel"])

    def test_windows_embedded_path(self):
        with patch.object(P.sys,"platform","win32"),patch.object(P,"bundled_executable",return_value="inside.exe"):
            self.assertEqual(P.executable(),"inside.exe")
            self.assertTrue(P.engine_info()["embutido"])

    def test_photo_real(self):
        import cv2
        import numpy as np
        img=np.full((120,120,3),245,np.uint8)
        cv2.circle(img,(60,60),30,(25,75,175),-1)
        ok,b=cv2.imencode(".png",img)
        self.assertTrue(ok)
        with tempfile.TemporaryDirectory() as td:
            r=S.photo({"imagem":base64.b64encode(b).decode(),"altura_mm":40,"res":48},td)
            self.assertTrue(r["modelo"])
            self.assertTrue(r["experimental"])
            self.assertIn("stl",r["arquivos"])
            for v in r["arquivos"].values():
                self.assertTrue(v.startswith("/saida/"))
                self.assertTrue((Path(td)/v[len("/saida/"):]).is_file())

    def test_video_real(self):
        import cv2
        import numpy as np
        with tempfile.TemporaryDirectory() as td:
            fixture=Path(td)/"fixture.avi"
            w=cv2.VideoWriter(str(fixture),cv2.VideoWriter_fourcc(*"MJPG"),12,(128,128))
            self.assertTrue(w.isOpened())
            for i in range(24):
                img=np.full((128,128,3),245,np.uint8)
                a=int(22+14*abs(np.cos(i*2*np.pi/24)))
                cv2.ellipse(img,(64,64),(a,34),0,0,360,(25,75,175),-1)
                cv2.circle(img,(64+a//2,56),5,(30,30,30),-1)
                w.write(img)
            w.release()
            r=S.video({"video":base64.b64encode(fixture.read_bytes()).decode(),"formato":".avi","altura_mm":40,"res":48,"volta_graus":360},td)
            self.assertTrue(r["modelo"])
            self.assertTrue(r["experimental"])
            self.assertIn("stl",r["arquivos"])
            self.assertGreaterEqual(r["relatorio"]["quadros_amostrados"],6)
            self.assertTrue((Path(td)/r["arquivos"]["stl"][len("/saida/"):]).is_file())

    def test_video_rejects_mismatched_container(self):
        with tempfile.TemporaryDirectory() as td, self.assertRaisesRegex(ValueError,"não corresponde"):
            S.video({"video":base64.b64encode(b"not video").decode(),"formato":".avi"},td)

    def test_video_rejects_real_path(self):
        with tempfile.TemporaryDirectory() as td, self.assertRaisesRegex(ValueError,"desconhecidos"):
            S.video({"caminho":"camera0"},td)

if __name__=="__main__":
    unittest.main()
