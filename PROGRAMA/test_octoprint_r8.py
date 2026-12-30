import copy,json,pathlib,tempfile,unittest,sys,re
import octoprint_integrado as O
from motores_embutidos.scan3d import fatiador as F
FIXTURE='; SCAN3D fixture\nG21\nG90\nM83\nM104 S150\nM140 S90\nG28\nG1 Z50 F240\nM190 S90\nM109 S245\nG1 Z3 F240\nG1 E0.6 F150\nG92 E0\n;LAYER:0\nG1 Z0.2 F600\nG0 X10 Y10 F1000\nG1 X20 Y10 E1 F1000\n;LAYER:1\nG1 Z0.4 F600\nG1 X20 Y20 E1 F1000\nG1 Z50 F600\nM104 S0\nM140 S0\n'
MESA=(235,235,280)
class Mock:
 def __init__(self):
  self.state='operational';self.file={};self.pos=0;self.pct=0;self.temp={'tool0':{'actual':25,'target':0},'bed':{'actual':25,'target':0}};self.remote={};self.calls=[];self.fail_cancel=False;self.fail_download=False;self.connected=True
 def key(self):return 'fixture-not-credential'
 def get(self,name):
  if name=='connection':return {'current':{'state':'Operational' if self.connected else 'Closed','port':'COM-MOCK'},'options':{'ports':['COM-MOCK'],'baudrates':[250000]}}
  if name=='job':return {'state':self.state,'job':{'file':copy.deepcopy(self.file)},'progress':{'filepos':self.pos,'completion':self.pct,'printTime':10,'printTimeLeft':20}}
  if name=='printer':return {'temperature':copy.deepcopy(self.temp),'state':{'flags':{'operational':self.state in ('operational','printing','paused','pausing','cancelling','starting','resuming','finishing'),'printing':self.state=='printing','paused':self.state=='paused','pausing':self.state=='pausing','cancelling':self.state=='cancelling','error':self.state=='error'}}}
  raise AssertionError(name)
 def upload(self,name,data):
  self.calls.append(('upload',name));self.remote[name]=data;return True
 def download(self,name):return self.remote[name]+(b'changed' if self.fail_download else b'')
 def select(self,name):
  self.calls.append(('select',name));self.file={'name':name,'path':name,'origin':'local','size':len(self.remote[name])};return True
 def command(self,name,data):
  self.calls.append((name,dict(data)))
  if name=='job':
   c=data['command']
   if c=='start':self.state='printing';self.temp={'tool0':{'actual':100,'target':245},'bed':{'actual':50,'target':90}}
   if c=='pause':self.state='paused' if data['action']=='pause' else 'printing'
   if c=='cancel' and not self.fail_cancel:self.state='operational';self.temp={'tool0':{'actual':245,'target':0},'bed':{'actual':90,'target':0}}
   if c=='cancel' and self.fail_cancel:self.state='cancelling'
  return True
 def stable(self):
  self.temp={'tool0':{'actual':244.9,'target':245},'bed':{'actual':90.3,'target':90}}
class TestR8(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.m=Mock();self.t=0.;self.claimed=False
  self.c=O.Controller(self.tmp.name,lambda:{'conectado':self.claimed,'imprimindo':False},self.m,clock=lambda:self.t,sleep=lambda x:None,spawn=False)
 def tearDown(self):self.tmp.cleanup()
 def configure(self):
  self.c.configure({'ativo':True,'confirmado':True})
 def prep(self):
  self.configure();r=self.c.prepare(FIXTURE,MESA,{'confirmado':True,'nome':'fixture'});return r['id']
 def cmd(self,a,id=None,**d):
  return self.c.action({'acao':a,'id':id,'confirmado':True,**d})
 def start(self):
  i=self.prep();self.cmd('upload',i);self.cmd('select',i);self.cmd('start',i,area_livre=True,supervisao=True,perfil_confirmado=True);return i
 def gate(self):
  i=self.start();r=self.c.item({'id':i});self.m.state='paused';self.m.pos=r['gate_offset']+len('@pause\n');self.m.stable();return i,r
 def test_gate_transform_and_offsets(self):
  raw,r=O.prepare_gate(FIXTURE,MESA);self.assertEqual(raw.count(b'@pause\n'),1);self.assertLess(r['gate_offset'],r['first_e']);self.assertEqual(raw[r['first_e']:r['first_e']+5],b'G1 E0');self.assertNotIn(b'M109 ',raw);self.assertNotIn(b'M190 ',raw);self.assertIn(b'G1 X20 Y10 E1 F1000',raw);self.assertEqual(len(r['layer_offsets']),2)
 def test_reject_unchecked(self):
  with self.assertRaises(ValueError):O.prepare_gate(FIXTURE.replace('M109 S245','M109 S260'),MESA)
 def test_reject_no_layers(self):
  with self.assertRaises(ValueError):O.prepare_gate(FIXTURE.replace(';LAYER:0',';x').replace(';LAYER:1',';y'),MESA)
 def test_prepare_upload_separate(self):
  i=self.prep();self.assertFalse(self.m.calls);self.cmd('upload',i);self.assertEqual([x[0] for x in self.m.calls],['upload']);self.assertEqual(self.m.state,'operational');self.cmd('select',i);self.assertEqual([x[0] for x in self.m.calls],['upload','select'])
 def test_reject_usb(self):
  self.claimed=True
  with self.assertRaises(ValueError):self.configure()
 def test_mode_block_usb(self):
  self.assertTrue(self.c.block_usb());self.m.connected=False;self.assertFalse(self.c.block_usb());self.configure();self.assertTrue(self.c.block_usb())
 def test_file_hash_mismatch(self):
  i=self.prep();self.m.fail_download=True
  with self.assertRaises(ValueError):self.cmd('upload',i)
  with self.assertRaises(ValueError):self.cmd('upload',i)
  self.assertEqual(sum(x[0]=='upload' for x in self.m.calls),1)
 def test_start_permission(self):
  i=self.prep();self.cmd('upload',i);self.cmd('select',i)
  with self.assertRaises(ValueError):self.cmd('start',i,area_livre=False,supervisao=True,perfil_confirmado=True)
  self.assertFalse(any(x[0]=='job' for x in self.m.calls))
 def test_wrong_selected_file(self):
  i=self.prep();self.cmd('upload',i);self.cmd('select',i);self.m.file['path']='other.gcode'
  with self.assertRaises(ValueError):self.cmd('start',i,area_livre=True,supervisao=True,perfil_confirmado=True)
 def test_three_reads_no_repeat(self):
  i,r=self.gate();self.c.step();self.c.step();self.assertEqual(self.m.state,'paused');self.c.step();self.assertEqual(self.m.state,'printing');self.c.step();self.assertEqual(sum(x==('job',{'command':'pause','action':'resume'}) for x in self.m.calls),1)
 def test_unstable_resets(self):
  i,r=self.gate();self.c.step();self.m.temp['bed']['actual']=75;self.c.step();self.m.stable();self.c.step();self.c.step();self.assertEqual(self.m.state,'paused');self.c.step();self.assertEqual(self.m.state,'printing')
 def test_no_resume_without_position(self):
  i,r=self.gate();self.m.pos=None;self.c.step();self.c.step();self.c.step();self.assertEqual(self.m.state,'paused')
 def test_gate_timeout_cancel(self):
  i=self.start();self.t=361;self.c.step();self.assertIsNone(self.c.run);self.assertEqual(self.c.item({'id':i})['stage'],'cancelled')
 def test_bypass_cancel(self):
  i=self.start();r=self.c.item({'id':i});self.m.pos=r['first_e']+1;self.c.step();self.assertEqual(r['stage'],'cancelled')
 def test_other_file_no_cancel(self):
  i,r=self.gate();self.m.file['path']='different.gcode';self.c.step();self.assertFalse(any(x==('job',{'command':'cancel'}) for x in self.m.calls));self.assertEqual(r['stage'],'needs_review')
 def test_cancel_thermal_pending(self):
  i=self.start();self.m.fail_cancel=True;r=self.cmd('cancel',i);self.assertFalse(r['confirmed']);self.assertTrue(self.c.run['cancelled']);self.assertFalse(any(x==('job',{'command':'pause','action':'resume'}) for x in self.m.calls))
 def test_stagnation_detection(self):
  i,r=self.gate();self.c.step();self.c.step();self.c.step();self.m.pos=r['first_e']+1;self.c.step();self.t=121;self.c.step();self.assertIn('estagnado',self.c.message)
 def test_completion_not_quality(self):
  i,r=self.gate();self.c.step();self.c.step();self.c.step();self.m.state='operational';self.m.pct=100;self.m.temp['tool0']['target']=self.m.temp['bed']['target']=0;self.c.step();self.assertEqual(r['stage'],'completed');self.assertEqual(self.c.public(r)['quality'],'pendente')
  self.cmd('feedback',i,resultado='reprovada',nota='descolou');self.assertEqual(r['stage'],'completed');self.assertEqual(self.c.public(r)['quality'],'reprovada')
  c=O.Controller(self.tmp.name,lambda:{'conectado':False},self.m,spawn=False);self.assertEqual(c.data['quality_history'][0]['resultado'],'reprovada');self.assertEqual(c.item({'id':i})['quality'],'reprovada')
 def test_calibration(self):
  self.configure();d={'confirmado':True,'calibre_conhecido':True,'bico_frio':True,'superficie_integra':True,'perfil':'s:Blu','m114':'X:100 Y:100 Z:0.70 E:0 Count X:0 Y:0 Z:0','espessura':.1};r=self.c.calibration(d);self.assertEqual(r['referencia_logica_mm'],.6);self.assertIn('s:Blu',self.c.data['calibration']);self.assertEqual(self.m.calls,[])
 def test_calibration_hot_blocks(self):
  self.configure();self.m.temp['tool0']['actual']=80
  with self.assertRaises(ValueError):self.c.calibration({'confirmado':True,'calibre_conhecido':True,'bico_frio':True,'superficie_integra':True,'perfil':'x','m114':'X:0 Y:0 Z:0.3','espessura':.1})
 def test_invalid_calibration_line(self):
  self.configure()
  with self.assertRaises(ValueError):self.c.calibration({'confirmado':True,'calibre_conhecido':True,'bico_frio':True,'superficie_integra':True,'perfil':'x','m114':'X:1 Y:1 Z:2\nX:1 Y:1 Z:1','espessura':.1})
 def test_flow_normalize_overlap(self):
  with self.assertRaises(ValueError):F.normalizar_fluxo_camadas([{'de':1,'ate':2,'fluxo':100},{'de':2,'ate':3,'fluxo':90}])
 def test_flow_changes_e_not_f(self):
  cam=[{'z':.2,'caminhos':[('parede',[(10,10),(20,10)])]},{'z':.4,'caminhos':[('parede',[(20,10),(20,20)])]}]
  a=dict(F.PADRAO,mesa=[235,235,280],temp_bico=210,temp_mesa=60,fluxo=100,fluxo_primeira=100)
  g1,_=F._gcode(cam,a);g2,_=F._gcode(cam,{**a,'fluxo_por_camada':[{'de':1,'ate':1,'fluxo':120}]})
  get=lambda s:[(float(e),float(f)) for e,f in re.findall(r'G1 X[^ ]+ Y[^ ]+ E([^ ]+) F(\d+)',s)]
  x,y=get(g1),get(g2);self.assertEqual(len(x),2);self.assertEqual([v[1] for v in x],[v[1] for v in y]);self.assertAlmostEqual(y[0][0],x[0][0]*1.2,places=4);self.assertEqual(x[1],y[1])
 def test_motriz_conflict_blocks_start(self):
  i=self.prep();self.cmd('upload',i);self.cmd('select',i);base=self.m.get
  def conflict(n):
   d=base(n)
   if n=='printer':d['state']['flags']['printing']=True
   return d
  self.m.get=conflict
  with self.assertRaises(ValueError):self.cmd('start',i,area_livre=True,supervisao=True,perfil_confirmado=True)
 def test_cancel_blocks_resume(self):
  i,r=self.gate();self.c.step();self.c.step();self.c.step();self.m.fail_cancel=True;self.cmd('cancel',i);self.m.state='paused';self.m.stable()
  with self.assertRaises(ValueError):self.cmd('resume',i)
if __name__=='__main__':unittest.main(verbosity=2)
