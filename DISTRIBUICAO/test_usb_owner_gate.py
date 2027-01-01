"""Read-only ownership diagnostic preserves the previous fail-closed guard."""
import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'PROGRAMA'))
from octoprint_integrado import Controller
class Fake:
 def __init__(self,k='fixture',state='offline',fail=False):self.k=k;self.state=state;self.fail=fail;self.reads=0
 def key(self):return self.k
 def get(self,name):
  assert name=='connection';self.reads+=1
  if self.fail:raise ConnectionError('offline')
  return {'current':{'state':self.state}}
class Test(unittest.TestCase):
 def test_cases(self):
  for key,state,fail,mode,blocked,expected in [('', '', False,False,False,'not_configured'),('k','offline',False,False,False,'released'),('k','connected',False,False,True,'not_released'),('k','',True,False,True,'unavailable'),('k','offline',False,True,True,'octoprint_mode'),('k','',False,False,True,'not_released')]:
   with self.subTest(expected=expected),tempfile.TemporaryDirectory() as tmp:
    transport=Fake(key,state,fail);c=Controller(tmp,lambda:{'conectado':False},transport=transport,spawn=False);c.data['mode']=mode
    q=c.usb_gate();self.assertEqual((q['blocked'],q['state']),(blocked,expected));self.assertEqual(c.block_usb(),blocked)
    if expected=='unavailable':self.assertIn('Nenhum proprietário remoto foi comprovado',q['reason'])
if __name__=='__main__':unittest.main()
