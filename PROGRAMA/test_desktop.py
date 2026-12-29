import unittest
import sys
from unittest.mock import patch, MagicMock
from types import SimpleNamespace
from pathlib import Path
from desktop_windows import valid_state, profile_path, runtime_available, VERSION
class DesktopContract(unittest.TestCase):
    def test_expected_state(self): self.assertTrue(valid_state({'versao':VERSION,'scan3d':False}))
    def test_old_version(self): self.assertFalse(valid_state({'versao':'3.2B','scan3d':True}))
    def test_wrong_service(self): self.assertFalse(valid_state({'versao':VERSION}))
    def test_bad_response(self):
        for x in (None, [], 'x', 3): self.assertFalse(valid_state(x))
    def test_profile_separate(self): self.assertEqual(profile_path('/tmp/data'),Path('/tmp/data/webview2-profile'))

    def test_registry_uses_real_windows_constants(self):
        reg = SimpleNamespace(HKEY_CURRENT_USER=1, HKEY_LOCAL_MACHINE=2,
                              KEY_WOW64_32KEY=512, KEY_WOW64_64KEY=256, KEY_READ=131097,
                              OpenKey=MagicMock(), QueryValueEx=MagicMock(return_value=('159.0.0.0', 1)))
        with patch.object(sys, 'platform', 'win32'), patch.dict(sys.modules, {'winreg': reg}):
            self.assertTrue(runtime_available())
        reg.OpenKey.assert_called_once()
        self.assertEqual(reg.OpenKey.call_args.args[0], reg.HKEY_CURRENT_USER)

    def test_registry_missing_runtime_is_false(self):
        reg = SimpleNamespace(HKEY_CURRENT_USER=1, HKEY_LOCAL_MACHINE=2,
                              KEY_WOW64_32KEY=512, KEY_WOW64_64KEY=256, KEY_READ=131097,
                              OpenKey=MagicMock(side_effect=FileNotFoundError()), QueryValueEx=MagicMock())
        with patch.object(sys, 'platform', 'win32'), patch.dict(sys.modules, {'winreg': reg}):
            self.assertFalse(runtime_available())
        self.assertEqual(reg.OpenKey.call_count, 6)
