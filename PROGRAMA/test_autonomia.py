import unittest, tempfile, pathlib, struct, base64, json, os, math
import fatiador_local as F
from gerencia import Manager

def cube(lo=(10,10,0),hi=(20,20,2)):
    x,y,z=lo;X,Y,Z=hi
    v=[(x,y,z),(X,y,z),(X,Y,z),(x,Y,z),(x,y,Z),(X,y,Z),(X,Y,Z),(x,Y,Z)]
    faces=[(0,1,2),(0,2,3),(4,6,5),(4,7,6),(0,4,5),(0,5,1),(1,5,6),(1,6,2),(2,6,7),(2,7,3),(3,7,4),(3,4,0)]
    def pack(fmt,a):return base64.b64encode(struct.pack('<'+fmt*len(a),*a)).decode()
    return dict(posicoes=pack('f',[t for x,y,z in v for t in (x,z,-y)]),indices=pack('I',[i for f in faces for i in f]))
class Geometry(unittest.TestCase):
    def test_transform(self):
        v,f=F.decode(cube());self.assertEqual(v[0],(10,10,0));self.assertEqual(len(f),12)
    def test_contour(self):
        v,f=F.decode(cube());l=F.contours(v,f,1);self.assertEqual(len(l),1);self.assertEqual(l[0][0],l[0][-1]);self.assertAlmostEqual(sum(math.dist(a,b) for a,b in zip(l[0],l[0][1:])),40)
    def test_hole(self):
        outer=[(0,0),(10,0),(10,10),(0,10),(0,0)];inner=[(3,3),(7,3),(7,7),(3,7),(3,3)]
        paths=list(F.raster([outer,inner],1));self.assertTrue(any(p==[(0,4.5),(3,4.5)] or p==[(3,4.5),(0,4.5)] for p in paths));self.assertFalse(any(min(a[0],b[0])<5<max(a[0],b[0]) and 3<a[1]<7 for a,b in paths))
    def test_preview(self):
        r=F.fatiar([cube()],{'altura_camada':.25,'preenchimento':20});self.assertEqual(r['resumo']['camadas'],8);self.assertGreater(r['resumo']['gramas'],0);self.assertIn(F.MARKER,r['gcode']);self.assertNotIn('M104',r['gcode']);self.assertTrue(r['experimental'])
    def test_multiple(self):
        r=F.fatiar([cube(),cube((30,30,0),(35,35,2))],{});self.assertIn('X35.00000',r['gcode'])
    def test_density_zero(self):self.assertNotIn('Internal infill',F.fatiar([cube()],{'preenchimento':0})['gcode'])
    def test_outside(self):
        with self.assertRaises(ValueError):F.fatiar([cube((-1,0,0),(1,1,1))],{})
    def test_nonfinite(self):
        with self.assertRaises(ValueError):F.fatiar([cube()],{'altura_camada':float('nan')})
    def test_bad_index(self):
        p=cube();p['indices']=base64.b64encode(struct.pack('<III',0,1,999)).decode()
        with self.assertRaises(ValueError):F.decode(p)
    def test_open(self):
        v,f=F.decode(cube());
        with self.assertRaises(ValueError):F.contours(v,f[:-1],1)
    def test_partial_layer(self):self.assertEqual(F.fatiar([cube(hi=(20,20,2.1))],{'altura_camada':.4})['resumo']['camadas'],6)
class Management(unittest.TestCase):
    def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.m=Manager(self.tmp.name,'absent')
    def tearDown(self):self.tmp.cleanup()
    def test_inventory(self):self.assertFalse(next(e for e in self.m.info()['engines'] if e['id']=='scan3d')['disponivel'])
    def test_save_restore(self):
        self.m.save({'schema':1,'objetos':[{'nome':'cubo'}]});self.assertEqual(self.m.session()['objetos'][0]['nome'],'cubo');self.m.save({'schema':1,'objetos':[]});self.assertEqual(self.m.previous()['objetos'][0]['nome'],'cubo');self.assertEqual(self.m.session()['objetos'],[])
    def test_bad_schema(self):
        with self.assertRaises(ValueError):self.m.save({'schema':2,'objetos':[]})
    def test_plugin(self):
        self.m.plugin({'id':'teste','nome':'Teste','versao':'1'});self.m.plugin({'id':'teste','nome':'Teste','versao':'2'});self.assertEqual(len(self.m.info()['plugins']),1);self.assertEqual(self.m.info()['plugins'][0]['versao'],'2')
    def test_plugin_path(self):
        with self.assertRaises(ValueError):self.m.plugin({'id':'../x','nome':'Teste','versao':'1'})
class Integration(unittest.TestCase):
    def test_server(self):
        with tempfile.TemporaryDirectory() as td:
            os.environ['MESA3D_DATA']=td
            import servidor as S
            r=S.fatiar({'pecas':[cube()],'motor':'local','ajustes':{}});self.assertTrue(r['experimental']);self.assertIsNone(r['gcode']);self.assertEqual(list(pathlib.Path(S.SAIDA).iterdir()),[])
            with self.assertRaises(ValueError):S.imprimir({'gcode':r['texto_gcode']})
            with self.assertRaises(ValueError):S.salvar({'nome':'x.gcode','texto':r['texto_gcode']})
if __name__=='__main__':unittest.main(verbosity=2)
