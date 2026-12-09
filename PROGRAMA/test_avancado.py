import unittest, math
from unittest.mock import patch
import fatiador_avancado as A
from test_autonomia import cube
from fatiador_local import MARKER

@unittest.skipUnless(A.AVAILABLE,'Shapely indisponível')
class Advanced(unittest.TestCase):
    def test_offset(self):
        g=A.region([[(0,0),(10,0),(10,10),(0,10),(0,0)]])
        self.assertAlmostEqual(A.inset(g,.5).area,81)
        self.assertEqual(A.inset(g,1.5).bounds,(1.5,1.5,8.5,8.5))
    def test_hole_and_island(self):
        sq=lambda a,b:[(a,a),(b,a),(b,b),(a,b),(a,a)]
        g=A.region([sq(0,10),sq(2,8),sq(4,6)])
        self.assertAlmostEqual(g.area,68)
        for path in A.raster(g,.4):self.assertTrue(g.covers(A.LineString(path)))
        for path in A.raster(g,.4,True):self.assertTrue(g.covers(A.LineString(path)))
    def test_concave(self):
        g=A.region([[(0,0),(10,0),(10,4),(4,4),(4,10),(0,10),(0,0)]])
        self.assertTrue(g.covers(A.inset(g,.5)));self.assertGreater(A.inset(g,.5).area,0)
    def test_split(self):
        g=A.region([[(0,0),(4,0),(4,1.8),(6,1.8),(6,0),(10,0),(10,4),(6,4),(6,2.2),(4,2.2),(4,4),(0,4),(0,0)]])
        self.assertEqual(len(list(A.polygons(A.inset(g,.3)))),2)
    def test_invalid(self):
        with self.assertRaises(ValueError):A.region([[(0,0),(4,4),(4,0),(0,4),(0,0)]])
    def test_touching(self):
        with self.assertRaises(ValueError):A.region([[(0,0),(4,0),(4,4),(0,4),(0,0)],[(4,0),(8,0),(8,4),(4,4),(4,0)]])
    def test_walls(self):
        r=A.fatiar([cube()],{'paredes':3,'camadas_topo':0,'camadas_base':0,'preenchimento':0,'altura_camada':1,'largura_linha':.5})
        d=r['resumo']['comprimento_por_tipo_mm'];self.assertAlmostEqual(d['External perimeter'],76);self.assertAlmostEqual(d['Perimeter'],128);self.assertEqual(set(d),{'External perimeter','Perimeter'})
    def test_skins(self):
        r=A.fatiar([cube(hi=(20,20,4))],{'altura_camada':.5,'camadas_topo':2,'camadas_base':2,'preenchimento':10})
        ls=r['gcode'].split(';LAYER_CHANGE')[1:];self.assertEqual(len(ls),8)
        self.assertTrue(all('Solid infill' in s for s in ls[:2]));self.assertTrue(all('Top solid infill' in s for s in ls[-2:]));self.assertTrue(all('Internal infill' in s for s in ls[2:6]));self.assertTrue(all('Internal infill' not in s for s in ls[:2]+ls[-2:]))
    def test_local_shelf(self):
        r=A.fatiar([cube(hi=(20,20,2)),cube((10,10,2),(15,20,4))],{'altura_camada':.5,'paredes':1,'camadas_topo':1,'camadas_base':1})
        s=r['gcode'].split(';LAYER_CHANGE')[4];self.assertIn('Top solid infill',s);self.assertIn('Internal infill',s)
    def test_overlap(self):
        with self.assertRaises(ValueError):A.fatiar([cube(),cube((15,15,0),(25,25,2))],{})
    def test_thin(self):
        r=A.fatiar([cube(hi=(10.8,20,2))],{'paredes':4});self.assertGreater(r['resumo']['ocorrencias_finas'],0)
    def test_empty(self):
        with self.assertRaises(ValueError):A.fatiar([cube(hi=(10.1,20,2))],{'paredes':4})
    def test_bad_params(self):
        for a in [{'paredes':2.5},{'camadas_topo':31},{'altura_camada':float('nan')},{'preenchimento':-1}]:
            with self.subTest(a=a),self.assertRaises(ValueError):A.fatiar([cube()],a)
    def test_marker(self):
        r=A.fatiar([cube()],{});self.assertTrue(r['experimental']);self.assertIn(MARKER,r['gcode']);self.assertNotIn('M104',r['gcode'])
    def test_missing_dependency(self):
        with patch.object(A,'AVAILABLE',False),self.assertRaises(ValueError):A.fatiar([cube()],{})
if __name__=='__main__':unittest.main(verbosity=2)
