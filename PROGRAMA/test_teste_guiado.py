import unittest, time
from teste_guiado import inspect_gcode, diagnose, SYMPTOMS
from impressoras import Conexao
G='G21\nG90\nM82\nG92 E0\nM109 S200\nG1 Z0.2\nG1 X1 Y2 E0.5\nG1 X2 Y3 E0.8\n'
class Guided(unittest.TestCase):
 def test_absolute(self):
  a=inspect_gcode(G);self.assertEqual(a['depositos'],2);self.assertAlmostEqual(a['extrusao_comandada_mm'],.8);self.assertEqual(a['primeiro_z_mm'],.2)
 def test_relative(self):self.assertEqual(inspect_gcode('G91\nM83\nG1 X1 E1\nG1 X1 E1\nG1 X1 E-1')['depositos'],2)
 def test_reset(self):self.assertEqual(inspect_gcode('M82\nG1 X1 E1\nG92 E0\nG1 X2 E1')['extrusao_comandada_mm'],2)
 def test_purge_not_xy(self):self.assertEqual(inspect_gcode('G1 E5\nG1 X10')['depositos'],0)
 def test_prefix(self):self.assertEqual(inspect_gcode(G,6)['depositos'],0)
 def test_unsupported(self):self.assertEqual(inspect_gcode('G2 X3 E1')['modos_nao_analisados'],['G2'])
 def test_inch(self):self.assertAlmostEqual(inspect_gcode('G20\nG1 Z.01\nG1 X1 E.1')['primeiro_z_mm'],.254)
 def test_diagnosis(self):
  for s in SYMPTOMS:
   d=diagnose(G,{'linha':8,'bico':'150/200','conectado':True,'pausa_confirmada':True},s,{'altura_camada':.2});self.assertTrue(d['achados']);self.assertTrue(d['pausa_envio_confirmada']);self.assertEqual(len(d['sha256']),64)
 def test_no_file_deposition(self):self.assertEqual(diagnose('G1 X1',{},'sem_extrusao')['achados'][0]['origem'],'arquivo')
 def test_virtual_pause(self):
  c=Conexao();c.conectar('VIRTUAL');
  try:
   c.imprimir(G+'G1 X3 E1\n'*100,'teste',{'modelo':'labirinto'});c.pausar(True)
   end=time.monotonic()+3
   while not c.situacao().get('pausa_confirmada') and time.monotonic()<end:time.sleep(.02)
   self.assertTrue(c.situacao()['pausa_confirmada']);n=c.situacao()['linha'];time.sleep(.1);self.assertEqual(n,c.situacao()['linha']);self.assertEqual(c.job_test['modelo'],'labirinto');c.pausar(False);c.trab.join(5);self.assertFalse(c.situacao()['imprimindo']);self.assertEqual(c.situacao()['linha'],108)
  finally:c.desconectar()
 def test_no_connection(self):
  with self.assertRaises(RuntimeError):Conexao().imprimir(G)
 def test_no_ack(self):
  c=Conexao();c.porta=object();c.comando=lambda *a:['Error: failure'];c.imprimir(G);c.trab.join(1);self.assertEqual(c.situacao()['linha'],0);self.assertTrue(c.situacao()['erro_envio']);c.porta=None
