import tempfile, unittest, pathlib, struct, subprocess
from unittest.mock import patch
import prusa_local as P
from test_autonomia import cube
from teste_guiado import inspect_gcode
from fatiador_local import MARKER

class PrusaAdapter(unittest.TestCase):
 def test_profile(self):
  mesa,ini=P.config({'mesa':[235,235,280],'temp_bico':205,'temp_mesa':60,'padrao':'giroide'})
  self.assertEqual(mesa,[235,235,280]);self.assertIn('fill_pattern = gyroid',ini);self.assertIn('M109 S205',ini);self.assertNotIn('M500',ini);self.assertIn('layer_gcode = G92 E0\n',ini);self.assertIn('use_relative_e_distances = 1\n',ini)
 def test_invalid(self):
  for a in [{'temp_bico':500},{'altura_camada':float('nan')},{'padrao':'voronoi'},{'mesa':[0,10,10]}]:
   with self.subTest(a=a),self.assertRaises(ValueError):P.config(a)
 def test_stl(self):
  with tempfile.TemporaryDirectory() as d:
   p=pathlib.Path(d)/'mesh.stl';self.assertEqual(P.stl([cube(),cube((30,30,0),(40,40,2))],[235,235,280],p),(25,25));b=p.read_bytes();self.assertEqual(struct.unpack_from('<I',b,80)[0],24);self.assertEqual(len(b),84+50*24)
 def test_outside(self):
  with tempfile.TemporaryDirectory() as d,self.assertRaises(ValueError):P.stl([cube((-1,0,0),(1,1,1))],[235,235,280],pathlib.Path(d)/'x')
 def test_missing(self):
  with patch.object(P,'executable',return_value=None),self.assertRaisesRegex(ValueError,'não encontrado'):P.slice_model([cube()],{},'.')
 def test_subprocess_contract(self):
  def fake(args,**kw):
   self.assertEqual(args[0],'fake-prusa');self.assertIn('--export-gcode',args);self.assertTrue(pathlib.Path(args[-1]).is_file());self.assertIn('bed_shape',pathlib.Path(args[args.index('--load')+1]).read_text());pathlib.Path(args[args.index('--output')+1]).write_text('G21\nG90\nM83\nG28\nM109 S205\n;LAYER_CHANGE\nG1 Z0.2\nG1 X10 Y10\nG1 X20 Y10 E0.4\nM104 S0\n');return subprocess.CompletedProcess(args,0,'','')
  with tempfile.TemporaryDirectory() as d,patch.object(P,'executable',return_value='fake-prusa'),patch.object(P.subprocess,'run',side_effect=fake):
   r=P.slice_model([cube()],{},d);self.assertFalse(r['experimental']);self.assertTrue(pathlib.Path(r['gcode']).exists());self.assertGreater(r['resumo']['filamento_m'],0)
 def test_subprocess_error(self):
  with tempfile.TemporaryDirectory() as d,patch.object(P,'executable',return_value='fake-prusa'),patch.object(P.subprocess,'run',return_value=subprocess.CompletedProcess([],1,'','failed')),self.assertRaisesRegex(ValueError,'failed'):P.slice_model([cube()],{},d)
 def test_old_gcode_samples(self):
  for p in (pathlib.Path(__file__).parent/'SIMULACAO').glob('*.gcode'):
   with self.subTest(p=p):self.assertGreater(inspect_gcode(p.read_text())['depositos'],0)
