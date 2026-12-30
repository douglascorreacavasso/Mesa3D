"""Cross-platform contracts for native desktop startup, no actual hardware."""
import unittest
from pathlib import Path
from native_chrome import fit_window, MIN_WINDOW, DEFAULT_WINDOW, MODE_BUTTONS, title_strip_width, mode_bridge_script
from startup import windows_gui_python, unattended

class NativeChromeContracts(unittest.TestCase):
    def test_default_fits_desktop(self):
        self.assertEqual(fit_window(1920, 1040, 1), (MIN_WINDOW, DEFAULT_WINDOW))
    def test_physical_size_never_exceeds_work_area(self):
        minimum, initial = fit_window(1366, 728, 1)
        self.assertEqual(minimum, MIN_WINDOW)
        self.assertEqual(initial, (1366, 728))
    def test_high_dpi_minimum(self):
        self.assertEqual(fit_window(2560, 1360, 1.25), ((1475,875), (1750,1125)))
    def test_tiny_monitor_has_bounded_size(self):
        self.assertEqual(fit_window(800, 550, 1.5), ((800,550),(800,550)))
    def test_invalid_geometry_fails(self):
        for values in ((0, 500, 1), (100, -1, 1), (100, 500, 0)):
            with self.assertRaises(ValueError):
                fit_window(*values)
    def test_gui_interpreter_never_console(self):
        path = Path('app-env')/'Scripts'/'python.exe'
        expected = path.with_name('pythonw.exe')
        self.assertEqual(windows_gui_python(path, lambda p:p == expected), str(expected))
        self.assertEqual(windows_gui_python(expected, lambda p:p == expected), str(expected))
    def test_absent_gui_interpreter_fails_instead_of_console(self):
        with self.assertRaises(RuntimeError):
            windows_gui_python('python.exe', lambda p:False)

    def test_cli_errors_never_open_interactive_dialogs(self):
        for mode in ('--check', '--no-ui', '--smoke-native'):
            self.assertTrue(unattended([mode]))
        self.assertFalse(unattended([]))
        self.assertFalse(unattended(['--browser']))

    def test_native_modes_fit_next_to_window_controls(self):
        self.assertEqual([x[0] for x in MODE_BUTTONS], ['simples','avancado','especialista'])
        for scale in (1,1.25,1.5,2):
            self.assertLess(title_strip_width(scale), round(MIN_WINDOW[0]*scale))
    def test_native_mode_bridge_validated_and_no_physical_actions(self):
        js=mode_bridge_script('avancado')
        self.assertIn("location.origin!=='http://127.0.0.1:8862'",js)
        self.assertIn("control.click()",js)
        self.assertIn("data-native-modes",mode_bridge_script(release=True))
        with self.assertRaises(ValueError):mode_bridge_script('unknown')
