import unittest
from robin_family_xy import RobinFamilyXY,OBS,CAPS,DECLARED
from impressoras import ler_m115
from serial_response import Response

READS={"M115","M503","M114","M119","M105","M211"}
FLAGS={k:True for k in OBS}
class Fake:
    def __init__(self):
        self.porta=object();self.info={"porta":"TEST","firmware_declarado":DECLARED}
        self.trab=None;self.estado={};self._stream_uncertain=False;self.sent=[]
        self.xyz=[15.,20.,10.];self.hot=25;self.target=0
        self.ends=["x_min: open","y_min: open","z_min: open","ok"]
        self.bounds="echo:Soft endstops: On Min: X0 Y0 Z0 Max: X200 Y200 Z200"
        self.mode_unknown=False;self.wrong=False;self.no_relative=False
    def situacao(self):return {"conectado":True,"imprimindo":False,"info":self.info}
    def comando(self,c,t,expected_port=None):
        assert expected_port is self.porta
        self.sent.append(c)
        if c=="M115":return ["Firmware: "+DECLARED,*["Cap:%s:%d"%p for p in CAPS.items()],"ok"]
        if c=="M503":return ["echo: G21","M92 X100 Y100 Z400 E410","ok"]
        if c=="M114":return ["X:%.3f Y:%.3f Z:%.3f E:0.0"%tuple(self.xyz),"ok"]
        if c=="M119":return self.ends
        if c=="M211":return [self.bounds,"ok"]
        if c=="M105":return ["ok T:%s /%s B:25 /0"%(self.hot,self.target)]
        if c=="G21" and self.mode_unknown:return ['echo:Unknown command: "G21"',"ok"]
        if c=="G91" and self.no_relative:return ["Error: unknown command G91"]
        if c.startswith("G1 "):
            arg=c.split()[1];i="XY".index(arg[0]);self.xyz[i]+=float(arg[1:])*(25.4 if self.mode_unknown else 1)+(10 if self.wrong else 0)
        return ["ok"]
def req(**more):
    return dict({"confirmado":True,"porta":"TEST","eixo":"X","limites_xy_nominais_mm":[[0,200],[0,200]],"trajeto_local_livre_10mm":True,"direcao_confirmada":"+",**FLAGS},**more)
def adapter():return RobinFamilyXY(ler_m115)
class Tests(unittest.TestCase):
    def test_m211_correlated(self):
        r=Response("M211");r.feed("ok T:25 /0 B:25 /0");r.feed("ok");self.assertFalse(r.done)
        r.feed(Fake().bounds);self.assertFalse(r.done);r.feed("ok");self.assertTrue(r.done)
    def test_readonly_diagnostic_does_not_need_physical_confirmations(self):
        c=Fake();a=adapter();r=a.diagnostic(c,{"confirmado":True,"porta":"TEST"})
        self.assertFalse(r["limites_fisicos_medidos"]);self.assertEqual(set(c.sent),READS)
    def test_missing_direction_confirmation_no_motion(self):
        c=Fake();a=adapter();p=a.prepare(c,req())
        with self.assertRaises(ValueError):a.run(c,req(token=p["token"],trajeto_local_livre_10mm=False))
        self.assertTrue(all(x in READS for x in c.sent))
    def test_cold_relative_mm(self):
        c=Fake();a=adapter();p=a.prepare(c,req());r=a.run(c,req(token=p["token"]))
        self.assertEqual([x for x in c.sent if x not in READS],["G21","G91","G1 X0.040 F2","M400","G90"])
        self.assertFalse(r["homologado"]);self.assertFalse(r["envio_usb_ativo"]);self.assertTrue(r["observacao_fisica_pendente"])
        self.assertAlmostEqual(r["delta_logico_mm"][0],.04,places=3)
    def test_unknown_units_bound(self):
        c=Fake();c.mode_unknown=True;a=adapter();p=a.prepare(c,req());r=a.run(c,req(token=p["token"]))
        self.assertFalse(r["g21_ack"]);self.assertAlmostEqual(r["delta_logico_mm"][0],1.016,places=3)
    def test_no_consent_homing_z_unsafe(self):
        for d in (req(eixo="Z"),req(homing_fisico_confirmado=False),req(folga_z_fisica_confirmada=False),req(operador_presente=False)):
            c=Fake()
            with self.assertRaises(ValueError):adapter().prepare(c,d)
            self.assertEqual(c.sent,[])
    def test_no_motion_without_soft_limits_or_cold(self):
        for f in (lambda c:setattr(c,"bounds",c.bounds.replace("On","Off")),lambda c:setattr(c,"hot",60),lambda c:setattr(c,"target",200),lambda c:setattr(c,"ends",["x_min: TRIGGERED","y_min: open","z_min: open","ok"])):
            c=Fake();f(c)
            with self.assertRaises(ValueError):adapter().prepare(c,req())
            self.assertTrue(all(x in READS for x in c.sent))
    def test_failed_g91_no_motion(self):
        c=Fake();c.no_relative=True;a=adapter();p=a.prepare(c,req())
        with self.assertRaises(RuntimeError):a.run(c,req(token=p["token"]))
        self.assertFalse(any(x.startswith("G1 ") for x in c.sent));self.assertTrue(c._stream_uncertain)
    def test_unexpected_position_quarantine_no_repeat(self):
        c=Fake();c.wrong=True;a=adapter();p=a.prepare(c,req())
        with self.assertRaises(RuntimeError):a.run(c,req(token=p["token"]))
        self.assertTrue(c._stream_uncertain);self.assertEqual(len([x for x in c.sent if x.startswith("G1 ")]),1)
        with self.assertRaises(ValueError):a.run(c,req(token=p["token"]))
    def _micro(self,c,a):
        p=a.prepare(c,req())
        r=a.run(c,req(token=p["token"]))
        self.assertTrue(r["microetapa_validada_sessao"])
        a.observe(c,{"id_etapa":r["id_etapa"],"confirmado":True,"sem_anomalia":True})
    def test_stage10mm_same_session_g21_and_clearance(self):
        c=Fake();a=adapter();self._micro(c,a)
        p=a.prepare(c,req(passo_mm=10,microetapa_observada=True))
        self.assertEqual(p["folga_local_exigida_mm"],30)
        r=a.run(c,req(token=p["token"],microetapa_observada=True,trajeto_local_livre_30mm=True))
        self.assertAlmostEqual(r["delta_logico_mm"][0],10,places=3)
        self.assertFalse(r["homologado"]);self.assertFalse(r["envio_usb_ativo"])
        self.assertEqual([x for x in c.sent if x.startswith("G1 ")],["G1 X0.040 F2","G1 X10.000 F60"])
        with self.assertRaises(ValueError):a.prepare(c,req(passo_mm=10,microetapa_observada=True))
    def test_stage1mm_same_session(self):
        c=Fake();a=adapter();self._micro(c,a)
        p=a.prepare(c,req(passo_mm=1,microetapa_observada=True))
        r=a.run(c,req(token=p["token"],microetapa_observada=True))
        self.assertAlmostEqual(r["delta_logico_mm"][0],1,places=3)
    def test_new_instance_or_reconnect_no_receipt(self):
        c=Fake();a=adapter();self._micro(c,a)
        with self.assertRaises(ValueError):adapter().prepare(c,req(passo_mm=10,microetapa_observada=True))
        c.porta=object()
        with self.assertRaises(ValueError):a.prepare(c,req(passo_mm=10,microetapa_observada=True))
    def test_unobserved_micro_or_no_30mm_blocks(self):
        c=Fake();a=adapter();self._micro(c,a)
        with self.assertRaises(ValueError):a.prepare(c,req(passo_mm=10))
        p=a.prepare(c,req(passo_mm=10,microetapa_observada=True))
        with self.assertRaises(ValueError):a.run(c,req(token=p["token"],microetapa_observada=True))
        self.assertEqual(len([x for x in c.sent if x.startswith("G1 ")]),1)
    def test_g21_failure_no_larger_move(self):
        c=Fake();a=adapter();self._micro(c,a)
        p=a.prepare(c,req(passo_mm=10,microetapa_observada=True))
        c.mode_unknown=True
        with self.assertRaises(RuntimeError):a.run(c,req(token=p["token"],microetapa_observada=True,trajeto_local_livre_30mm=True))
        self.assertEqual(len([x for x in c.sent if x.startswith("G1 ")]),1)
        self.assertTrue(c._stream_uncertain)
    def test_requested_reverse_direction_and_observation_gate(self):
        c=Fake();a=adapter()
        p=a.prepare(c,req(direcao_solicitada="-"))
        r=a.run(c,req(token=p["token"],direcao_confirmada="-"))
        with self.assertRaises(ValueError):a.prepare(c,req(passo_mm=10,microetapa_observada=True,direcao_solicitada="-"))
        a.observe(c,{"id_etapa":r["id_etapa"],"confirmado":True,"sem_anomalia":True})
        # Fake starts at X15: there is insufficient 30 mm towards negative X.
        with self.assertRaises(ValueError):a.prepare(c,req(passo_mm=10,microetapa_observada=True,direcao_solicitada="-"))
        self.assertEqual([x for x in c.sent if x.startswith("G1 ")],["G1 X-0.040 F2"])
    def test_unknown_initial_g21_no_larger_move(self):
        c=Fake();c.mode_unknown=True;a=adapter()
        p=a.prepare(c,req());r=a.run(c,req(token=p["token"]))
        a.observe(c,{"id_etapa":r["id_etapa"],"confirmado":True,"sem_anomalia":True})
        with self.assertRaises(ValueError):a.prepare(c,req(passo_mm=1,microetapa_observada=True))
if __name__=="__main__":unittest.main()
