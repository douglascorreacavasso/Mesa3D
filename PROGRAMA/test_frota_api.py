import unittest
from unittest.mock import patch
import frota_api as f
class Tests(unittest.TestCase):
 def test_ip(self):
  self.assertEqual(f.validate('http://192.168.1.10:7125').port,7125)
  for x in ['http://127.0.0.1','http://169.254.169.254','http://8.8.8.8','http://example.com','http://u:p@192.168.1.1','http://192.168.1.1/path']:
   with self.assertRaises(ValueError): f.validate(x)
 def test_probe(self):
  for p in f.ROUTES:
   with patch.object(f,'read',return_value={'ok':True,'data':{}}) as m:
    result=f.probe({'proto':p,'endereco':'http://192.168.1.2','key':'secret'})
    self.assertTrue(result['ok']);self.assertEqual(m.call_count,len(f.ROUTES[p]));self.assertNotIn('secret',str(result))
 def test_unsupported(self):
  with self.assertRaises(ValueError): f.probe({'proto':'Bambu LAN'})
 def test_failure(self):
  with patch.object(f,'read',side_effect=TimeoutError):
   self.assertFalse(f.probe({'proto':'Moonraker','endereco':'http://192.168.1.2'})['ok'])
if __name__=='__main__': unittest.main()
