import tempfile, unittest
from calibracao_labirinto import generate
class Maze(unittest.TestCase):
 def test_geometry_and_code(self):
  with tempfile.TemporaryDirectory() as d:
   r=generate({},d);self.assertEqual(r['resumo']['camadas'],8);self.assertTrue(r['preflight']['aprovado_estatico']);self.assertEqual(r['preflight']['primeiro_z_mm'],.2);self.assertIn(';Z:1.600',r['texto_gcode']);self.assertNotIn('M500',r['texto_gcode']);self.assertGreater(r['resumo']['gramas'],0)
 def test_reject_wrong_nozzle(self):
  with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):generate({'bico':.6},d)
 def test_reject_wrong_temperature(self):
  with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):generate({'temp_bico':260},d)
 def test_reject_small_bed(self):
  with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):generate({'mesa':[12,12,20]},d)
