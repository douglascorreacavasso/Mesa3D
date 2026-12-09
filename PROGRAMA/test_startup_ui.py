import unittest
from pathlib import Path
from startup import decide_ui, edge_args
class WindowsUI(unittest.TestCase):
    def run_path(self,explicit,native,consent):
        called=[]
        def n():called.append('native');return native
        def c():called.append('consent');return consent
        def f():called.append('edge');return 'edge-explicit'
        return decide_ui(explicit,n,c,f),called
    def test_native(self):self.assertEqual(self.run_path(False,True,False),('native',['native']))
    def test_native_failure_denied(self):self.assertEqual(self.run_path(False,False,False),('server-only',['native','consent']))
    def test_native_failure_approved(self):self.assertEqual(self.run_path(False,False,True),('edge-explicit',['native','consent','edge']))
    def test_explicit(self):self.assertEqual(self.run_path(True,True,False),('edge-explicit',['edge']))
    def test_edge_args(self):
        args=edge_args('edge.exe',Path('C:/Mesa 3D'))
        for a in ('--disable-extensions','--disable-sync','--no-first-run','--no-default-browser-check'):self.assertIn(a,args)
        self.assertIn('--app=http://127.0.0.1:8862/',args)
        self.assertTrue(any(a.startswith('--user-data-dir=') and 'desktop-profile' in a for a in args))
