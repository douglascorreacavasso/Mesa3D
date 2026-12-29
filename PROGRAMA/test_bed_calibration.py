"""Synthetic printer transport only. No serial device, port or physical commands."""
import json
import re
import tempfile
import unittest
from pathlib import Path

from bed_calibration import BedCalibration

CHECKS={"perfil_confirmado":True,"homing_confirmado":True,
        "area_livre":True,"fins_curso_confirmados":True,"cartesiana":True}


class FakeConn:
    def __init__(self,firmware="MKS Robin",port="COM7"):
        self.porta=object()
        self.info={"porta":port,"firmware":firmware,"modelo":"Fixture","mesa_configurada":[220,220,250]}
        self.pos=[10.,10.,6.]
        self.printing=False
        self.trab=None
        self.calls=[]
        self.stops=["x_min: open","y_min: open","z_min: open"]
        self.fail=None
        self.offset=0

    def situacao(self):
        return {"conectado":self.porta is not None,"imprimindo":self.printing,"info":self.info}

    def comando(self,command,espera,expected_port=None):
        assert expected_port is self.porta
        self.calls.append(command)
        if command.split()[0]==self.fail:
            return ["Error: fixture"]
        if command=="M114":
            x,y,z=self.pos
            return [f"X:{x:.3f} Y:{y:.3f} Z:{z:.3f} E:0 Count X:500 Y:600 Z:100","ok"]
        if command=="M119":
            return self.stops+["ok"]
        if command.startswith("G1 "):
            m=re.fullmatch(r"G1 ([XYZ])([0-9.]+) F[0-9]+",command)
            assert m,command
            self.pos["XYZ".index(m[1])]=float(m[2])+self.offset
        return ["ok"]


class TestBedCalibration(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.folder=Path(self.tmp.name)/"calibracao_mesa"
        self.cal=BedCalibration(self.folder)
        self.conn=FakeConn()
        self.s=None
    def tearDown(self):
        self.tmp.cleanup()

    def start(self,mode="manual",**changes):
        self.s=self.cal.action(self.conn,{"acao":"iniciar","modo":mode,"porta":self.conn.info["porta"],
            "mesa":[220,220,250],**CHECKS,**changes})
        return self.s
    def action(self,op,**changes):
        args={"acao":op,"id":self.s["id"],"rev":self.s["rev"],
              "canto":len(self.s["cantos"]),**changes}
        self.s=self.cal.action(self.conn,args)
        return self.s
    def step(self,axis="X",delta=20,**kw):
        return self.action("passo",eixo=axis,delta_mm=delta,confirmado=True,**CHECKS,**kw)
    def read(self):
        return self.action("ler",confirmado=True)
    def confirm(self):
        return self.action("confirmar_canto",visual_confirmado=True)
    def status(self):
        self.s=self.cal.action(self.conn,{"acao":"status"})
        return self.s
    def active(self):
        self.conn.info["firmware"]="Marlin"
        self.start("ativo")
    def no_motion(self):
        self.assertTrue(all(x=="M114" for x in self.conn.calls),self.conn.calls)
    def paused(self):
        self.assertEqual(self.status()["estado"],"pausada")
    def complete(self):
        self.start()
        for i,pos in enumerate(([10,10,6],[210,10,6],[210,210,6],[10,210,6])):
            self.conn.pos=list(pos)
            self.read();self.confirm()
            self.assertEqual(len(self.s["cantos"]),i+1)

    def test_manual_robin_four_corners_save_only_read(self):
        self.complete()
        self.assertEqual(self.s["estado"],"pronta")
        self.assertEqual(self.s["envelope_observado_mm"]["amplitude_x"],200)
        self.assertEqual(self.s["envelope_observado_mm"]["amplitude_y"],200)
        self.assertFalse(self.folder.exists())
        s=self.action("salvar",confirmado=True)
        result=json.loads((self.folder/s["arquivo"]).read_text(encoding="utf-8"))
        self.assertEqual(len(result["cantos"]),4)
        self.assertFalse(result["perfil_alterado"])
        self.assertFalse(result["posicao_mecanica_comprovada"])
        self.assertFalse(result["envelope_observado_mm"]["limites_fisicos_certificados"])
        self.assertEqual(self.conn.info["mesa_configurada"],[220,220,250])
        self.assertEqual(self.conn.calls,["M114"]*8)
        self.assertEqual(s["estado"],"salva")

    def test_start_and_status_no_commands(self):
        self.start()
        self.status()
        self.assertEqual(self.conn.calls,[])
    def test_requires_homing_confirmation(self):
        with self.assertRaises(ValueError):self.start(homing_confirmado=False)
        self.assertEqual(self.conn.calls,[])
    def test_requires_exact_connection_dims(self):
        with self.assertRaises(ValueError):self.start(mesa=[235,235,280])
        self.assertEqual(self.conn.calls,[])
    def test_robin_no_active_mode(self):
        with self.assertRaises(ValueError):self.start("ativo")
        self.assertEqual(self.conn.calls,[])
    def test_marlin_without_cartesian_confirmation_blocked(self):
        self.conn.info["firmware"]="Marlin"
        with self.assertRaises(ValueError):self.start("ativo",cartesiana=False)
        self.assertEqual(self.conn.calls,[])
    def test_manual_does_not_require_cartesian_motion_homologation(self):
        self.start("manual",cartesiana=False);self.read();self.no_motion()
    def test_marlin_step_requires_cartesian_reconfirmation(self):
        self.active()
        with self.assertRaises(ValueError):self.action("passo",eixo="X",delta_mm=2,confirmado=True,**{**CHECKS,"cartesiana":False})
        self.assertEqual(self.conn.calls,[])
    def test_robin_manual_step_blocked(self):
        self.start()
        with self.assertRaises(ValueError):self.step()
        self.assertEqual(self.conn.calls,[])
    def test_active_exact_single_increment(self):
        self.active()
        self.step("X",20)
        self.assertEqual(self.conn.calls,["M114","M119","G90","G1 X30.000 F300","M400","M114"])
        self.assertEqual(self.s["leitura_mm"],[30,10,6])
        self.assertFalse(self.s["posicao_mecanica_comprovada"])
    def test_tiny_z_step(self):
        self.active();self.step("Z",.02)
        self.assertIn("G1 Z6.020 F120",self.conn.calls)
    def test_limit_invalid_deltas(self):
        self.active()
        for v in (20.001,float("nan"),True,0,.001,-21):
            with self.assertRaises(ValueError):self.step("X",v)
        with self.assertRaises(ValueError):self.step("Z",2.001)
        self.assertEqual(self.conn.calls,[])
    def test_no_axis_injection(self):
        self.active()
        with self.assertRaises(ValueError):self.step("X F9000",2)
        self.assertEqual(self.conn.calls,[])
    def test_no_edge_hit(self):
        self.active();self.conn.pos[0]=215
        with self.assertRaises(ValueError):self.step("X",5)
        self.assertEqual(self.conn.calls,["M114"])
        self.paused()
    def test_z_floor(self):
        self.active();self.conn.pos[2]=5.01
        with self.assertRaises(ValueError):self.step("Z",-.02)
        self.assertEqual(self.conn.calls,["M114"]);self.paused()
    def test_horizontal_requires_clearance(self):
        self.active();self.conn.pos[2]=4.9
        with self.assertRaises(ValueError):self.step("Y",2)
        self.assertEqual(self.conn.calls,["M114"]);self.paused()
    def test_endstop_toward_triggered(self):
        self.active();self.conn.stops=["x_max: TRIGGERED","x_min: open"]
        with self.assertRaises(RuntimeError):self.step()
        self.assertEqual(self.conn.calls,["M114","M119"]);self.paused()
    def test_endstop_missing_axis(self):
        self.active();self.conn.stops=["y_min: open"]
        with self.assertRaises(RuntimeError):self.step()
        self.assertEqual(self.conn.calls,["M114","M119"]);self.paused()
    def test_endstop_conflict(self):
        self.active();self.conn.stops=["x_min: open","x_min: TRIGGERED"]
        with self.assertRaises(RuntimeError):self.step()
        self.assertEqual(self.conn.calls,["M114","M119"]);self.paused()
    def test_step_mismatch_blocks_followup(self):
        self.active();self.conn.offset=1
        with self.assertRaises(RuntimeError):self.step()
        self.paused();n=len(self.conn.calls)
        with self.assertRaises(ValueError):self.step()
        self.assertEqual(len(self.conn.calls),n)
    def test_motion_wait_failure_no_repeat(self):
        self.active();self.conn.fail="M400"
        with self.assertRaises(RuntimeError):self.step()
        self.paused()
        self.assertEqual(sum(x.startswith("G1 ") for x in self.conn.calls),1)
    def test_reconnect_same_com_blocked(self):
        self.active();self.conn.porta=object()
        with self.assertRaises(ValueError):self.step()
        self.assertEqual(self.conn.calls,[]);self.paused()
    def test_pause_resume_no_commands(self):
        self.active()
        self.action("pausar")
        with self.assertRaises(ValueError):self.step()
        self.action("retomar",**CHECKS)
        self.assertEqual(self.conn.calls,[])
    def test_replay_revision_no_duplicate(self):
        self.active()
        rev=self.s["rev"]
        self.step()
        n=len(self.conn.calls)
        with self.assertRaises(ValueError):
            self.cal.action(self.conn,{"acao":"passo","id":self.s["id"],"rev":rev,"canto":0,
                       "eixo":"X","delta_mm":20,"confirmado":True,**CHECKS})
        self.assertEqual(len(self.conn.calls),n)
    def test_visual_confirmation_requires_read(self):
        self.start()
        with self.assertRaises(ValueError):self.confirm()
        self.assertEqual(self.conn.calls,[])
    def test_changed_reading_requires_new_visual(self):
        self.start();self.read();self.conn.pos[0]=15
        self.confirm()
        self.assertEqual(len(self.s["cantos"]),0)
        self.assertEqual(self.s["leitura_mm"][0],15)
        self.confirm()
        self.assertEqual(len(self.s["cantos"]),1);self.no_motion()
    def test_duplicate_corner_invalid(self):
        self.start();self.read();self.confirm();self.read()
        with self.assertRaises(ValueError):self.confirm()
        self.paused();self.no_motion()
    def test_early_save_refused(self):
        self.start()
        with self.assertRaises(ValueError):self.action("salvar",confirmado=True)
        self.assertFalse(self.folder.exists())
    def test_no_overwrite_completed(self):
        self.complete();s=self.action("salvar",confirmado=True)
        destination=self.folder/s["arquivo"];old=destination.read_bytes()
        with self.assertRaises(ValueError):self.action("salvar",confirmado=True)
        self.assertEqual(destination.read_bytes(),old)
    def test_printing_blocks_start_and_step(self):
        self.conn.printing=True
        with self.assertRaises(ValueError):self.start()
        self.conn.printing=False;self.active();self.conn.printing=True
        with self.assertRaises(ValueError):self.step()
        self.assertEqual(self.conn.calls,[])
    def test_manual_outside_nominal_only_observed(self):
        self.start();self.conn.pos=[-3,10,6]
        self.read()
        self.assertTrue(self.s["fora_nominal"])
        self.confirm()
        self.assertTrue(self.s["cantos"][0]["fora_nominal"]);self.no_motion()
    def test_cancel_no_writes(self):
        self.start();self.action("cancelar")
        self.assertEqual(self.s["estado"],"cancelada")
        self.assertEqual(self.conn.calls,[])
        self.assertFalse(self.folder.exists())


if __name__=="__main__":
    unittest.main()
