import unittest,math
import fatiador_avancado as A
from test_autonomia import cube
from fatiador_local import MARKER
if A.AVAILABLE:
    from shapely.geometry import box,GeometryCollection
    from suportes import plan,taper

@unittest.skipUnless(A.AVAILABLE,'Shapely indisponível')
class Supports(unittest.TestCase):
    def p(self,s,**kw):return plan(s,.5,.45,[50,50,50],**kw)
    def test_vertical(self):
        g=box(10,10,20,20);r,_,m=self.p([g]*5);self.assertEqual(m['balancos'],0);self.assertTrue(all(x.is_empty for x in r))
    def test_floating(self):
        g=box(10,10,20,20);e=GeometryCollection();r,i,m=self.p([e]*5+[g]*2,z=.5)
        self.assertEqual(m['folga_z_camadas'],1);self.assertEqual(m['camadas_suporte'],4);self.assertTrue(r[4].is_empty);self.assertEqual(m['area_sem_cobertura_mm2'],0);self.assertGreater(i[3].area,0)
    def test_clearance(self):
        b=box(10,10,14,20);t=box(10,10,25,20);s=[b]*6+[t]*3;r,_,m=self.p(s,xy=.4,z=0)
        self.assertGreater(m['area_balanco_mm2'],0)
        for j,g in enumerate(r):self.assertLess(g.intersection(s[j].buffer(.4)).area,1e-8)
    def test_blocked(self):
        b=box(10,10,20,20);e=GeometryCollection();r,_,m=self.p([b,b,e,e,b],z=0);self.assertGreater(m['area_sem_cobertura_mm2'],0);self.assertTrue(all(x.is_empty for x in r))
    def test_angle(self):
        s=[box(10,10,20,20),box(10,10,20.4,20)];self.assertEqual(self.p(s,angle=30,z=0)[2]['balancos'],0);self.assertGreater(self.p(s,angle=75,z=0)[2]['balancos'],0)
    def test_branch_reduces_envelope(self):
        e=GeometryCollection();s=[e]*12+[box(10,10,20,20)]*2
        a=self.p(s,mode='normal',z=0)[2];b=self.p(s,mode='ramificado',z=0)[2]
        self.assertLess(b['volume_envelope_mm3'],a['volume_envelope_mm3']);self.assertEqual(b['area_sem_cobertura_mm2'],0)
    def test_connected(self):
        e=GeometryCollection();s=[e]*8+[box(10,10,20,20)]*2;r,_,_=self.p(s,mode='ramificado',z=0)
        for i in range(1,len(r)):
            if not r[i].is_empty:self.assertGreater(r[i].intersection(r[i-1]).area,0)
    def test_invalid(self):
        for kw in [{'angle':0},{'xy':float('inf')},{'interface':1.5},{'mode':'x'},{'branch_angle':46}]:
            with self.subTest(kw=kw),self.assertRaises(ValueError):self.p([box(1,1,2,2)],**kw)
    def test_interface_disabled(self):
        e=GeometryCollection();r,i,m=self.p([e]*6+[box(10,10,20,20)],interface=0,z=0);self.assertTrue(all(g.is_empty for g in i));self.assertGreater(m['camadas_suporte'],0)
    def test_gap_too_large(self):
        e=GeometryCollection();r,i,m=self.p([e,box(10,10,20,20)],z=2);self.assertGreater(m['area_sem_cobertura_mm2'],0);self.assertTrue(all(g.is_empty for g in r))
    def test_integration(self):
        r=A.fatiar([cube((10,10,3),(20,20,5))],{'altura_camada':.5,'suporte':True,'folga_z_suporte':.5});self.assertIn('Support material',r['gcode']);self.assertIn('Support material interface',r['gcode']);self.assertIn(MARKER,r['gcode']);self.assertTrue(r['experimental']);self.assertGreater(r['resumo']['suportes']['camadas_suporte'],0)
    def test_off(self):
        r=A.fatiar([cube((10,10,3),(20,20,5))],{'suporte':False});self.assertNotIn('Support material',r['gcode']);self.assertIsNone(r['resumo']['suportes'])
    def test_invalid_density(self):
        with self.assertRaises(ValueError):A.fatiar([cube()],{'suporte':True,'densidade_suporte':0})
    def test_area_bounds(self):
        e=GeometryCollection();r,_,_=self.p([e]*3+[box(0,0,3,3)],mode='ramificado',z=0)
        self.assertTrue(all(box(0,0,50,50).covers(g) for g in r if not g.is_empty))
