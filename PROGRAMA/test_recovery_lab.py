import unittest
from recovery_lab import compare_device, run_virtual_recovery, SCENARIOS

class RecoveryLabTests(unittest.TestCase):
    def test_nominal(self):
        q = run_virtual_recovery('nominal')
        self.assertTrue(q['avaliacao_virtual_sem_alertas'])
        self.assertFalse(q['retomada_autorizada'])
        self.assertEqual(q['checkpoint']['confirmadas'], 4)
        self.assertEqual(q['xyz_e_reportado_virtual'], [12,10,5,0])
    def test_all_faults_block(self):
        for scenario in SCENARIOS[1:]:
            with self.subTest(scenario=scenario):
                q = run_virtual_recovery(scenario)
                self.assertFalse(q['avaliacao_virtual_sem_alertas'])
                self.assertFalse(q['retomada_autorizada'])
    def test_queue(self):
        q = run_virtual_recovery('queued-ack')
        self.assertEqual(q['checkpoint']['confirmadas'], 5)
        self.assertEqual(q['desvios_mm'][0], 2)
    def test_journal_lag(self):
        q = run_virtual_recovery('journal-lag')
        self.assertEqual(q['checkpoint']['confirmadas'], 4)
        self.assertEqual(q['xyz_e_reportado_virtual'][0], 14)
    def test_power(self):
        q = run_virtual_recovery('power-loss')
        self.assertIsNone(q['xyz_e_fisico_injetado'])
        self.assertFalse(q['verificacoes']['referencial_virtual_valido'])
    def test_silent_slip(self):
        q = run_virtual_recovery('silent-slip')
        self.assertTrue(q['verificacoes']['xyz_e_reportados_correspondentes'])
        self.assertFalse(q['verificacoes']['referencial_virtual_valido'])
    def test_different_file(self):
        self.assertFalse(run_virtual_recovery('file-mismatch')['verificacoes']['arquivo_correspondente'])
    def test_device_changed(self):
        self.assertEqual(run_virtual_recovery('device-mismatch')['identidade']['estado'], 'divergente')
    def test_invalid_scenario(self):
        with self.assertRaises(ValueError): run_virtual_recovery('invalid')
    def test_instance_same_different_com(self):
        a={'porta':'COM1','instancia_usb_sha256':'a'*64}
        b={**a,'porta':'COM2'}
        q=compare_device(a,b)
        self.assertEqual(q['estado'],'instancia-correspondente')
        self.assertFalse(q['identidade_fisica_confirmada'])
    def test_com_alone_is_insufficient(self):
        self.assertEqual(compare_device({'porta':'COM1'},{'porta':'COM1'})['estado'],'insuficiente')
    def test_different_model(self):
        a={'modelo':'A','instancia_usb_sha256':'a'*64}
        self.assertEqual(compare_device(a,{**a,'modelo':'B'})['estado'],'divergente')
    def test_invalid_fingerprint(self):
        self.assertEqual(compare_device({'instancia_usb_sha256':'x'},{'instancia_usb_sha256':'x'})['estado'],'insuficiente')

if __name__ == '__main__': unittest.main()
