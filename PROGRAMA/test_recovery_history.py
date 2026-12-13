import sqlite3
from contextlib import closing
import tempfile
import unittest
from pathlib import Path
from printer_setup import PrintJournal


class RecoveryHistoryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path=Path(self.tmp.name)/'history.sqlite'
        self.j=PrintJournal(self.path)

    def add(self,name,status='sending',printer=None,text='G90\nG1 X10\n'):
        ident=self.j.start(text,name,printer or {'porta':'COM7','modelo':'Impressora Ágil'},2)
        self.j.progress(ident,1,status)
        return ident

    def ids(self,**kw):
        return [j['id'] for j in self.j.history(**kw)['trabalhos']]

    def test_empty(self):
        self.assertEqual(self.j.history()['trabalhos'],[])
        self.assertIsNone(self.j.latest()['checkpoint'])
        self.assertEqual(self.j.storage()['trabalhos'],0)

    def test_statuses(self):
        a=self.add('A','interrupted');b=self.add('B','sent');c=self.add('C')
        self.assertEqual(set(self.ids(status='unfinished')),{a,c})
        self.assertEqual(self.ids(status='sent'),[b])
        self.assertEqual(self.ids(status='interrupted'),[a])

    def test_search_unicode_metadata(self):
        a=self.add('ESTÁTUA de teste');self.add('Outra',printer={'porta':'COM8'})
        self.assertEqual(self.ids(query='estátua'),[a])
        self.assertEqual(self.ids(query='  ÁGIL '),[a])
        self.assertEqual(self.ids(query='com7'),[a])

    def test_search_hash_and_id(self):
        a=self.add('A');q=self.j.detail(a)['checkpoint']
        self.assertEqual(self.ids(query=q['sha256']),[a])
        self.assertEqual(self.ids(query=a),[a])

    def test_literal_search(self):
        a=self.add('Peça 100%_');self.add('Peça 100XY')
        self.assertEqual(self.ids(query='%_'),[a])
        self.assertEqual(self.ids(query="' OR 1=1 --"),[])

    def test_pagination_equal_timestamp(self):
        ids=[self.add(str(i)) for i in range(7)]
        with self.j.db() as db:db.execute('UPDATE jobs SET created=123')
        cursor=None;found=[]
        while True:
            q=self.j.history(limit=3,cursor=cursor)
            found.extend(x['id'] for x in q['trabalhos']);cursor=q['proximo']
            if cursor is None:break
        self.assertEqual(found,sorted(ids,reverse=True))

    def test_new_job_does_not_duplicate_previous_page(self):
        for i in range(5):self.add(str(i))
        first=self.j.history(limit=2);new=self.add('Novo')
        later=self.j.history(limit=3,cursor=first['proximo'])
        a={x['id'] for x in first['trabalhos']};b={x['id'] for x in later['trabalhos']}
        self.assertFalse(a&b);self.assertNotIn(new,b);self.assertEqual(len(a|b),5)

    def test_old_job_original(self):
        a=self.add('Antigo',text='G90\n; peça antiga');b=self.add('Novo')
        self.assertEqual(self.j.latest()['checkpoint']['id'],b)
        self.assertEqual(self.j.original(a)['gcode'],'G90\n; peça antiga')
        q=self.j.verify(a)
        self.assertTrue(q['integridade_original']);self.assertFalse(q['retomada_autorizada'])
        self.assertEqual(q['bytes_utf8'],len('G90\n; peça antiga'.encode()))

    def test_corrupt_original(self):
        a=self.add('A')
        with self.j.db() as db:db.execute('UPDATE jobs SET gcode=? WHERE id=?',('G91',a))
        with self.assertRaises(ValueError):self.j.verify(a)
        self.assertEqual(self.ids(),[a])

    def test_bad_metadata_keeps_history(self):
        a=self.add('A')
        with self.j.db() as db:db.execute('UPDATE jobs SET printer=? WHERE id=?',('{broken',a))
        q=self.j.detail(a)['checkpoint']
        self.assertFalse(q['metadados_validos']);self.assertEqual(q['impressora'],{})
        self.assertFalse(self.j.verify(a)['metadados_validos'])
        self.assertEqual(self.ids(),[a])

    def test_invalid_inputs(self):
        for kw in ({'limit':True},{'limit':51},{'query':'x'*121},{'status':'bad'},{'cursor':{}},{'cursor':{'created':float('nan'),'id':'a'*32}}):
            with self.subTest(kw=kw),self.assertRaises(ValueError):self.j.history(**kw)
        for ident in ('../x','a'*32):
            with self.assertRaises(ValueError):self.j.detail(ident)

    def test_storage_without_deletion(self):
        a=self.add('A','sent');self.add('B','interrupted')
        q=self.j.storage()
        self.assertEqual(q['trabalhos'],2);self.assertEqual(q['por_estado'],{'sent':1,'interrupted':1})
        self.assertEqual(q['bytes_total'],sum(q['bytes_arquivos'].values()))
        self.assertGreater(q['bytes_total'],0);self.assertFalse(q['exclusao_automatica'])
        self.assertEqual(self.j.detail(a)['checkpoint']['estado'],'sent')

    def test_migration_existing_schema(self):
        old=Path(self.tmp.name)/'old.sqlite'
        with closing(sqlite3.connect(old)) as db, db:
            db.execute('CREATE TABLE jobs(id TEXT PRIMARY KEY, created REAL, updated REAL, name TEXT, printer TEXT, sha256 TEXT, gcode TEXT, total INTEGER, acked INTEGER, status TEXT)')
            db.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?,?)',('a'*32,1,2,'Legado','{}','b'*64,'G90',1,1,'sent'))
        j=PrintJournal(old)
        self.assertEqual(j.latest()['checkpoint']['nome'],'Legado')
        self.assertEqual(j.storage()['trabalhos'],1)
        with j.db() as db:self.assertEqual(len([x for x in db.execute('PRAGMA index_list(jobs)') if x[1].startswith('recovery_')]),2)

    def test_reopen_and_preserve(self):
        a=self.add('A');b=self.add('B','sent')
        j=PrintJournal(self.path)
        self.assertEqual({q['id'] for q in j.history()['trabalhos']},{a,b})
        self.assertFalse(j.detail(a)['checkpoint']['posicao_fisica_confirmada'])


if __name__=='__main__':unittest.main()
