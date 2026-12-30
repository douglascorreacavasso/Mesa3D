import unittest
from robin_cold_xy import ColdXY,OBS_KEYS,DECLARED
from impressoras import ler_m115

OBS={key:True for key in OBS_KEYS}
READONLY={"M115","M503","M114","M119","M105"}
class Fake:
    def __init__(self):
        self.porta=object();self.info={"porta":"TEST","firmware_declarado":DECLARED}
        self.trab=None;self.estado={};self._stream_uncertain=False
        self.xyz=[12.,14.,9.];self.sent=[];self.hot=25.;self.targets=(0,0)
        self.ends=["x_min: open","y_min: open","z_min: open","ok"]
        self.wrong=False
    def situacao(self):return {"conectado":True,"imprimindo":False,"info":self.info}
    def comando(self,c,timeout,expected_port=None):
        assert expected_port is self.porta
        self.sent.append(c)
        if c=="M115":return ["Firmware: "+DECLARED,"ok"]
        if c=="M503":return ["echo: G21","echo: M92 X80 Y80 Z400 E95","ok"]
        if c=="M114":return ["X:%.3f Y:%.3f Z:%.3f E:0.0"%tuple(self.xyz),"ok"]
        if c=="M119":return self.ends
        if c=="M105":return ["ok T:%.2f /%s B:25.0 /%s"%(self.hot,*self.targets)]
        if c.startswith("G1 "):
            a=c.split()[1];self.xyz["XY".index(a[0])]=float(a[1:])+(2 if self.wrong else 0)
        return ["ok"]

def req(**more):
    return dict({"confirmado":True,"eixo":"X","xyz_fisico_mm":[12,14,9],
                 "limites_xy_mm":[[0,200],[0,200]],**OBS},**more)
def candidate():
    # Synthetic reviewed build only. Production map is empty.
    return ColdXY(ler_m115,{DECLARED:{"evidencia":"TEST ONLY","unidades":"mm_nativo"}})

class Tests(unittest.TestCase):
    def test_production_fails_closed(self):
        c=Fake();a=ColdXY(ler_m115)
        self.assertFalse(a.readiness(c)["disponivel"])
        with self.assertRaises(ValueError):a.prepare(c,req())
        self.assertFalse(c.sent)
    def test_cold_bounded_xy_only(self):
        c=Fake();a=candidate();plan=a.prepare(c,req())
        report=a.run(c,req(token=plan["token"]))
        self.assertEqual([x for x in c.sent if x not in READONLY],["G90","G1 X13.000 F60","M400"])
        self.assertFalse(report["homologado"]);self.assertFalse(report["envio_usb_ativo"])
        with self.assertRaises(ValueError):a.run(c,req(token=plan["token"]))
    def test_no_z_e_or_missing_confirmation(self):
        for request in (req(eixo="Z"),req(eixo="E"),req(operador_presente=False),req(homing_fisico_confirmado=False)):
            c=Fake()
            with self.assertRaises(ValueError):candidate().prepare(c,request)
            self.assertFalse(c.sent)
    def test_hot_triggered_mismatch_blocked(self):
        for mut in (lambda c:setattr(c,"hot",60),lambda c:setattr(c,"targets",(200,0)),lambda c:setattr(c,"ends",["x_min: TRIGGERED","y_min: open","z_min: open","ok"]),lambda c:setattr(c,"xyz",[40,14,9])):
            c=Fake();mut(c)
            with self.assertRaises(ValueError):candidate().prepare(c,req())
            self.assertTrue(all(x in READONLY for x in c.sent))
    def test_movement_mismatch_quarantines_no_retry(self):
        c=Fake();a=candidate();p=a.prepare(c,req());c.wrong=True
        with self.assertRaises(RuntimeError):a.run(c,req(token=p["token"]))
        self.assertTrue(c._stream_uncertain)
        self.assertEqual(len([x for x in c.sent if x.startswith("G1 ")]),1)
    def test_position_changed_before_run_no_motion(self):
        c=Fake();a=candidate();p=a.prepare(c,req());c.xyz[0]+=1
        with self.assertRaises(ValueError):a.run(c,req(token=p["token"]))
        self.assertTrue(all(x in READONLY for x in c.sent))
if __name__=="__main__":unittest.main()
