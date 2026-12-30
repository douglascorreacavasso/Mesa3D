import unittest,math
from prusa_metadata import parse_cli_metadata,metadata_summary
import prusa_local as P

REAL_FMT="""; filament used [mm] = 87.30
; filament used [cm3] = 0.21
; total filament used [g] = 0.27
; total filament cost = 0.03
; estimated printing time (normal mode) = 2m 37s
; estimated printing time (silent mode) = 2m 38s
; estimated first layer printing time (normal mode) = 19s
; estimated first layer printing time (silent mode) = 19s
"""
class Estimate(unittest.TestCase):
    def test_real_shape(self):
        out=metadata_summary(REAL_FMT,87.2985,1.75,1.27,100)
        self.assertEqual(out['tempo_normal_s'],157)
        self.assertEqual(out['tempo_silencioso_s'],158)
        self.assertEqual(out['tempo_primeira_normal_s'],19)
        self.assertEqual(out['filamento_reportado_mm'],87.3)
        self.assertAlmostEqual(out['massa_calculada_g'],87.2985*math.pi*(1.75/2)**2/1000*1.27,places=3)
        self.assertEqual(out['massa_reportada_g'],.27)
        self.assertFalse(out['medicao_fisica'])
    def test_unknown_not_zero(self):
        o=metadata_summary('',100,1.75)
        self.assertIsNone(o['tempo_normal_s']);self.assertIsNone(o['massa_calculada_g']);self.assertIsNone(o['custo_calculado'])
        o=metadata_summary(REAL_FMT,100,1.75)
        self.assertIsNone(o['massa_reportada_g']);self.assertIsNone(o['custo_reportado'])
    def test_long_duration(self):
        o=parse_cli_metadata('; estimated printing time (normal mode) = 1d 2h 3m 4s')
        self.assertEqual(o['tempo_normal_s'],93784)
    def test_conflicting_or_invalid_metadata(self):
        for bad in ('-5s','NaN','1h 99m','99999d','0s','5m garbage','10m 2h'):
            self.assertIsNone(parse_cli_metadata('; estimated printing time (normal mode) = '+bad)['tempo_normal_s'])
        self.assertIsNone(parse_cli_metadata(REAL_FMT+'; estimated printing time (normal mode) = 1m')['tempo_normal_s'])
        self.assertIsNone(parse_cli_metadata('; filament used [mm] = 1.2, 5.0')['filamento_reportado_mm'])
        self.assertIsNone(parse_cli_metadata('M117 estimated printing time (normal mode) = 12s')['tempo_normal_s'])
    def test_profile_config(self):
        _,ini=P.config({'densidade_material':1.27,'custo_kg':123})
        self.assertIn('filament_density = 1.27\n',ini)
        self.assertIn('filament_cost = 123.0\n',ini)
        _,default=P.config({})
        self.assertIn('filament_density = 0.0\n',default)
        for a in ({'densidade_material':float('nan')},{'custo_kg':-1},{'densidade_material':30}):
            with self.assertRaises(ValueError):P.config(a)
if __name__=='__main__':unittest.main()
