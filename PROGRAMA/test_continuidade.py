import unittest,tempfile
from continuidade_local import Continuity
class Tests(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.t=0;self.c=Continuity(self.tmp.name,lambda:self.t)
 def tearDown(self):self.tmp.cleanup()
 def save(self,rev=0,name='x'):return self.c.save(dict(schema=1,revision=rev,objetos=[dict(nome=name)]))
 def test_initial(self):self.assertEqual(self.c.auto()['revision'],0)
 def test_save(self):self.assertEqual(self.save()['revision'],1);self.assertEqual(self.c.auto()['objetos'][0]['nome'],'x')
 def test_duplicate(self):self.save();self.assertTrue(self.save(1)['unchanged']);self.assertEqual(self.c.auto()['revision'],1)
 def test_conflict(self):self.save();self.assertTrue(self.save(0,'y')['conflict']);self.assertEqual(self.c.auto()['objetos'][0]['nome'],'x')
 def test_previous(self):self.save();self.save(1,'y');self.assertEqual(self.c.previous()['objetos'][0]['nome'],'x')
 def test_restart(self):self.save();self.assertEqual(Continuity(self.tmp.name).auto()['revision'],1)
 def test_bad_schema(self):
  with self.assertRaises(ValueError):self.c.save(dict(schema=2,revision=0,objetos=[]))
 def test_nonfinite(self):
  with self.assertRaises(ValueError):self.c.save(dict(schema=1,revision=0,objetos=[float('inf')]))
 def test_pin(self):self.assertRegex(self.c.issue()['pin'],r'^\d{6}$')
 def test_exchange(self):
  token=self.c.exchange({'pin':self.c.issue()['pin']})['token'];self.assertEqual(self.c.status({'token':token})['scope'],'status:read')
 def test_single_use(self):
  pin=self.c.issue()['pin'];self.c.exchange({'pin':pin});
  with self.assertRaises(ValueError):self.c.exchange({'pin':pin})
 def test_expiry(self):
  pin=self.c.issue()['pin'];self.t=121
  with self.assertRaises(ValueError):self.c.exchange({'pin':pin})
 def test_attempts(self):
  pin=self.c.issue()['pin'];wrong='999999' if pin!='999999' else '000000'
  for _ in range(5):
   with self.assertRaises(ValueError):self.c.exchange({'pin':wrong})
  with self.assertRaises(ValueError):self.c.exchange({'pin':pin})
 def test_revoke(self):
  t=self.c.exchange({'pin':self.c.issue()['pin']})['token'];self.c.revoke()
  with self.assertRaises(ValueError):self.c.status({'token':t})
 def test_token_expiry(self):
  t=self.c.exchange({'pin':self.c.issue()['pin']})['token'];self.t=1801
  with self.assertRaises(ValueError):self.c.status({'token':t})
 def test_new_invalidates(self):
  t=self.c.exchange({'pin':self.c.issue()['pin']})['token'];self.c.issue()
  with self.assertRaises(ValueError):self.c.status({'token':t})
if __name__=='__main__':unittest.main(verbosity=2)
