import tempfile
import unittest
from pathlib import Path
from printer_setup import PrintJournal, checked_dimensions, setup_action

class Machine:
    def __init__(self):
        self.state={'conectado':True,'imprimindo':False,'info':{'porta':'COM7','firmware':'Marlin','mesa_configurada':[235,235,280]}}
        self.log=[]
        self.pos='X:10.00 Y:20.00 Z:10.00 E:0.00'
        self.temp='ok T:200.0 /205.0 B:25.0 /0.0'
        self.fail=None
        self.follow_motion=True
        self.after_motion=None
    def situacao(self):return self.state
    def comando(self,cmd,timeout):
        self.log.append(cmd)
        if cmd==self.fail:return ['Error: mocked failure']
        if cmd=='M114':return [self.pos,'ok']
        if cmd=='M105':return [self.temp]
        if cmd.startswith('G1 ') and cmd.split()[1][0] in 'XYZ' and self.follow_motion:
            from printer_setup import reported_xyz
            xyz=list(reported_xyz([self.pos]));axis=cmd.split()[1];xyz['XYZ'.index(axis[0])]=float(axis[1:]);self.pos='X:%s Y:%s Z:%s E:0'%tuple(xyz)
            if self.after_motion is not None:self.pos=self.after_motion
        return ['ok']

class SetupTests(unittest.TestCase):
    def setUp(self):
        self.m=Machine()
        self.d={'porta':'COM7','cartesiana':True,'confirmado':True,'mesa':[235,235,280],'homing_confirmado':True,'bico_livre':True}
    def call(self,acao,**kw):return setup_action(self.m,{**self.d,'acao':acao,**kw})
    def test_dimensions(self):
        self.assertEqual(checked_dimensions([235,235,280]),(235.,235.,280.))
        for bad in [None,[1,2,3],[True,235,280],[235,float('nan'),280],[235,235,2001]]:
            with self.assertRaises(ValueError):checked_dimensions(bad)
    def test_identify_only_reads(self):
        self.call('identificar')
        self.assertEqual(self.m.log,['M115','M105','M114'])
    def test_busy(self):
        self.m.state['imprimindo']=True
        with self.assertRaises(ValueError):self.call('movimento',eixo='X')
        self.assertEqual(self.m.log,[])
    def test_wrong_port(self):
        with self.assertRaises(ValueError):self.call('identificar',porta='COM8')
        self.assertEqual(self.m.log,[])
    def test_wrong_firmware(self):
        self.m.state['info']['firmware']='GRBL (CNC/laser)'
        with self.assertRaises(ValueError):self.call('movimento',eixo='X')
        self.assertEqual(self.m.log,[])
    def test_wrong_dimensions(self):
        with self.assertRaises(ValueError):self.call('movimento',eixo='X',mesa=[220,220,250])
        self.assertEqual(self.m.log,[])
    def test_unconfirmed_homing(self):
        with self.assertRaises(ValueError):self.call('movimento',eixo='Y',homing_confirmado=False)
        self.assertEqual(self.m.log,[])
    def test_motion_x(self):
        result=self.call('movimento',eixo='X')
        self.assertEqual(self.m.log,['M114','G90','G1 X12.000 F300','M400','M114'])
        self.assertEqual(result['verificacao_movimento']['desvio_mm'],[0,0,0])
        self.assertFalse(result['verificacao_movimento']['posicao_fisica_confirmada'])
    def test_motion_y_near_boundary(self):
        self.m.pos='X:10 Y:235 Z:10 E:0'
        self.call('movimento',eixo='Y')
        self.assertIn('G1 Y233.000 F300',self.m.log)
    def test_z_never_descends(self):
        self.m.pos='X:10 Y:20 Z:279 E:0'
        with self.assertRaises(ValueError):self.call('movimento',eixo='Z')
        self.assertEqual(self.m.log,['M114'])
    def test_low_z_blocks_motion(self):
        self.m.pos='X:10 Y:20 Z:0.2 E:0'
        with self.assertRaises(ValueError):self.call('movimento',eixo='X')
        self.assertEqual(self.m.log,['M114'])
    def test_missing_coordinates(self):
        self.m.pos='unknown'
        with self.assertRaises(ValueError):self.call('movimento',eixo='X')
        self.assertEqual(self.m.log,['M114'])
    def test_cold_extrusion_blocked(self):
        self.m.temp='ok T:25 /205 B:25 /0'
        with self.assertRaises(ValueError):self.call('extrusao')
        self.assertEqual(self.m.log,['M105'])
    def test_extrusion_requires_confirmation(self):
        with self.assertRaises(ValueError):self.call('extrusao',bico_livre=False)
        self.assertEqual(self.m.log,[])
    def test_extrusion_bounded(self):
        self.call('extrusao')
        self.assertEqual(self.m.log,['M105','M83','G1 E2 F60','M400','M82'])
    def test_extrusion_failure_restores_mode(self):
        self.m.fail='G1 E2 F60'
        with self.assertRaises(RuntimeError):self.call('extrusao')
        self.assertEqual(self.m.log,['M105','M83','G1 E2 F60','M82'])
    def test_error_stops_motion(self):
        self.m.fail='G90'
        with self.assertRaises(RuntimeError):self.call('movimento',eixo='X')
        self.assertEqual(self.m.log,['M114','G90'])

    def test_stationary_report_blocks(self):
        self.m.follow_motion=False
        with self.assertRaisesRegex(RuntimeError,'diverge'):self.call('movimento',eixo='X')
        self.assertEqual(self.m.log[-1],'M114')
    def test_uncommanded_axis_blocks(self):
        self.m.after_motion='X:12 Y:21 Z:10 E:0'
        with self.assertRaisesRegex(RuntimeError,'diverge'):self.call('movimento',eixo='X')
    def test_tolerance(self):
        self.m.after_motion='X:12.05 Y:20 Z:10 E:0'
        self.assertEqual(self.call('movimento',eixo='X')['verificacao_movimento']['desvio_mm'],[.05,0,0])
    def test_count_is_not_position(self):
        from printer_setup import reported_xyz
        self.assertEqual(reported_xyz(['X:10 Y:20 Z:10 E:0 Count X:800 Y:1600 Z:4000']),(10,20,10))
        with self.assertRaises(ValueError):reported_xyz(['Count X:800 Y:1600 Z:4000'])
    def test_conflicting_positions(self):
        from printer_setup import reported_xyz
        with self.assertRaises(ValueError):reported_xyz(['X:10 Y:20 Z:10','X:11 Y:20 Z:10'])
    def test_outside_after_motion(self):
        self.m.after_motion='X:12 Y:20 Z:281 E:0'
        with self.assertRaises(RuntimeError):self.call('movimento',eixo='X')

class JournalTests(unittest.TestCase):
    def test_persistent_ack_and_original(self):
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'journal.sqlite'
            a=PrintJournal(path)
            self.assertIsNone(a.latest()['checkpoint'])
            text='G90\nG1 X12\n'
            ident=a.start(text,'job',{'porta':'COM7'},2)
            a.progress(ident,1)
            b=PrintJournal(path)
            q=b.latest()['checkpoint']
            self.assertEqual(q['confirmadas'],1)
            self.assertFalse(q['posicao_fisica_confirmada'])
            self.assertEqual(b.original(ident)['gcode'],text)
            b.progress(ident,0)
            self.assertEqual(b.latest()['checkpoint']['confirmadas'],1)
            b.progress(ident,20,'sent')
            self.assertEqual(b.latest()['checkpoint']['confirmadas'],2)
            self.assertEqual(b.latest()['checkpoint']['estado'],'sent')
            self.assertFalse(b.latest()['checkpoint']['posicao_fisica_confirmada'])
    def test_original_tamper_rejected(self):
        with tempfile.TemporaryDirectory() as d:
            a=PrintJournal(Path(d)/'journal.sqlite')
            ident=a.start('G90','job',{},1)
            with a.db() as db:db.execute('UPDATE jobs SET gcode=? WHERE id=?',('G91',ident))
            with self.assertRaises(ValueError):a.original(ident)
            with self.assertRaises(ValueError):a.original('../x')


class SetupResponseTests(unittest.TestCase):
 def test_invalid_ack(self):
    from printer_setup import ack
    for lines in (['okay'],['ok','rs N2'],['ok','!!'],['echo:Unknown command: M115','ok']):
        m=Machine()
        m.comando=lambda *a:lines
        with self.assertRaises(RuntimeError):ack(m,'M115')
 def test_case_and_spaces(self):
    from printer_setup import ack
    m=Machine()
    m.comando=lambda *a:[' OK T:20 /0']
    self.assertEqual(ack(m,'M105'),[' OK T:20 /0'])

if __name__=='__main__':unittest.main()
