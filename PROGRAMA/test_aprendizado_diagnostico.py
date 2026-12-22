import tempfile
import unittest
from conhecimento import Knowledge

class LearningTest(unittest.TestCase):
    def test_grouped_simulated_holdout(self):
        with tempfile.TemporaryDirectory() as d:
            k=Knowledge(d)
            common=dict(sintoma='aderencia',evidencias=['superficie_suja','linha_solteira'],
                        material='PLA',impressora='P-A',perfil='perfil-simulado',
                        observacao='Simulação',correcao='inspecao sem comando',observado='ensaio sintético')
            def lookup(q): return {r['id']:r for r in k.diagnose(q)['hipoteses']}
            self.assertIsNone(lookup(common)['mesa_suja']['aprendizado_relato'])
            expected={'mesa_suja':.8,'z_offset':.2}
            for h,rate in expected.items():
                for i in range(40):
                    k.record(dict(common,hipotese=h,observacao=f'caso treino {i}',
                                  resultado='melhorou' if i%5<rate*5 else 'sem_mudanca'))
            for i in range(30): # same synthetic report repeated, cannot inflate support
                k.record(dict(common,hipotese='mesa_suja',observacao='caso treino 0',resultado='melhorou'))
            fitted=lookup(common)
            self.assertEqual(fitted['mesa_suja']['aprendizado_relato']['suporte'],40)
            self.assertEqual(k.summary()['casos'],110)
            self.assertEqual(fitted['mesa_suja']['pontuacao'],fitted['z_offset']['pontuacao'])
            self.assertGreater(fitted['mesa_suja']['aprendizado_relato']['fracao_suavizada'],
                               fitted['z_offset']['aprendizado_relato']['fracao_suavizada'])
            holdout=[(h,i%5<rate*5) for h,rate in expected.items() for i in range(50,70)]
            score=sum((fitted[h]['aprendizado_relato']['fracao_suavizada']-y)**2 for h,y in holdout)/len(holdout)
            self.assertLess(score,.25)
            for diff in (dict(material='PETG'),dict(perfil='novo'),dict(evidencias=['superficie_suja'])):
                self.assertIsNone(lookup(dict(common,**diff))['mesa_suja']['aprendizado_relato'])
            print(f"holdout sintético: n={len(holdout)} Brier={score:.6f}; neutro=.25")

if __name__=='__main__': unittest.main()
