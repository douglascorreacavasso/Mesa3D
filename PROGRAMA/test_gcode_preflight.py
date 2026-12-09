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
