import unittest, math
import fatiador_avancado as A
from test_autonomia import cube
from fatiador_local import MARKER
@unittest.skipUnless(A.AVAILABLE,'Shapely indisponível')
class Infill(unittest.TestCase):
    def setUp(self):
        from shapely.geometry import box
        self.g=box(0,0,36,36).difference(box(10,10,20,20))
    def p(self,pattern,z=1,seed=42,density=20):
        from preenchimentos import paths
        return paths(self.g,.45,density,pattern,z,1,seed,A.raster,A.inset,A.rings)
    def test_all_inside(self):
        from preenchimentos import PATTERNS
        for pat in PATTERNS:
            with self.subTest(pat=pat):
                ps=self.p(pat);self.assertTrue(ps)
                self.assertTrue(all(self.g.buffer(1e-7).covers(A.LineString(p)) for p in ps))
    def test_unique_patterns(self):
        from preenchimentos import PATTERNS
        self.assertEqual(len({str(self.p(p)) for p in PATTERNS}),len(PATTERNS))
    def test_gyroid_z(self):self.assertNotEqual(self.p('giroide',1),self.p('giroide',2))
    def test_gyroid_field(self):
        q=2*math.pi/(3.2*.45/.2)
        for path in self.p('giroide'):
            for x,y in path:
                X,Y,Z=q*x,q*y,q
                self.assertLess(abs(math.sin(X)*math.cos(Y)+math.sin(Y)*math.cos(Z)+math.sin(Z)*math.cos(X)),.08)
    def test_honeycomb_angles(self):
        for path in self.p('colmeia'):
            for (x,y),(u,v) in zip(path,path[1:]):
                a=math.degrees(math.atan2(v-y,u-x))%60
                self.assertLess(min(a,60-a),1e-5)
    def test_no_duplicate_honeycomb(self):
        ps=self.p('colmeia');ls=[A.LineString(p) for p in ps]
        self.assertAlmostEqual(sum(g.length for g in ls),A.unary_union(ls).length,places=6)
    def test_voronoi_seed(self):
        self.assertEqual(self.p('voronoi',seed=17),self.p('voronoi',seed=17));self.assertNotEqual(self.p('voronoi',seed=17),self.p('voronoi',seed=18))
    def test_zero(self):self.assertEqual(self.p('giroide',density=0),[])
    def test_solid(self):self.assertEqual(self.p('voronoi',density=100),self.p('linhas',density=100))
    def test_density_trend(self):
        for pat in ['giroide','colmeia','voronoi']:
            with self.subTest(pat=pat):
                length=lambda d:sum(A.LineString(p).length for p in self.p(pat,density=d))
                self.assertGreater(length(30),length(10))
    def test_invalid(self):
        with self.assertRaises(ValueError):self.p('fake')
        with self.assertRaises(ValueError):A.fatiar([cube()],{'semente_voronoi':-1})
    def test_api_pattern(self):
        for pat in ['giroide','colmeia','voronoi']:
            r=A.fatiar([cube(hi=(30,30,2))],{'altura_camada':.5,'camadas_topo':0,'camadas_base':0,'padrao_local':pat,'preenchimento':25})
            self.assertEqual(r['resumo']['preenchimento_local']['efetivo'],pat);self.assertIn(MARKER,r['gcode']);self.assertIn('Internal infill',r['gcode']);self.assertTrue(r['experimental'])
    def test_profile_and_fallback(self):
        r=A.fatiar([cube()],{'padrao':'cubico'});self.assertEqual(r['resumo']['preenchimento_local']['efetivo'],'linhas');self.assertTrue(any('Cúbico' in s for s in r['avisos']))
    def test_limit(self):
        from shapely.geometry import box
        from preenchimentos import gyroid
        with self.assertRaises(ValueError):gyroid(box(0,0,2000,2000),.15,.99,0)
if __name__=='__main__':unittest.main()
