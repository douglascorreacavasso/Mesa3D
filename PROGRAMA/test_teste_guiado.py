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

class SerialProtocol(unittest.TestCase):
 def test_ack_classifier(self):
  from serial_win import valid_ack
  for lines in (['ok'],[' OK T:20 /0'],['busy: processing','ok']):
   self.assertTrue(valid_ack(lines))
  for lines in ([],['okay'],['ok_error'],['ok','Error: failed'],['ok','Resend: 12'],['ok','rs N12'],['ok','!! Halted'],['echo:Unknown command: X','ok']):
   self.assertFalse(valid_ack(lines),lines)
 def test_serial_transport(self):
  class Port:
   def __init__(self,reply,short=False):self.reply=reply;self.short=short;self.writes=[];self.pending=[]
   def escrever(self,packet):
    self.writes.append(packet)
    self.pending=list(self.reply)
    return len(packet)-int(self.short)
   def ler_linhas(self):
    lines,self.pending=self.pending,[]
    return lines
  c=Conexao();p=Port([' OK T:20 /0']);c.porta=p
  self.assertEqual(c.comando('M105',.1),[x.strip() for x in p.reply])
  with self.assertRaises(ValueError):c.comando('M105\nM104 S200',.1)
  with self.assertRaises(ValueError):c.comando('M105',float('nan'))
  with self.assertRaises(RuntimeError):c.comando('M105',.1,expected_port=object())
  self.assertEqual(p.writes,['M105\n'])
  p.short=True
  with self.assertRaises(OSError):c.comando('M105',.1)
 def test_stream_rejects_false_ack(self):
  for lines in (['okay'],['ok','Resend: 1'],['echo:Unknown command: G1','ok']):
   c=Conexao();c.porta=object();c.comando=lambda *a:lines
   c.imprimir('G90\n');c.trab.join(1)
   self.assertEqual(c.situacao()['linha'],0)
   self.assertTrue(c.situacao()['erro_envio'])
 def test_failed_connection_closes_port(self):
  from unittest.mock import patch
  class Port:
   closed=False
   def esperar(self,*args):return []
   def ler_linhas(self):return []
   def escrever(self,packet):raise OSError('disconnected')
   def fechar(self):self.closed=True
  c=Conexao();p=Port()
  with patch('impressoras.SW.Porta',return_value=p):
   with self.assertRaises(OSError):c.conectar('COM7')
  self.assertTrue(p.closed)
  self.assertFalse(c.situacao()['conectado'])

class FirmwareIdentity(unittest.TestCase):
 def test_declared_firmware(self):
  from impressoras import ler_m115
  a=ler_m115(['FIRMWARE_NAME:Marlin 2.1 SOURCE_CODE_URL:https://example.org/Klipper MACHINE_TYPE:Ender-3 V2 EXTRUDER_COUNT:1','ok'])
  self.assertEqual(a['firmware'],'Marlin')
  self.assertEqual(a['modelo'],'Ender-3 V2')
  self.assertEqual(a['mesa'],[220,220,250])
 def test_false_identity(self):
  from impressoras import ler_m115,mesa_do_modelo
  self.assertEqual(ler_m115(['echo: Marlin compatible','ok'])['firmware'],'')
  self.assertEqual(ler_m115(['FIRMWARE_NAME:Unknown SOURCE_CODE_URL:https://example.org/Marlin','ok'])['firmware'],'')
  for model in ('custom x100','mk30','miniature','a100','k100'):
   self.assertIsNone(mesa_do_modelo(model),model)
 def test_grbl(self):
  from impressoras import ler_m115
  self.assertEqual(ler_m115(['Grbl 1.1h'])['firmware'],'GRBL (CNC/laser)')
 def test_probe_requires_ack(self):
  from unittest.mock import patch
  from impressoras import sondar_porta
  class Port:
   def __init__(self,*a):self.pending=[]
   def esperar(self,*a):return ['start']
   def escrever(self,p):
    self.pending=['FIRMWARE_NAME:Marlin 2.1 MACHINE_TYPE:Ender-3']
    return len(p)
   def ler_linhas(self):
    lines,self.pending=self.pending,[]
    return lines
   def fechar(self):pass
  with patch('impressoras.SW.Porta',Port):
   self.assertFalse(sondar_porta({'porta':'COM7'},tempo=.03)['firmware'])

class NetworkDiscovery(unittest.TestCase):
 def test_false_positive(self):
  from unittest.mock import patch
  from impressoras import _sondar_ip
  with patch('impressoras._porta_aberta',side_effect=lambda ip,p:p in (7125,80)),patch('impressoras._http',return_value=(200,'<html>OctoPrint</html>')):
   self.assertEqual(_sondar_ip('192.168.1.2'),[])
 def test_both_http_ports(self):
  from unittest.mock import patch
  from impressoras import _sondar_ip
  with patch('impressoras._porta_aberta',side_effect=lambda ip,p:p in (80,5000)),patch('impressoras._http',side_effect=[(404,''),(200,'{"text":"OctoPrint 1.10","api":"0.1"}')]):
   items=_sondar_ip('192.168.1.2')
   self.assertEqual(len(items),1)
   self.assertEqual(items[0]['porta'],'192.168.1.2:5000')
   self.assertTrue(items[0]['confirmado'])
 def test_moonraker(self):
  from unittest.mock import patch
  from impressoras import _sondar_ip
  with patch('impressoras._porta_aberta',side_effect=lambda ip,p:p==7125),patch('impressoras._http',return_value=(200,'{"result":{"state":"ready","software_version":"v1","hostname":"printer"}}')):
   self.assertTrue(_sondar_ip('192.168.1.2')[0]['confirmado'])
 def test_unconfirmed(self):
  from unittest.mock import patch
  from impressoras import _sondar_ip
  with patch('impressoras._porta_aberta',return_value=True),patch('impressoras._http',return_value=(403,'')):
   items=_sondar_ip('192.168.1.2')
   self.assertEqual(len(items),4)
   self.assertTrue(all(not x['confirmado'] for x in items))
 def test_private_only(self):
  from impressoras import _rede_local
  for ip in ('127.0.0.1','8.8.8.8','garbage','100.64.1.1'):
   self.assertIsNone(_rede_local(ip))
  self.assertEqual(str(_rede_local('192.168.2.33')),'192.168.2.0/24')
  self.assertEqual(str(_rede_local('172.16.8.9')),'172.16.8.0/24')

class JournalStreaming(unittest.TestCase):
 def test_checkpoint_failure_visible(self):
  class Journal:
   def start(self,*a):return 'job'
   def progress(self,*a):raise OSError('disk unavailable')
  c=Conexao();c.porta=object();c.journal=Journal();c.comando=lambda *a:['ok']
  c.imprimir('G90\nG28\n');c.trab.join(2)
  q=c.situacao()
  self.assertEqual(q['linha'],2)
  self.assertEqual(q['checkpoint_confirmadas'],0)
  self.assertIn('disk unavailable',q['erro_diario'])
  self.assertFalse(q['imprimindo'])
 def test_checkpoint_recovers(self):
  class Journal:
   def __init__(self):self.calls=[]
   def start(self,*a):return 'job'
   def progress(self,job,n,status):
    self.calls.append((n,status))
    if len(self.calls)==1:raise OSError('temporary')
  c=Conexao();c.porta=object();c.journal=Journal();c.comando=lambda *a:['ok']
  c.imprimir('G90\n'*26);c.trab.join(2)
  self.assertEqual(c.journal.calls,[(25,'sending'),(26,'sent')])
  self.assertEqual(c.situacao()['checkpoint_confirmadas'],26)
  self.assertEqual(c.situacao()['erro_diario'],'')
 def test_pause_persists_before_confirmation(self):
  import threading
  from unittest.mock import patch
  class Journal:
   def __init__(self):self.calls=[]
   def start(self,*a):return 'job'
   def progress(self,job,n,status):self.calls.append((n,status))
  c=Conexao();c.porta=object();c.journal=Journal()
  entered=threading.Event();release=threading.Event()
  def command(*args):
   if not entered.is_set():
    entered.set();release.wait(2)
   return ['ok']
  c.comando=command
  c.imprimir('G90\nG28\n')
  try:
   self.assertTrue(entered.wait(1));c.pausar();release.set()
   end=time.monotonic()+2
   while not c.situacao().get('pausa_confirmada') and time.monotonic()<end:time.sleep(.01)
   self.assertTrue(c.situacao()['pausa_confirmada'])
   self.assertEqual(c.journal.calls,[(1,'sending')])
   self.assertEqual(c.situacao()['checkpoint_confirmadas'],1)
  finally:
   release.set();c.pausar(False);c.trab.join(3)
  self.assertEqual(c.journal.calls[-1],(2,'sent'))

class DiagnosticMetrics(unittest.TestCase):
 def test_retraction_vs_deposition(self):
  a=inspect_gcode('G90\nM83\nG1 X10 E-2\nG1 X20 E1\nG1 X30 E1\nG1 X40 E.5\n')
  self.assertEqual(a['depositos'],3)
  self.assertEqual(a['extrusao_comandada_mm'],2.5)
  self.assertEqual(a['extrusao_xy_descontada_retracao_mm'],.5)
  self.assertEqual(a['retracao_comandada_mm'],2)
  self.assertEqual(a['distancia_deposicao_xy_mm'],30)
  self.assertEqual(a['distancia_sem_deposicao_mm'],10)
 def test_homing_and_bounds(self):
  a=inspect_gcode('G90\nM83\nG1 X100 Y100\nG28 X Y\nG1 X10 Y20 Z.2 E1\n')
  self.assertEqual(a['limites_deposicao_mm'],[[0,0,0],[10,20,.2]])
  self.assertEqual(a['ultimo_z_deposicao_mm'],.2)
 def test_temperature_r_and_unknown(self):
  a=inspect_gcode('M109 R205\nM190 R60\nunknown\n')
  self.assertEqual(a['alvo_bico'],205)
  self.assertEqual(a['alvo_mesa'],60)
  self.assertEqual(a['linhas_nao_reconhecidas'],1)
 def test_diagnostic_recovery_and_retraction(self):
  g='G90\nM83\nG1 E-1\nG1 X10 E1\n'
  q=diagnose(g,{'linha':4,'erro_diario':'disco indisponível'},'sem_extrusao')
  sources=[x['origem'] for x in q['achados']]
  self.assertIn('arquivo / extrusão',sources)
  self.assertIn('recuperação',sources)
 def test_first_layer_profile(self):
  q=diagnose(G,{'linha':8},'bico_alto',{'altura_camada':1,'primeira_camada':.2})
  self.assertNotIn('arquivo / perfil',[x['origem'] for x in q['achados']])
