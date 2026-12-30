import hashlib
from pathlib import Path
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor

from export_gcode import export_gcode, downloads_folder, SIM_MARK

TEXT = "; teste UTF-8: moldura\r\nG90\r\n; apenas arquivo de teste\n"
SHA = hashlib.sha256(TEXT.encode("utf-8")).hexdigest()


def req(name="moldura.gcode", text=TEXT):
    return {"nome": name, "texto_gcode": text,
            "sha256": hashlib.sha256(text.encode("utf-8")).hexdigest()}


class ExportTests(unittest.TestCase):
    def test_exact_bytes_and_collision(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            first = export_gcode(req(), root)
            (root / "moldura (1).gcode").write_bytes(b"old")
            second = export_gcode(req(), root)
            self.assertEqual(first["sha256"], SHA)
            self.assertEqual(first["bytes"], len(TEXT.encode("utf-8")))
            self.assertEqual(Path(first["caminho"]).read_bytes(), TEXT.encode("utf-8"))
            self.assertEqual(second["nome"], "moldura (2).gcode")
            self.assertEqual((root / "moldura (1).gcode").read_bytes(), b"old")
    def test_concurrent(self):
        with tempfile.TemporaryDirectory() as temp:
            with ThreadPoolExecutor(max_workers=4) as pool:
                results = list(pool.map(lambda _: export_gcode(req(), Path(temp)), range(6)))
            self.assertEqual(len({r["caminho"] for r in results}), 6)
            self.assertTrue(all(r["sha256"] == SHA for r in results))
    def test_rejects(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            for name in ("../foo", "C:\\foo", "CON.gcode", "NUL.txt.gcode", "a\x00"):
                with self.subTest(name=name), self.assertRaises(ValueError):
                    export_gcode(req(name), root)
            for text in ("", "x\x00", SIM_MARK + "\nG90"):
                with self.subTest(text=text), self.assertRaises(ValueError):
                    export_gcode(req(text=text), root)
            bad = req(); bad["sha256"] = "0" * 64
            with self.assertRaises(ValueError): export_gcode(bad, root)
            self.assertEqual(list(root.iterdir()), [])
    def test_missing_folder(self):
        with tempfile.TemporaryDirectory() as temp:
            with self.assertRaises(OSError):
                export_gcode(req(), Path(temp) / "missing")
    def test_downloads_resolution(self):
        self.assertTrue(downloads_folder().is_absolute())


if __name__ == "__main__":
    unittest.main()
