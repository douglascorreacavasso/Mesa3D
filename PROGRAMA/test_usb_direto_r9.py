import unittest,re,tempfile
from unittest.mock import patch
import usb_direto_r9 as U
import impressoras as IMP

JOB="""G21
G90
M83
M190 S50
M109 S240
G28
;LAYER:0
G1 Z0.3 F600
G1 X5 Y5 F1000
G1 X10 Y5 E1
;LAYER:1
G1 Z0.6
G1 X15 Y5 E1
M104 S0
M140 S0
M107
"""
class Clock:
 def __init__(self):self.t=0.
 def now(self):return self.t
 def sleep(self,s):self.t+=s
class Port:
 def __init__(self,advanced=True,inject=None,cold=False):
  self.q=[];self.raw=[];self.cmds=[];self.nt=0.;self.bt=0.;self.advanced=advanced;self.inject=inject;self.cold=cold;self.once=set()
 def escrever(self,raw):
  self.raw.append(raw)
  if raw=='M110 N0\n':self.q.append('ok N0' if self.advanced else 'ok');return len(raw)
  if raw=='M112\n':self.cmds.append('M112');return len(raw)
  m=re.fullmatch(r'N(\d+) (.*)\*(\d+)\n',raw);assert m,raw
  n=int(m[1]);cmd=m[2];assert raw==U.packet(n,cmd)
  self.cmds.append(cmd)
  if self.inject:
   val=self.inject(self,n,cmd)
   if val is not None:self.q.extend(val);return len(raw)
  if cmd.startswith('M104 S'):self.nt=float(cmd.split('S')[1])
  if cmd.startswith('M140 S'):self.bt=float(cmd.split('S')[1])
  ans='ok N'+str(n) if self.advanced else 'ok'
  if cmd=='M105':ans+=f' T:{20 if self.cold else self.nt or 20}/{self.nt} B:{20 if self.cold else self.bt or 20}/{self.bt}'
  self.q.append(ans);return len(raw)
 def ler_linhas(self):q=self.q;self.q=[];return q
 def fechar(self):pass
def setup(port,hook=None,owned=lambda:True,timeout=10):
 c=Clock();s={}
 def upd(d):
  s.update(d)
  if hook:hook(st,d)
 st=U.NativeStream(port,owned,upd,clock=c.now,sleep=c.sleep,ack_timeout=2,thermal_timeout=timeout)
 return st,s
class Tests(unittest.TestCase):
 def run_job(self,p,hook=None,owned=lambda:True,timeout=10):
  st,s=setup(p,hook,owned,timeout);entries,_=U.plan(JOB,(220,220,250));st.run(entries);return st,s
 def test_healthy_numbered(self):
  p=Port();_,s=self.run_job(p);self.assertEqual(s['fase_usb'],'controlador_concluiu');self.assertEqual(s['qualidade_fisica'],'nao_avaliada');self.assertTrue(s['cancelamento_termico']['confirmado'])
  self.assertNotIn('M109 S240',p.cmds);self.assertNotIn('M190 S50',p.cmds)
  i=p.cmds.index('G1 X10 Y5 E1');self.assertGreaterEqual(p.cmds[:i].count('M105'),6)
  self.assertEqual(s['camada'],2);self.assertEqual(p.cmds[-2:],['M400','M105'])
 def test_legacy_plain_ack(self):
  _,s=self.run_job(Port(False));self.assertEqual(s['fase_usb'],'controlador_concluiu')
 def test_resend_current_number(self):
  def inj(p,n,c):
   if c=='G1 Z0.3 F600' and n not in p.once:p.once.add(n);return ['Error: checksum mismatch',f'Resend: {n}','ok']
  p=Port(inject=inj);_,s=self.run_job(p);self.assertEqual(s['fase_usb'],'controlador_concluiu');self.assertEqual(p.cmds.count('G1 Z0.3 F600'),2);self.assertEqual(s['resends'],1)
 def test_resend_wrong_or_plain(self):
  for advanced,offset in ((False,0),(True,-1)):
   def inj(p,n,c):return [f'Resend: {n+offset}'] if c=='G1 Z0.3 F600' else None
   p=Port(advanced,inj);_,s=self.run_job(p);self.assertEqual(s['fase_usb'],'parada_nao_confirmada');self.assertEqual(p.cmds.count('G1 Z0.3 F600'),1);self.assertIn('M112',p.cmds);self.assertNotIn('G1 X5 Y5 F1000',p.cmds)
 def test_lost_ack_never_replayed(self):
  p=Port(inject=lambda p,n,c:[] if c=='G1 Z0.3 F600' else None);_,s=self.run_job(p);self.assertEqual(p.cmds.count('G1 Z0.3 F600'),1);self.assertFalse(s['cancelamento_termico']['confirmado']);self.assertIn('M112',p.cmds)
 def test_wrong_ack(self):
  p=Port(inject=lambda p,n,c:['ok N'+str(n+1)] if c=='G1 Z0.3 F600' else None);_,s=self.run_job(p);self.assertEqual(s['fase_usb'],'parada_nao_confirmada');self.assertIn('M112',p.cmds)
 def test_cold_gate_stops_before_extrusion(self):
  p=Port(cold=True);_,s=self.run_job(p,timeout=3);self.assertNotIn('G1 X10 Y5 E1',p.cmds);self.assertEqual(s['fase_usb'],'erro');self.assertTrue(s['cancelamento_termico']['confirmado'])
 def test_cancel_gate(self):
  def hook(st,d):
   if d.get('fase_usb')=='aquecendo':st.cancel.set()
  p=Port();_,s=self.run_job(p,hook);self.assertEqual(s['fase_usb'],'cancelado');self.assertTrue(s['cancelamento_termico']['confirmado']);self.assertNotIn('G28',p.cmds)
 def test_connection_replaced(self):
  p=Port();alive=[True]
  def hook(st,d):
   if d.get('linha')==2:alive[0]=False
  _,s=self.run_job(p,hook,lambda:alive[0]);self.assertEqual(s['fase_usb'],'parada_nao_confirmada');self.assertNotIn('M112',p.cmds)
 def test_emergency_same_port(self):
  def hook(st,d):
   if d.get('linha')==2:st.kill.set()
  p=Port();_,s=self.run_job(p,hook);self.assertEqual(s['fase_usb'],'parada_nao_confirmada');self.assertIn('M112',p.cmds)
 def test_preflight_blocks_dangerous(self):
  with self.assertRaises(ValueError):U.plan(JOB.replace('G28','M302 S0'),(220,220,250))
 def test_native_connection_worker(self):
  p=Port();con=IMP.Conexao();con.porta=p;con.info={'porta':'MOCK','firmware':'Marlin'}
  original=U.NativeStream
  def fake(*a,**kw):
   c=Clock();return original(*a,**kw,clock=c.now,sleep=c.sleep)
  with patch.object(U,'NativeStream',side_effect=fake):
   con.imprimir_direto(JOB,'fixture',(220,220,250));con.trab.join(3)
  self.assertFalse(con.trab.is_alive());self.assertEqual(con.situacao()['fase_usb'],'controlador_concluiu');self.assertFalse(con._native_active)
 def test_owner_no_octo_api_and_feedback(self):
  con=IMP.Conexao()
  with tempfile.TemporaryDirectory() as d:
   busy=[False];o=U.Owner(d,con,lambda:busy[0])
   with self.assertRaises(ValueError):o.select({'ativo':True,'confirmado':True})
   o.select({'ativo':True,'confirmado':True,'octoprint_liberado':True});self.assertTrue(o.selected)
   con.estado.update(sha256_usb='a'*64,fase_usb='controlador_concluiu',imprimindo=False)
   o.feedback({'resultado':'reprovada','nota':'fixture'})
   self.assertEqual(o.data['quality_history'][0]['resultado'],'reprovada')
   self.assertEqual(con.estado['qualidade_fisica'],'reprovada')
   self.assertFalse(U.Owner(d,con).selected)
 def test_cancel_confirmed_not_instant(self):
  con=IMP.Conexao();con.porta=Port();con.estado['imprimindo']=True
  with tempfile.TemporaryDirectory() as d:
   o=U.Owner(d,con);o.selected=True
   with patch.object(con,'cancelar') as f:
    r=o.stop({'target':'usb'});self.assertTrue(r['ok']);self.assertFalse(r['confirmed']);f.assert_called_once()
 def test_purge_minimal_native_fatiador(self):
  from motores_embutidos.scan3d import fatiador as F
  a=dict(F.PADRAO,primeira_camada=.2,altura_camada=.2,ajuste_z=.44,purga=False,purga_extra=0.,purga_inicio_mm=.2,purga_inicio_altura=.15,fluxo=120,fluxo_primeira=120,retracao=1.5,saia=False,fluxo_por_camada=[])
  layers=[{'z':.2,'caminhos':[('parede',[(5.,5.),(6.,5.),(6.,6.)])]}]
  g,_=F._gcode(layers,a)
  self.assertEqual(g.count('purga mínima próxima'),1)
  seq=['G0 X5.000 Y5.000 F9000','G1 Z0.790 F240','G1 E0.200 F150','G1 Z0.640 F240',';TYPE:parede']
  at=[g.index(x) for x in seq];self.assertEqual(at,sorted(at))
  self.assertIn('G1 Z50.64 F600',g)
  with self.assertRaises(ValueError):F._gcode(layers,dict(a,purga=True))
 def test_seed_idempotent_native_knowledge(self):
  from conhecimento import Knowledge
  import json,pathlib
  d=json.loads((pathlib.Path(__file__).parent/'aprendizado_fdm_r9.json').read_text(encoding='utf8'))
  with tempfile.TemporaryDirectory() as p:
   k=Knowledge(p);k.observe('fixture','registro anterior');old=k.summary()
   self.assertTrue(k.importar_caso_fdm(d)['novo']);s=k.summary()
   self.assertFalse(k.importar_caso_fdm(d)['novo']);self.assertEqual(k.summary(),s)
   self.assertEqual(s['episodios'],old['episodios']+1)
   self.assertEqual(k.casos_fdm()['casos'][0]['resultado_fisico'],'reprovada')
   self.assertEqual(k.casos_fdm()['casos'][0]['hipotese_proxima']['status'],'não testada')
if __name__=='__main__':unittest.main(verbosity=2)

