import unittest
from impressoras import Conexao,ler_m115
from serial_response import Response
from robin_qualification import Qualification

class Port:
    def __init__(self,replies):
        self.replies=list(replies)
        self.sent=[]
        self.chunks=[]
    def escrever(self,text):
        self.sent.append(text.strip())
        self.chunks=list(self.replies.pop(0)) if self.replies else []
        return len(text)
    def ler_linhas(self):
        return self.chunks.pop(0) if self.chunks else []

TEMP="ok T:42.00 /45.00 B:25.00 /0.00"
XYZ="X:12.50 Y:15.00 Z:10.00 E:3.00 Count X:120 Y:150 Z:100"
ID="Firmware: Robin_nano_v2.0.0.test"
def connection(replies):
    c=Conexao(); c.porta=Port(replies); c.info={"porta":"COM_TEST","firmware_declarado":"Robin_nano_v2.0.0.test"}
    return c

class TestCorrelation(unittest.TestCase):
    def test_thermal_ack_not_position(self):
        c=connection([[[TEMP],[XYZ],["ok"]],[[TEMP]]])
        self.assertEqual(c.comando("M114",.3),[XYZ,"ok"])
        self.assertEqual(c.comando("M105",.3),[TEMP])
        self.assertEqual(c.porta.sent,["M114","M105"])
    def test_missing_payload_quarantines_without_retry(self):
        c=connection([[[TEMP],["ok"]]])
        with self.assertRaises(RuntimeError): c.comando("M114",.03)
        with self.assertRaises(RuntimeError): c.comando("M105",.03)
        self.assertEqual(c.porta.sent,["M114"])
        self.assertIn("reconexão",c.estado["erro_stream_serial"])
    def test_early_ack_not_enough(self):
        r=Response("M119")
        for x in ["ok","x_min: open",TEMP]:r.feed(x)
        self.assertFalse(r.done)
        r.feed("ok");self.assertTrue(r.done)
    def test_m105_needs_combined_ack(self):
        r=Response("M105")
        r.feed(TEMP[3:]);r.feed("ok");self.assertFalse(r.done)
        r.feed(TEMP);self.assertTrue(r.done)
    def test_m503_thermal_not_ack(self):
        r=Response("M503")
        r.feed(TEMP);r.feed("echo: G21");r.feed("M92 X80 Y80 Z400 E95")
        self.assertFalse(r.done);r.feed("ok");self.assertTrue(r.done)
    def test_m115_waits_for_identity(self):
        r=Response("M115")
        r.feed("ok");r.feed(TEMP);self.assertFalse(r.done)
        r.feed(ID);r.feed("ok");self.assertTrue(r.done)
    def test_late_payload_before_write_is_blocked(self):
        c=connection([])
        c.porta.chunks=[[XYZ,"ok"]]
        with self.assertRaises(RuntimeError): c.comando("M105",.03)
        self.assertEqual(c.porta.sent,[])
    def test_active_ack_not_thermal(self):
        r=Response("G1 X2")
        r.feed(TEMP);self.assertFalse(r.done)
        r.feed("ok");self.assertTrue(r.done)
    def test_cancel_requires_fresh_zero_targets(self):
        zero="ok T:42.0 /0.0 B:25.0 /0.0"
        c=connection([[[TEMP],["ok"]],[["ok"]],[["ok"]],[[zero]]])
        c.cancelar()
        self.assertTrue(c.estado["cancelamento_termico"]["confirmado"])
        self.assertEqual(c.porta.sent,["M104 S0","M140 S0","M107","M105"])
    def test_cancel_rejects_nonzero_report(self):
        c=connection([[["ok"]],[["ok"]],[["ok"]],[[TEMP]]])
        c.cancelar()
        self.assertFalse(c.estado["cancelamento_termico"]["confirmado"])
    def test_failure(self):
        r=Response("M114");r.feed("Error: printer halted");self.assertTrue(r.failed);self.assertTrue(r.done)
    def test_manual_evidence_never_unlocks(self):
        ends=["x_min: open","y_min: open","z_min: open","ok"]
        c=connection([[[ID,"ok"]],[["echo: G21","echo: M92 X80 Y80 Z400 E95","ok"]],[[XYZ,"ok"]],[ends],[[TEMP]],
                      [[XYZ,"ok"]],[ends],[[TEMP]],[[XYZ.replace("12.50","13.50"),"ok"]],[ends],[[TEMP]]])
        q=Qualification(ler_m115)
        def action(k,**more):
            s=q.status(c);return q.action(c,dict(acao=k,confirmado=True,sessao=s["sessao"],porta=s["porta"],**more))
        self.assertFalse(action("leitura")["baseline"]["protecao_termica_verificada"])
        action("antes",etapa="X")
        result=action("depois",etapa="X",observado_no_painel=True)
        self.assertEqual(result["observacoes"]["X"]["delta_logico"],[1.,0.,0.,0.])
        self.assertFalse(result["envio_usb_ativo"])
        self.assertEqual(set(c.porta.sent),{"M115","M503","M114","M119","M105"})
    def test_no_consent_no_io(self):
        c=connection([]);q=Qualification(ler_m115)
        with self.assertRaises(ValueError):q.action(c,{"acao":"leitura"})
        self.assertEqual(c.porta.sent,[])

if __name__=="__main__": unittest.main()
