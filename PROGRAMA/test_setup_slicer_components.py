import tempfile
from pathlib import Path
import unittest
from setup_slicer_components import ENGINES, MARKER, TOKEN, commit_pair, require_stage, fetch

class SetupCandidateTests(unittest.TestCase):
    def prepare(self,root):
        dest=root/"dest";dest.mkdir();src=root/"src";src.mkdir()
        prepared={}
        for engine,name in ENGINES.items():
            original=dest/name;original.mkdir();(original/"payload").write_text("original "+engine)
            candidate=src/name;candidate.mkdir();(candidate/"payload").write_text("candidate "+engine);prepared[engine]=candidate
        return dest,prepared
    @staticmethod
    def check(p,engine):
        if not (p/"payload").read_text().endswith(engine):raise ValueError("bad candidate")
        return {"verified":True}
    def test_transaction_rollback_second_failure(self):
        with tempfile.TemporaryDirectory() as td:
            d,p=self.prepare(Path(td))
            def fail(step,engine):
                if step=="installed" and engine=="OrcaSlicer":raise RuntimeError("simulated failure")
            with self.assertRaises(RuntimeError):commit_pair(d,p,self.check,hook=fail)
            self.assertEqual(sorted(x.name for x in d.iterdir()),sorted(ENGINES.values()))
            for engine,name in ENGINES.items():self.assertEqual((d/name/"payload").read_text(),"original "+engine)
    def test_verify_before_swap(self):
        with tempfile.TemporaryDirectory() as td:
            d,p=self.prepare(Path(td));(p["CuraEngine"]/"payload").write_text("wrong")
            with self.assertRaises(ValueError):commit_pair(d,p,self.check)
            for engine,name in ENGINES.items():self.assertEqual((d/name/"payload").read_text(),"original "+engine)
    def test_success_replaces_pair(self):
        with tempfile.TemporaryDirectory() as td:
            d,p=self.prepare(Path(td));commit_pair(d,p,self.check)
            for engine,name in ENGINES.items():self.assertEqual((d/name/"payload").read_text(),"candidate "+engine)
    def test_stage_marker(self):
        with tempfile.TemporaryDirectory() as td:
            d=Path(td)
            with self.assertRaises(ValueError):require_stage(d)
            (d/MARKER).write_text(TOKEN,encoding="utf-8")
            self.assertEqual(require_stage(d),(d/"motores_embutidos").resolve())
    def test_invalid_cache_untouched(self):
        with tempfile.TemporaryDirectory() as td:
            target=Path(td)/"a";target.write_bytes(b"untouched")
            with self.assertRaises(ValueError):fetch("https://github.com/test/test",target,"0"*64)
            self.assertEqual(target.read_bytes(),b"untouched")

if __name__=="__main__":unittest.main()
