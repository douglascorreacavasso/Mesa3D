import tempfile
import unittest
from pathlib import Path
from printer_setup import PrintJournal
from recovery_archive import export_archive, import_archive, package

class ArchiveTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.a=PrintJournal(Path(self.tmp.name)/"a.sqlite")
        self.b=PrintJournal(Path(self.tmp.name)/"b.sqlite")
    def add(self,journal,name="Estátua"):
        return journal.start("G90\n; peça\n",name,{"porta":"COM7"},2)
    def test_roundtrip(self):
        ident=self.add(self.a)
        self.a.progress(ident,1,"interrupted")
        q=import_archive(self.b,export_archive(self.a))
        self.assertEqual(q["importados"],1)
        self.assertEqual(self.a.detail(ident),self.b.detail(ident))
        self.assertEqual(self.a.original(ident),self.b.original(ident))
    def test_single(self):
        ident=self.add(self.a);self.add(self.a)
        self.assertEqual(len(export_archive(self.a,ident)["jobs"]),1)
    def test_idempotent(self):
        self.add(self.a);p=export_archive(self.a)
        import_archive(self.b,p)
        self.assertEqual(import_archive(self.b,p)["identicos"],1)
    def test_preserve_existing(self):
        ident=self.add(self.b);self.add(self.a)
        import_archive(self.b,export_archive(self.a))
        self.assertEqual(self.b.storage()["trabalhos"],2)
        self.assertEqual(self.b.detail(ident)["checkpoint"]["id"],ident)
    def test_conflict_rollback(self):
        ident=self.add(self.a);p=export_archive(self.a)
        import_archive(self.b,p)
        self.b.progress(ident,1,"sent")
        self.add(self.a,"another")
        rows=export_archive(self.a)["jobs"]
        rows.sort(key=lambda row:row["id"]==ident)
        with self.assertRaises(ValueError):import_archive(self.b,package(rows))
        self.assertEqual(self.b.storage()["trabalhos"],1)
    def test_corrupt_gcode(self):
        self.add(self.a);p=export_archive(self.a);p["jobs"][0]["gcode"]="G91"
        with self.assertRaises(ValueError):import_archive(self.b,p)
        self.assertEqual(self.b.storage()["trabalhos"],0)
    def test_corrupt_manifest(self):
        self.add(self.a);p=export_archive(self.a);p["jobs"][0]["name"]="modified"
        with self.assertRaises(ValueError):import_archive(self.b,p)
    def test_duplicate(self):
        self.add(self.a);rows=export_archive(self.a)["jobs"]
        with self.assertRaises(ValueError):package(rows+rows)
    def test_invalid_metadata(self):
        self.add(self.a);rows=export_archive(self.a)["jobs"];rows[0]["printer"]="[]"
        with self.assertRaises(ValueError):package(rows)
    def test_invalid_progress(self):
        self.add(self.a);rows=export_archive(self.a)["jobs"];rows[0]["acked"]=3
        with self.assertRaises(ValueError):package(rows)
    def test_empty(self):
        self.assertEqual(import_archive(self.b,export_archive(self.a))["importados"],0)
    def test_missing(self):
        with self.assertRaises(ValueError):export_archive(self.a,"a"*32)
    def test_bad_format(self):
        with self.assertRaises(ValueError):import_archive(self.b,{"format":"bad","jobs":[],"sha256":"x"})
    def test_corrupt_source(self):
        ident=self.add(self.a)
        with self.a.db() as db:db.execute("UPDATE jobs SET gcode='bad' WHERE id=?",(ident,))
        with self.assertRaises(ValueError):export_archive(self.a)
    def test_browser_date_roundtrip(self):
        self.add(self.a)
        with self.a.db() as db:db.execute("UPDATE jobs SET created=1,updated=2")
        p=export_archive(self.a)
        p["jobs"][0]["created"]=1
        p["jobs"][0]["updated"]=2
        self.assertEqual(import_archive(self.b,p)["importados"],1)
    def test_nonfinite_metadata(self):
        self.add(self.a)
        rows=export_archive(self.a)["jobs"];rows[0]["printer"]='{"value":NaN}'
        with self.assertRaises(ValueError):package(rows)
    def test_limit_rejected(self):
        from unittest.mock import patch
        self.add(self.a)
        with patch("recovery_archive.MAX_BYTES",20):
            with self.assertRaises(ValueError):export_archive(self.a)
        self.assertEqual(self.a.storage()["trabalhos"],1)
if __name__=="__main__":unittest.main()
