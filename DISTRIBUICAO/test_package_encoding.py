"""Regression coverage for Windows PowerShell script encoding in installers."""
import unittest
from build import D, powershell_bytes

BOM=b'\xef\xbb\xbf'


class EncodingTests(unittest.TestCase):
    def test_zero_one_or_multiple_boms(self):
        raw='param()\n# Instalação'.encode('utf-8')
        for count in (0,1,2,3):
            self.assertEqual(powershell_bytes(BOM*count+raw),BOM+raw)

    def test_invalid_input(self):
        for raw in (b'',BOM,b'\xff',b'param()\x00'):
            with self.assertRaises(ValueError):powershell_bytes(raw)

    def test_real_script_header(self):
        raw=(D/'install.ps1').read_bytes()
        self.assertEqual(raw,powershell_bytes(raw))
        self.assertTrue(raw.startswith(BOM+b'param('))
        self.assertNotIn(BOM+BOM,raw[:6])


if __name__=='__main__':unittest.main()
