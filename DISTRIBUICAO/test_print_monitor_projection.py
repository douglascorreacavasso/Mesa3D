"""Projection tests: only in-memory fabricated journal and state, no printer or serial."""
import copy
import hashlib
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"PROGRAMA"))
import print_monitor_projection as P
import print_profile_identity as I

TEXT="; fixture\nG28\nG90\nM82\nG92 E0\nG0 X10 Y10 Z0.3 F1200\nG1 X20 E1\nM73 P25\nG1 Y20 E2\nG91\nM83\nG1 X-10 E1\nG0 Z1\nM84\n"
NORMAL=TEXT.replace("M73 P25","")
def dig(x):return hashlib.sha256(x.encode()).hexdigest()
def total(x):return sum(bool(l.split(";",1)[0].strip()) for l in x.splitlines())
class Journal:
 def __init__(self,text=NORMAL):
  self.text=text;self.calls=[]
  self.cp={"id":"a"*32,"nome":"fixture.gcode","sha256":dig(text),"total":total(text),"confirmadas":3,"criado":1000.1,"metadados_validos":True,"impressora":{"porta":"COM7"}}
 def latest(self):self.calls.append("latest");return {"checkpoint":copy.deepcopy(self.cp)}
 def original(self,ident):
  self.calls.append(("original",ident));return {"gcode":self.text,"sha256":dig(self.text),"nome":self.cp["nome"]}
class Conn:
 def __init__(self):
  self.job_text=TEXT;self.journal=Journal();self.state={"inicio":1000.,"arquivo":"fixture.gcode","total":total(NORMAL),"linha":6,"conectado":True,"imprimindo":True,"info":{"porta":"COM7"},"sha256_usb":dig(NORMAL),"compatibilidade_usb":{"sha256_origem":dig(TEXT),"sha256_normalizado":dig(NORMAL)}}
 def situacao(self):return copy.deepcopy(self.state)
class Test(unittest.TestCase):
 def test_current_normalized_and_index(self):
  c=Conn();r=P.current_projection(c);self.assertTrue(r["available"],r)
  self.assertEqual(r["source_sha256"],dig(NORMAL))
  self.assertFalse(r["physical_position_confirmed"]);self.assertNotIn("gcode",r)
  self.assertEqual(r["ack_at_read"],6)
  self.assertEqual([a[0] for a in r["segments"]],[1,5,6,7,10,11,12])
  self.assertEqual(r["segments"][2][4:8],[20,10,.3,1])
  self.assertEqual(r["segments"][4][4:8],[10,20,.3,1])
  self.assertEqual(r["segments"][-1][7],3)
 def test_stale(self):
  for key,value in [("nome","different"),("total",1),("sha256","0"*64),("criado",1),("confirmadas",9)]:
   c=Conn();c.journal.cp[key]=value
   self.assertFalse(P.current_projection(c)["available"],key)
 def test_wrong_port_and_disconnected(self):
  c=Conn();c.journal.cp["impressora"]["porta"]="COM8";self.assertFalse(P.current_projection(c)["available"])
  c=Conn();c.state["conectado"]=False;self.assertFalse(P.current_projection(c)["available"]);self.assertFalse(c.journal.calls)
 def test_malformed(self):
  for text in ["G1 X2\n","G28\nG2 X1\n","G28 X\n","G28\nG1 Q4\n","G28\nG1 X999999\n"]:
   with self.assertRaises(ValueError):P.project(text,total(text))
  with self.assertRaises(ValueError):P.project(NORMAL,99)
 def test_current_source_tampered(self):
  c=Conn();c.journal.text += "G1 X5\n";self.assertFalse(P.current_projection(c)["available"])
 def test_job_changed_after_read(self):
  c=Conn();old=c.journal.original
  def replace(ident):
   r=old(ident);c.state["inicio"]+=1;return r
  c.journal.original=replace;self.assertFalse(P.current_projection(c)["available"])
 def test_sampled_and_ordinal(self):
  text="G28\n"+"\n".join(f"G1 X{i}" for i in range(1,51))+"\nM84\n"
  with patch.object(P,"MAX_SEGMENTS",10):
   r=P.project(text,total(text));self.assertTrue(r["sampled"]);self.assertEqual(r["segments"][-1][0],52);self.assertEqual(r["segments"][-1][7],3)
 def test_legacy_completed(self):
  c=Conn();c.job_text=NORMAL;c.state.pop("sha256_usb");c.state.pop("compatibilidade_usb");c.state["imprimindo"]=False;c.state["linha"]=total(NORMAL)
  self.assertTrue(P.current_projection(c)["available"])
 def test_expected_identity(self):
  info={"porta":"COM3","baud":250000,"firmware":"Marlin","m115_ack":True,"firmware_conflito":False,"instancia_usb_sha256":"a"*64,"firmware_declarado":"Marlin 2.0","modelo":"BLU-3","mesa_configurada":[235,235,280],"conexao_confirmada_em":1000.}
  expected={"porta":"COM3","baud":250000,"instancia_usb_sha256":"a"*64,"firmware_declarado":"Marlin 2.0","modelo":"BLU-3","mesa":[235,235,280],"conexao_confirmada_em":1000.,"perfil":"BLU-3","units":"mm","cartesiano":True}
  ports=[{"porta":"COM3","instancia_usb_sha256":"a"*64}]
  self.assertTrue(I.assert_expected(info,expected,ports))
  for k,v in [("porta","COM4"),("baud",115200),("mesa",[220,220,250]),("conexao_confirmada_em",1001.),("instancia_usb_sha256","b"*64),("cartesiano",False),("units","inch")]:
   with self.assertRaises(ValueError):I.assert_expected(info,{**expected,k:v},ports)
  with self.assertRaises(ValueError):I.assert_expected(info,expected,[{"porta":"COM3","instancia_usb_sha256":"b"*64}])
  with self.assertRaises(ValueError):I.assert_expected(info,expected,[])
 def test_projection_cancels_on_reconnect(self):
  c=Conn();c.state["info"]["conexao_confirmada_em"]=1001.;self.assertFalse(P.current_projection(c)["available"])
 def test_native_ready_bound_gate(self):
  state={"conectado":True,"imprimindo":False,"pausado":False,"pausa_confirmada":False,"linha":10,"total":10,"fase_usb":"controlador_concluiu"}
  self.assertTrue(I.assert_ready(state))
  for other in [{"linha":11},{"linha":9},{"fase_usb":"erro"},{"fase_usb":"cancelado","cancelamento_termico":{"confirmado":False}},{"fase_usb":"cancelado","cancelamento_termico":{"confirmado":True},"erro_stream_serial":"incerto"},{"fase_usb":"cancelado","cancelamento_termico":{"confirmado":True},"erro_envio":"fixture_fault"},{"stream_sincronizado":False},{"fase_usb":"desconhecido"},{"pausado":True}]:
   with self.assertRaises(ValueError):I.assert_ready({**state,**other})
  with self.assertRaises(ValueError):I.assert_ready(state,True)
  self.assertTrue(I.assert_ready({**state,"fase_usb":"cancelado","cancelamento_termico":{"confirmado":True},"linha":3}))
if __name__=="__main__":unittest.main()


