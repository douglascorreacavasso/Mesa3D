"""USB frame dispatch: real generator + fake transport only; no physical port."""
import copy, hashlib, unittest
from frame_usb import FrameUSB,FLAGS
from post_flash import PostFlashSurvey
from primeira_camada import generate
from test_post_flash import Fake
from test_serial_response import connection,TEMP
from impressoras import Conexao

class USBFake(Fake):
    def __init__(self):
        super().__init__();self.info.update(firmware="Marlin",m115_ack=True,firmware_conflito=False,mesa_configurada=[235,235,280])
        self.estado={"imprimindo":False,"linha":0,"total":0};self.job=None;self.started=[];self.stops=[];self.trab=None
        self.cap=True
    def situacao(self):return {**self.estado,"conectado":bool(self.porta),"info":self.info,"teste_guiado":self.job}
    def comando(self,c,timeout,expected_port):
        if c=="M115":
            rows=super().comando(c,timeout,expected_port)
            return rows[:-1]+["Cap:THERMAL_PROTECTION:"+("1" if self.cap else "0"),"ok"]
        if c=="M119":
            super().comando(c,timeout,expected_port);return ["x_min: open","y_min: open","z_min: open","ok"]
        return super().comando(c,timeout,expected_port)
    def imprimir(self,text,nome,teste):
        self.started.append((text,nome,teste));self.job=teste;self.estado.update(imprimindo=True,linha=0,total=100)
    def cancelar(self,*,expected_port=None):
        self.stops.append(expected_port)
        if self.porta is expected_port:self.estado.update(imprimindo=False,cancelamento_termico={"confirmado":True})
class DispatchTests(unittest.TestCase):
    def setUp(self):
        self.c=USBFake();self.s=PostFlashSurvey();self.tasks=[];self.now=1000;self.u=FrameUSB(self.s,clock=lambda:self.now,spawn=self.tasks.append)
    def op(self,op,**d):
        s=self.s.public();return self.s.action(self.c,{"acao":op,"id":s.get("id"),"rev":s.get("rev"),**d})
    def prepare(self):
        self.op("diagnosticar",confirmado=True);self.c.temp=25
        for p in [(10,15,10),(190,15,10),(190,175,10),(10,175,10),(100,95,10)]:
            self.c.pos=p;self.op("registrar",visual_confirmado=True,**({"folga_fisica_mm":10} if p==(100,95,10) else {}))
        self.c.pos=(100,95,20);self.op("registrar_altura_z",visual_confirmado=True,folga_fisica_mm=20)
        v=self.op("validar",medidas_confirmadas=True,plano_z_confirmado=True,medido_x=180,medido_y=160,altura_util=280)
        data={"modo":"moldura20","lado_mm":20,"camadas":2,"perfil_confirmado":True,"material":"PLA","mesa":[235,235,280],"bico":.4,"filamento":1.75,"temp_bico":200,"temp_mesa":60,"vel_primeira":15,
              "calibracao_id":v["id"],"calibracao_rev":v["rev"],"revalidar_leitura":True}
        center=self.s.generation_center(self.c,data);result=generate({**data,"centro_confirmado_mm":center,"area_confirmada_mm":v["area_logica_mm"]})
        self.data=data;self.r=self.u.register(self.c,data,result);self.result=result
        return {"recibo_id":self.r["id"],"sha256":self.r["sha256"],**{k:True for k in FLAGS}}
    def test_prepare_never_starts_and_exact_receipt_dispatch_once(self):
        d=self.prepare();self.assertEqual(self.c.started,[]);self.assertNotIn("texto",self.r)
        status=self.u.dispatch(self.c,d);self.assertEqual(status["estado"],"enviando");self.assertEqual(self.c.started[0][0],self.result["texto_gcode"])
        self.assertEqual(hashlib.sha256(self.c.started[0][0].encode()).hexdigest(),self.r["sha256"])
        self.c.estado.update(imprimindo=False,linha=100,total=100)
        s=self.u.status(self.c);self.assertEqual(s["estado"],"transmissao_concluida");self.assertFalse(s["movimento_fisico_comprovado"]);self.assertTrue(s["barreira_firmware_ack"])
        with self.assertRaises(ValueError):self.u.dispatch(self.c,d)
        self.assertEqual(len(self.c.started),1)
    def test_invalid_receipt_or_missing_flags_or_raw_gcode_never_dispatch(self):
        d=self.prepare();before=len(self.c.sent)
        for data in ({**d,"sha256":"wrong"},{**d,"recibo_id":"wrong"},{**d,"fluxo_confirmado":False},{**d,"gcode":"G1 X200"}):
            with self.assertRaises(ValueError):self.u.dispatch(self.c,data)
        self.assertEqual(len(self.c.sent),before);self.assertEqual(self.c.started,[])
    def test_expired_and_identity_change_never_dispatch(self):
        d=self.prepare();self.now+=601
        with self.assertRaises(ValueError):self.u.dispatch(self.c,d)
        self.assertEqual(self.c.started,[])
    def test_different_port_rejected(self):
        d=self.prepare();self.c.porta=object()
        with self.assertRaises(ValueError):self.u.dispatch(self.c,d)
        self.assertEqual(self.c.started,[])
    def test_changed_settings_no_dispatch(self):
        d=self.prepare();self.c.step=80
        with self.assertRaises(ValueError):self.u.dispatch(self.c,d)
        self.assertEqual(self.c.started,[])
    def test_thermal_declaration_or_hot_rejected(self):
        self.c.cap=False;d=self.prepare()
        with self.assertRaisesRegex(ValueError,"proteção térmica"):self.u.dispatch(self.c,d)
        self.assertEqual(self.c.started,[])
    def test_hot_start_rejected_without_heating(self):
        d=self.prepare();self.c.temp=160
        with self.assertRaisesRegex(ValueError,"Arranque frio"):self.u.dispatch(self.c,d)
        self.assertEqual(self.c.started,[])
    def test_stop_pins_connection_and_never_claims_physical(self):
        d=self.prepare();self.u.dispatch(self.c,d);port=self.c.porta
        s=self.u.stop(self.c,{"recibo_id":d["recibo_id"],"sha256":d["sha256"],"confirmado":True})
        self.assertEqual(s["estado"],"parada_solicitada");self.assertFalse(self.c.estado["imprimindo"]);self.assertEqual(len(self.tasks),1)
        self.assertEqual(self.u.status(self.c)["estado"],"parada_solicitada")
        with self.assertRaisesRegex(ValueError,"parada anterior"):self.u.register(self.c,self.data,self.result)
        self.tasks[0]();self.assertFalse(self.c._frame_usb_stop_pending);self.assertEqual(self.c.stops,[port]);self.assertFalse(self.u.status(self.c)["movimento_fisico_comprovado"])
        self.c.porta=object();self.assertEqual(self.u.status(self.c)["estado"],"conexao_alterada")

class PinnedTransportTests(unittest.TestCase):
    def test_manual_active_commands_cannot_interleave_with_dedicated_job_or_stop(self):
        c=connection([[["ok T:25 /0 B:25 /0"]]]);port=c.porta
        c.job_test={"moldura_pos_flash":True};c.estado["imprimindo"]=True
        with self.assertRaisesRegex(RuntimeError,"comandos manuais ativos"):c.comando("G1 X20",4)
        c.comando("M105",4);self.assertEqual(port.sent,["M105"])
        c.estado["imprimindo"]=False;c._frame_usb_stop_pending=True
        with self.assertRaisesRegex(RuntimeError,"comandos manuais ativos"):c.comando("M104 S200",4)
        self.assertEqual(port.sent,["M105"])
    def test_pending_stop_blocks_new_print_and_new_connection(self):
        c=connection([]);port=c.porta;c._frame_usb_stop_pending=True
        with self.assertRaisesRegex(RuntimeError,"parada USB anterior"):c.imprimir("G1 X20")
        with self.assertRaisesRegex(RuntimeError,"parada USB anterior"):c.conectar("VIRTUAL")
        self.assertIs(c.porta,port);self.assertEqual(port.sent,[])
    def test_error_stops_queue_and_attempts_only_thermal_zero_when_correlated(self):
        c=connection([[["ok"]],[["Error: halted"]],[["ok"]],[["ok"]],[["ok"]],[["ok T:35 /0 B:25 /0"]]])
        port=c.porta;c.estado.update(imprimindo=True,total=3,linha=0)
        c._enviar(["G28","G1 Z5 F600","G1 X100 Y95 F2400"],None,port)
        self.assertEqual(port.sent,["G28","G1 Z5 F600","M104 S0","M140 S0","M107","M105"])
        self.assertEqual(c.estado["linha"],1);self.assertFalse(c.estado["imprimindo"]);self.assertTrue(c.estado["cancelamento_termico"]["confirmado"])
    def test_replaced_port_never_receives_queue_or_thermal_stop(self):
        c=connection([]);old=c.porta;c.porta=connection([]).porta;c.estado.update(imprimindo=True,total=1,linha=0)
        c._enviar(["G1 X20"],None,old);c.cancelar(expected_port=old)
        self.assertEqual(c.porta.sent,[]);self.assertEqual(old.sent,[]);self.assertFalse(c.estado["cancelamento_termico"]["confirmado"])
if __name__=="__main__":unittest.main()
