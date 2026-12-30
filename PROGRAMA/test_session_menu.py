"""Session checkpoint metadata is read-only and never exposes saved geometry."""
import json
import tempfile
import unittest
from pathlib import Path
from gerencia import Manager
from continuidade_local import Continuity

class CheckpointMetadata(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.root=Path(self.temp.name)
        self.manager=Manager(self.root,self.root)
        self.cont=Continuity(self.root)
    def tearDown(self):
        self.temp.cleanup()
    def test_empty_no_files_created(self):
        self.assertEqual(self.manager.checkpoints(),{'manual':{'available':False},'manualPrevious':{'available':False}})
        self.assertEqual(self.cont.checkpoints(),{'automatic':{'available':False},'automaticPrevious':{'available':False}})
        self.assertEqual(list(self.root.iterdir()),[])
    def test_actual_manual_prior_and_auto_prior_unchanged(self):
        self.manager.save({'schema':1,'objetos':[{'fixture':'geometry'}]})
        self.manager.save({'schema':1,'objetos':[]})
        self.cont.save({'schema':1,'revision':0,'objetos':[{'fixture':'geometry'}]})
        self.cont.save({'schema':1,'revision':1,'objetos':[]})
        before={p.name:p.read_bytes() for p in self.root.iterdir()}
        status={**self.manager.checkpoints(),**self.cont.checkpoints()}
        self.assertTrue(all(x['available'] for x in status.values()))
        self.assertEqual([status[x]['objects'] for x in ('manual','manualPrevious','automatic','automaticPrevious')],[0,1,0,1])
        self.assertEqual(status['automatic']['revision'],2)
        self.assertEqual(status['automaticPrevious']['revision'],1)
        self.assertNotIn('fixture',json.dumps(status))
        self.assertNotIn('geometry',json.dumps(status))
        self.assertEqual({p.name:p.read_bytes() for p in self.root.iterdir()},before)
    def test_corrupt_and_missing_separated(self):
        (self.root/'session.json').write_text('not json',encoding='utf8')
        (self.root/'auto.json').write_text('{"schema":1,"objetos":[],"revision":0,"salvo":1}',encoding='utf8')
        self.assertEqual(self.manager.checkpoints()['manual'],{'available':False,'error':True})
        self.assertEqual(self.cont.checkpoints()['automatic'],{'available':False,'error':True})
        self.assertEqual(self.manager.checkpoints()['manualPrevious'],{'available':False})
        self.assertEqual(self.cont.checkpoints()['automaticPrevious'],{'available':False})
    def test_revision_conflict_still_no_overwrite(self):
        self.cont.save({'schema':1,'revision':0,'objetos':[{'fixture':1}]})
        before=(self.root/'auto.json').read_bytes()
        self.assertFalse(self.cont.save({'schema':1,'revision':0,'objetos':[]})['ok'])
        self.assertEqual((self.root/'auto.json').read_bytes(),before)
        self.assertEqual(self.cont.checkpoints()['automatic']['revision'],1)
if __name__=='__main__':unittest.main()
