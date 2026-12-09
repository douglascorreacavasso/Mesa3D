import unittest
from unittest.mock import patch
import sensores as s
class TestSensors(unittest.TestCase):
 def test_moon(self):
  d=s.normalize('Moonraker',{'result':{'status':{'extruder':{'temperature':201.5,'target':210},'temperature_sensor chamber':{'temperature':32},'filament_switch_sensor f':{'filament_detected':False,'enabled':True},'fan':{'speed':.5,'rpm':1000},'toolhead':{'position':[1,2,3,4],'homed_axes':'xyz'},'probe':{'last_query':False,'last_z_result':.1},'print_stats':{'state':'printing'}}}})
  self.assertEqual(d['estado'],'printing');self.assertEqual(len(d['sensores']),6);self.assertIs(d['sensores'][2]['valores']['filament_detected'],False)
 def test_octo(self):
  d=s.normalize('OctoPrint',{'temperature':{'tool0':{'actual':0,'target':0},'bed':{'actual':25}},'state':{'text':'Operational'}});self.assertEqual(d['sensores'][0]['valores']['atual_c'],0);self.assertEqual(d['estado'],'Operational')
 def test_prusa(self):
  d=s.normalize('PrusaLink',{'printer':{'temp_nozzle':200,'target_nozzle':205,'fan_print':1234,'axis_z':5,'state':'PRINTING'}});self.assertEqual(len(d['sensores']),3)
 def test_bad_values(self):
  d=s.normalize('OctoPrint',{'temperature':{'tool0':{'actual':float('nan'),'target':True}}});self.assertEqual(d['sensores'][0]['valores'],{})
 def test_missing(self):self.assertEqual(s.normalize('Moonraker',None),{'estado':None,'sensores':[]})
 def test_query_allowlist(self):
  with patch.object(s.f,'read',side_effect=[{'ok':True,'data':{'result':{'objects':['extruder','temperature_sensor chamber','gcode_macro evil','configfile','fan&evil']}}},{'ok':True,'data':{'result':{'status':{'extruder':{'temperature':200}}}}}]) as m:
   d=s.query({'proto':'Moonraker','endereco':'http://192.168.1.2','key':'secret'});self.assertTrue(d['ok']);self.assertEqual(d['inventario'],['extruder','temperature_sensor chamber']);self.assertNotIn('secret',str(d));self.assertNotIn('configfile',m.call_args.args[1]);self.assertIn('temperature_sensor+chamber',m.call_args.args[1]);self.assertTrue(d['somente_leitura'])
 def test_fallback(self):
  with patch.object(s.f,'read',side_effect=[TimeoutError,{'ok':True,'data':{'result':{'status':{'heater_bed':{'temperature':20}}}}}]):
   d=s.query({'proto':'Moonraker','endereco':'http://192.168.1.2'});self.assertTrue(d['ok']);self.assertTrue(d['parcial'])
 def test_failure(self):
  with patch.object(s.f,'read',side_effect=TimeoutError):self.assertFalse(s.query({'proto':'OctoPrint','endereco':'http://192.168.1.2'})['ok'])
 def test_block(self):
  for d in ({'proto':'Duet','endereco':'http://192.168.1.2'},{'proto':'OctoPrint','endereco':'http://8.8.8.8'},{'proto':'OctoPrint','endereco':'http://192.168.1.2','key':'bad\nkey'}):
   with self.assertRaises(ValueError):s.query(d)
 def test_cal(self):
  d=s.calibrate({'eixo':'X','nominal_mm':100,'medidas_mm':[98,98,98],'passos_atuais':80});self.assertAlmostEqual(d['passos_hipoteticos'],80*100/98);self.assertFalse(d['aplicado']);self.assertEqual(d['desvio_amostral_mm'],0)
 def test_cal_warnings(self):
  d=s.calibrate({'eixo':'E','nominal_mm':100,'medidas_mm':[80,90,95]});self.assertEqual(len(d['avisos']),4)
 def test_cal_invalid(self):
  for ms in ([0,1,1],[1,2],[1,2,float('inf')],[1,2,True]):
   with self.assertRaises(ValueError):s.calibrate({'eixo':'X','nominal_mm':100,'medidas_mm':ms})
if __name__=='__main__':unittest.main()
