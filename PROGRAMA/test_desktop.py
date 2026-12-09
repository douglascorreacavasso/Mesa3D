import unittest
from pathlib import Path
from desktop_windows import valid_state, profile_path, VERSION
class DesktopContract(unittest.TestCase):
    def test_expected_state(self): self.assertTrue(valid_state({'versao':VERSION,'scan3d':False}))
    def test_old_version(self): self.assertFalse(valid_state({'versao':'3.2B','scan3d':True}))
    def test_wrong_service(self): self.assertFalse(valid_state({'versao':VERSION}))
    def test_bad_response(self):
        for x in (None, [], 'x', 3): self.assertFalse(valid_state(x))
    def test_profile_separate(self): self.assertEqual(profile_path('/tmp/data'),Path('/tmp/data/webview2-profile'))
