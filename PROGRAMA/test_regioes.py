import unittest, math
import fatiador_avancado as A
from test_autonomia import cube
@unittest.skipUnless(A.AVAILABLE,'Shapely indisponível')
class Regions(unittest.TestCase):
 def setUp(self):
  from shapely.geometry import box
  self.g=box(0,0,30,30).difference(box(12,12,18,18));self.tile={'id':'custom:test','nome':'X','passo':8,'tracos':[[[0,0],[1,1]],[[0,1],[1,0]]]};self.r={'limites':[0,0,0,15,30,5],'padrao':'custom:test','densidade':20,'angulo':0}
 def cfg(self,rs=None,**extra):
  from regioes_infill import validate
  return validate(dict(padroes_personalizados=[self.tile],regioes_infill=rs or [],**extra),[235,235,280],'linhas',15)
 def test_partition(self):
  from regioes_infill import partition
  t,r,b,_=self.cfg([self.r]);parts=list(partition(self.g,1,r,b));self.assertEqual(len(parts),2);self.assertAlmostEqual(sum(g.area for _,g,_ in parts),self.g.area);self.assertEqual(parts[0][1].intersection(parts[1][1]).area,0)
 def test_priority(self):
  from regioes_infill import partition
  t,r,b,_=self.cfg([self.r,{**self.r,'padrao':'grade'}]);p=list(partition(self.g,1,r,b));self.assertEqual(p[0][0],2);self.assertEqual(p[0][2][0],'grade');self.assertEqual(len(p),2)
 def test_z(self):
  from regioes_infill import partition
  t,r,b,_=self.cfg([self.r]);self.assertEqual([i for i,_,_ in partition(self.g,5,r,b)],[0])
 def test_custom_clip(self):
  from regioes_infill import generate
  t,r,b,_=self.cfg([self.r]);p=generate(self.g,('custom:test',20,30),t,.45,1,1,42,A.raster,A.inset,A.rings);self.assertTrue(p);self.assertTrue(all(self.g.buffer(1e-7).covers(A.LineString(q)) for q in p))
 def test_custom_repeated(self):
  from regioes_infill import generate
  t,r,b,_=self.cfg();fn=lambda d:generate(self.g,('custom:test',d,0),t,.45,1,0,42,A.raster,A.inset,A.rings);self.assertEqual(fn(20),fn(20));self.assertGreater(sum(A.LineString(p).length for p in fn(40)),sum(A.LineString(p).length for p in fn(20)))
 def test_bad_bounds(self):
  with self.assertRaises(ValueError):self.cfg([{**self.r,'limites':[1,0,0,0,30,5]}])
 def test_bad_pattern(self):
  with self.assertRaises(ValueError):self.cfg([{**self.r,'padrao':'unknown'}])
 def test_bad_point(self):
  self.tile['tracos']=[[[0,0],[2,1]]]
  with self.assertRaises(ValueError):self.cfg()
 def test_metrics(self):
  from regioes_infill import Metrics
  for angle,want in [(0,1),(90,0),(45,.5)]:
   m=Metrics(angle);m.add([[(0,0),(10,0)]]);self.assertAlmostEqual(m.report()['alinhamento'],want)
 def test_directional(self):
  from regioes_infill import generate,Metrics
  t,r,b,_=self.cfg();m=Metrics(30);p=generate(self.g,("direcional",20,30),t,.45,1,1,42,A.raster,A.inset,A.rings);m.add(p);self.assertAlmostEqual(m.report()["alinhamento"],1)
 def test_zero(self):
  from regioes_infill import generate
  t,r,b,_=self.cfg();self.assertEqual(generate(self.g,('custom:test',0,0),t,.45,1,0,42,A.raster,A.inset,A.rings),[])
 def test_full(self):
  from regioes_infill import generate
  t,r,b,_=self.cfg();fn=lambda p:generate(self.g,(p,100,0),t,.45,1,0,42,A.raster,A.inset,A.rings);self.assertEqual(fn('custom:test'),fn('linhas'))
 def test_integration(self):
  r=A.fatiar([cube(hi=(30,30,6))],dict(altura_camada=.5,camadas_topo=1,camadas_base=1,padroes_personalizados=[self.tile],regioes_infill=[self.r]));s=r['resumo'];self.assertEqual({v['padrao'] for v in s['regioes_infill']},{'custom:test','linhas'});self.assertAlmostEqual(sum(v['volume_core_mm3'] for v in s['regioes_infill']),s['preenchimento_local']['volume_core_mm3']);self.assertIn('Top solid infill',s['comprimento_por_tipo_mm']);self.assertTrue(r['experimental']);self.assertIn('MESA3D_SIMULACAO_NAO_IMPRIMIR',r['gcode'])
 def test_global_custom(self):
  r=A.fatiar([cube(hi=(30,30,2))],dict(altura_camada=.5,camadas_topo=0,camadas_base=0,padroes_personalizados=[self.tile],padrao_local='custom:test'));self.assertEqual(r['resumo']['preenchimento_local']['efetivo'],'custom:test')
 def test_ellipse(self):
  from regioes_infill import partition
  t,r,b,_=self.cfg([{**self.r,'forma':'elipse'}]);self.assertAlmostEqual(r[0][1].area,math.pi*7.5*15,delta=.2);p=list(partition(self.g,1,r,b));self.assertAlmostEqual(sum(g.area for _,g,_ in p),self.g.area)
 def test_polygon_concave(self):
  t,r,b,_=self.cfg([{**self.r,'forma':'poligono','pontos':[[0,0],[10,0],[10,3],[3,3],[3,10],[0,10]]}]);self.assertAlmostEqual(r[0][1].area,51)
 def test_crossed_polygon(self):
  with self.assertRaises(ValueError):self.cfg([{**self.r,'forma':'poligono','pontos':[[0,0],[10,10],[0,10],[10,0]]}])
 def test_polygon_outside(self):
  with self.assertRaises(ValueError):self.cfg([{**self.r,'forma':'poligono','pontos':[[0,0],[20,0],[0,10]]}])
 def test_polygon_with_ellipse_priority(self):
  from regioes_infill import partition
  t,r,b,_=self.cfg([{**self.r,'forma':'poligono','pontos':[[0,0],[15,0],[0,30]]},{**self.r,'forma':'elipse','padrao':'grade'}]);p=list(partition(self.g,1,r,b));self.assertEqual(p[0][0],2);self.assertAlmostEqual(sum(g.area for _,g,_ in p),self.g.area);self.assertAlmostEqual(p[0][1].intersection(p[1][1]).area,0)
if __name__=='__main__':unittest.main()
