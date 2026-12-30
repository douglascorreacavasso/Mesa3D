import hashlib
from pathlib import Path
import tempfile
import unittest
from cura_lab import checked, cube_fixture, FIXTURE_HASH, defaults

class CuraLabTest(unittest.TestCase):
    def test_fixture_is_exact(self):
        self.assertEqual(hashlib.sha256(cube_fixture()).hexdigest(), FIXTURE_HASH)
        self.assertEqual(len(cube_fixture()),684)

    def test_defaults_do_not_evaluate_formula(self):
        d={"a":{"default_value":3,"value":"1/0","children":{"b":{"default_value":0,"value":"a+1"}}}}
        self.assertEqual(defaults(d),{"a":3,"b":0})

    def test_hash_gate(self):
        with tempfile.TemporaryDirectory() as work:
            root=Path(work)
            p=root/"good";p.write_bytes(b"abc")
            sha=hashlib.sha256(b"abc").hexdigest()
            self.assertEqual(checked(root,"good",sha),p.resolve())
            p.write_bytes(b"other")
            with self.assertRaises(ValueError):checked(root,"good",sha)
            with self.assertRaises(ValueError):checked(root,"missing",sha)

    def test_outside_rejected_even_with_valid_hash(self):
        with tempfile.TemporaryDirectory() as work:
            outer=Path(work);root=outer/"inside";root.mkdir()
            (outer/"outside").write_bytes(b"abc")
            with self.assertRaises(ValueError):
                checked(root,"../outside",hashlib.sha256(b"abc").hexdigest())

if __name__=="__main__":unittest.main()
