import unittest,tempfile,concurrent.futures
from conhecimento import Knowledge,SCHEMA
class KnowledgeTest(unittest.TestCase):
 def setUp(self):self.t=tempfile.TemporaryDirectory();self.k=Knowledge(self.t.name)
 def tearDown(self):self.t.cleanup()
 def case(self,**kw):return dict(dict(sintoma='aderencia',hipotese='mesa_suja',evidencias=['superficie_suja'],impressora='BLU-3',material='PLA',observacao='Não aderiu',correcao='Limpeza',observado='Aderiu',resultado='melhorou'),**kw)
 def test_empty(self):self.assertEqual(self.k.summary()['episodios'],0)
 def test_catalog(self):self.assertEqual(len(self.k.catalog()['symptoms']),5)
 def test_ranking(self):self.assertEqual(self.k.diagnose(self.case())['hipoteses'][0]['id'],'mesa_suja')
 def test_no_evidence(self):self.assertTrue(all(x['pontuacao']==0 for x in self.k.diagnose(self.case(evidencias=[]))['hipoteses']))
 def test_dup_evidence(self):self.assertEqual(self.k.diagnose(self.case(evidencias=['superficie_suja']*2))['hipoteses'][0]['pontuacao'],1)
 def test_invalid_evidence(self):
  with self.assertRaises(ValueError):self.k.diagnose(self.case(evidencias=[{}]))
 def test_invalid_symptom(self):
  with self.assertRaises(ValueError):self.k.diagnose(self.case(sintoma='x'))
 def test_invalid_hypothesis(self):
  with self.assertRaises(ValueError):self.k.record(self.case(hipotese='x'))
 def test_invalid_result(self):
  with self.assertRaises(ValueError):self.k.record(self.case(resultado='confirmado'))
 def test_missing_outcome(self):
  with self.assertRaises(ValueError):self.k.record(self.case(observado=''))
 def test_missing_printer(self):
  with self.assertRaises(ValueError):self.k.record(self.case(impressora=''))
 def test_record(self):self.assertTrue(self.k.record(self.case())['ok']);self.assertEqual(self.k.summary()['casos'],1);self.assertEqual(self.k.summary()['arestas'],6)
 def test_persistence(self):self.k.record(self.case());self.assertEqual(Knowledge(self.t.name).summary()['casos'],1)
 def test_history(self):self.k.record(self.case());self.assertEqual(self.k.diagnose(self.case())['hipoteses'][0]['historico']['melhorou'],1)
 def test_other_material(self):self.k.record(self.case());self.assertEqual(self.k.diagnose(self.case(material='ABS'))['hipoteses'][0]['historico']['melhorou'],0)
 def test_failed_experiment(self):self.k.record(self.case(resultado='piorou'));self.assertEqual(self.k.diagnose(self.case())['hipoteses'][0]['historico']['piorou'],1)
 def test_operational_event(self):self.k.observe('fatiar','prévia',[('a','peça','objeto','pecas')]);self.assertEqual(self.k.summary()['arestas'],2);self.assertEqual(self.k.summary()['casos'],0)
 def test_export(self):self.k.record(self.case());d=self.k.export();self.assertEqual(d['schema'],SCHEMA);self.assertEqual(d['episodios'][0]['dados']['confianca'],'autodeclarado');ids={x['id'] for x in d['nos']};self.assertTrue(all(x['src'] in ids and x['dst'] in ids for x in d['arestas']))
 def test_graph(self):self.k.record(self.case());self.assertEqual(len(self.k.graph()['arestas']),6)
 def test_concurrency(self):
  with concurrent.futures.ThreadPoolExecutor(4) as e:list(e.map(lambda i:self.k.record(self.case()),range(12)))
  self.assertEqual(self.k.summary()['casos'],12)
 def test_untested(self):self.k.record(self.case(resultado='nao_testado',correcao='',observado=''));self.assertEqual(self.k.diagnose(self.case())['hipoteses'][0]['historico']['nao_testado'],1)
if __name__=='__main__':unittest.main()
