"""Synthetic R4 dimensional/M73 regression. No physical USB/network access."""
import sys, types, unittest
from unittest.mock import patch
from hashlib import sha256
from pathlib import Path
# Import the actual platform-independent wrapper; block native discovery/ports.
if sys.platform == 'win32':
    native = types.ModuleType('serial_windows_native')
    def forbidden(*args, **kwargs):
        raise AssertionError('physical USB forbidden by fixture')
    native.Porta = native.listar_portas = forbidden
    sys.modules['serial_windows_native'] = native

import usb_direto_r9 as U
import impressoras as IMP
from test_usb_direto_r9 import JOB, Port, Clock, Tests, setup

BED = (220, 220, 250)
def caps(*declarations):
    return dict(IMP.ler_m115(['FIRMWARE_NAME:Marlin 2.0 MACHINE_TYPE:Fixture', *declarations, 'ok']), porta='MOCK', baud=115200)
def with_progress(token='M73 P37 R1'):
    return JOB.replace('G28\n','G28\n'+token+'\n').replace('\n','\r\n')

class Compatibility(unittest.TestCase):
    def test_zero_only_m73_and_line_slots(self):
        src=with_progress('m73 p37 r1 ; synthetic')
        normalized, report=U.normalizar_telemetria(src,BED,caps('Cap:PROGRESS:0'))
        self.assertEqual(normalized, src.replace('m73 p37 r1 ; synthetic',''))
        c=report['compatibilidade_usb']
        self.assertEqual(c['total_suprimidos'],1)
        self.assertEqual(c['sha256_origem'],sha256(src.encode()).hexdigest())
        self.assertEqual(c['sha256_normalizado'],sha256(normalized.encode()).hexdigest())
        self.assertTrue(c['preflight_fisico_identico'])
        self.assertTrue(c['linhas_preservadas_byte_exatas'])
        entries,_,_=U.plan(src,BED,caps('Cap:PROGRESS:0'),return_text=True)
        self.assertFalse(any(e.cmd.startswith('M73') for e in entries))
    def test_one_preserves(self):
        src=with_progress()
        normalized, report=U.normalizar_telemetria(src,BED,caps('Cap:PROGRESS:1'))
        self.assertEqual(src,normalized)
        self.assertEqual(report['compatibilidade_usb']['total_suprimidos'],0)
    def test_unknown_and_conflict_block(self):
        for info in [None, caps(), caps('Cap:PROGRESS:0','Cap:PROGRESS:1'),
                     dict(caps('Cap:PROGRESS:0'),m115_ack=False),
                     dict(caps('Cap:PROGRESS:0'),firmware_conflito=True),
                     dict(caps('Cap:PROGRESS:0'),firmware_capacidades_origem='guess'),
                     dict(caps('Cap:PROGRESS:0'),firmware_capacidades={'PROGRESS':False}),
                     dict(caps('Cap:PROGRESS:0'),firmware='Other')]:
            with self.subTest(info=info), self.assertRaises(ValueError):
                U.plan(with_progress(),BED,info)
    def test_invalid_progress_never_suppressed(self):
        for bad in ['M73','M73 P101','M73 P-1','M73 P1.5','M73 R0.5','M73 X1','M73 P1 P2','M73 P1*3']:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                U.plan(with_progress(bad),BED,caps('Cap:PROGRESS:0'))
    def test_no_progress_no_capability(self):
        entries,r=U.plan(JOB,BED,None)
        self.assertTrue(entries)
        self.assertIsNone(r['compatibilidade_usb']['confirmacao_sha256'])
    def test_confirmation_binds_content_and_connection(self):
        info=caps('Cap:PROGRESS:0')
        def digest(src, identity):
            return U.normalizar_telemetria(src,BED,identity)[1]['compatibilidade_usb']['confirmacao_sha256']
        self.assertNotEqual(digest(with_progress(),info),digest(with_progress('M73 P38 R1'),info))
        self.assertNotEqual(digest(with_progress(),info),digest(with_progress(),dict(info,porta='MOCK-B')))
    def test_missing_or_wrong_confirmation_no_write(self):
        for token in [None,'0'*64]:
            con=IMP.Conexao(); con.porta=Port();con.info=caps('Cap:PROGRESS:0')
            with self.assertRaises(ValueError):
                con.imprimir_direto(with_progress(),'synthetic',BED,compatibilidade_usb_sha256=token)
            self.assertEqual(con.porta.raw,[])
            self.assertFalse(con.estado['imprimindo'])
    def test_confirmed_fixture_stream_never_sends_m73(self):
        p=Port();con=IMP.Conexao();con.porta=p;con.info=caps('Cap:PROGRESS:0')
        src=with_progress()
        _,r=U.normalizar_telemetria(src,BED,con.info)
        token=r['compatibilidade_usb']['confirmacao_sha256']
        original=U.NativeStream
        def fake(*args,**kwargs):
            c=Clock();return original(*args,**kwargs,clock=c.now,sleep=c.sleep)
        with patch.object(U,'NativeStream',side_effect=fake):
            con.imprimir_direto(src,'synthetic',BED,compatibilidade_usb_sha256=token);con.trab.join(3)
        self.assertFalse(con.trab.is_alive())
        self.assertNotIn('M73 P37 R1',p.cmds)
        self.assertEqual(con.situacao()['fase_usb'],'controlador_concluiu')
    def test_bare_unknown_is_fault_no_replay(self):
        p=Port(inject=lambda p,n,c:['Unknown command: fixture'] if c=='G1 Z0.3 F600' else None)
        st,s=setup(p)
        e,_=U.plan(JOB,BED);st.run(e)
        self.assertEqual(s['fase_usb'],'parada_nao_confirmada')
        self.assertEqual(p.cmds.count('G1 Z0.3 F600'),1)
        self.assertNotIn('G1 X5 Y5 F1000',p.cmds)
    def test_physical_invariants_still_rejected(self):
        src=with_progress().replace('G1 X10 Y5 E1','G1 X1000 Y5 E1')
        with self.assertRaises(ValueError):
            U.plan(src,BED,caps('Cap:PROGRESS:0'))
if __name__=='__main__':
    suite=unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromTestCase(Compatibility))
    # R9 tests whose dependency graph is limited to synthetic/virtual USB.
    excluded={'test_purge_minimal_native_fatiador','test_seed_idempotent_native_knowledge'}
    suite.addTests(Tests(name) for name in unittest.defaultTestLoader.getTestCaseNames(Tests) if name not in excluded)
    result=unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(not result.wasSuccessful())
