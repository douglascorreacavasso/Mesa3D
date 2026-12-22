import tempfile, unittest
from conhecimento import Knowledge


def caso(hipotese, resultado):
    return dict(sintoma='aderencia', evidencias=['superficie_suja'], hipotese=hipotese, resultado=resultado, impressora='BLU-3',
                material='PLA', observacao='primeira camada solta', correcao='ajuste', observado='conferido')


class GrafoAprendizadoTest(unittest.TestCase):
    def test_registra_reabre_sugere_e_exporta(self):
        with tempfile.TemporaryDirectory() as d:
            k = Knowledge(d)
            for h, r in (('mesa_suja', 'melhorou'), ('mesa_suja', 'melhorou'), ('z_offset', 'piorou'), ('mesa_irregular', 'nao_testado')):
                k.record(caso(h, r))
            k = Knowledge(d)
            s = k.suggestions(dict(sintoma='aderencia'))['sugestoes']
            self.assertEqual([x['acao'] for x in s], ['correcao:mesa_suja', 'correcao:z_offset'])
            self.assertEqual(s[0]['hipotese'], 'Superfície contaminada')
            e = k.export_mnemos()['eventos']
            self.assertEqual([x['y'] for x in e], [True, True, False])
            self.assertEqual({'project','task','schema_id','x','y','event_id','source'}-set(e[0]), set())
            with self.assertRaises(ValueError): k.suggestions(dict(sintoma='inexistente'))


if __name__ == '__main__': unittest.main()
