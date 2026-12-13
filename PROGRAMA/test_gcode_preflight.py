import unittest
from gcode_preflight import audit
GOOD='G21\nG90\nM83\nG28\nM109 S205\nG1 Z0.2\nG1 X10 Y10\nG1 X20 Y10 E0.4\nM104 S0\nM140 S0\n'
class Preflight(unittest.TestCase):
 def test_good(self):self.assertTrue(audit(GOOD)['aprovado_estatico'])
 def test_cold(self):self.assertFalse(audit(GOOD.replace('M109 S205','M104 S205'))['aprovado_estatico'])
 def test_outside(self):self.assertFalse(audit(GOOD.replace('X20','X240'))['aprovado_estatico'])
 def test_unsafe(self):self.assertFalse(audit(GOOD+'M500\n')['aprovado_estatico'])
 def test_heat(self):self.assertFalse(audit(GOOD.replace('205','400'))['aprovado_estatico'])
 def test_shutdown(self):self.assertFalse(audit(GOOD.replace('M104 S0',''))['aprovado_estatico'])
 def test_origin(self):self.assertFalse(audit(GOOD+'G92 X0\n')['aprovado_estatico'])
 def test_ambiguous_parameters(self):
  for bad in ('G1 X240 X20','M109 S205 R400','M104 S400 S0','G1 X20 G91','G1 X20 @','G1 X20.0.5','G1 A2','G90 X1','M104 T1 S205','G1 F0','G1 F-1','M106 P1 S255','M106 S256','G4 P1 S1','M84 S-1'):
   with self.subTest(bad=bad):self.assertFalse(audit(GOOD+bad+'\n')['aprovado_estatico'])
 def test_motion_before_home(self):self.assertFalse(audit('G1 X1\n'+GOOD)['aprovado_estatico'])
 def test_motion_after_disable(self):self.assertFalse(audit(GOOD+'M84\nG1 X1\n')['aprovado_estatico'])
 def test_end_disable(self):self.assertTrue(audit(GOOD+'M84\n')['aprovado_estatico'])
 def test_compact_params(self):self.assertTrue(audit(GOOD.replace('X20 Y10 E0.4','X20Y10E.4'))['aprovado_estatico'])
 def test_text_and_comments(self):self.assertTrue(audit(GOOD+'M117 Texto livre\n; G1 X999\n')['aprovado_estatico'])
 def test_invalid_thermal_limits(self):
  for bad in (float('nan'),float('inf'),0,-1,True,'250'):
   with self.subTest(bad=bad),self.assertRaises(ValueError):audit(GOOD,max_nozzle=bad)
