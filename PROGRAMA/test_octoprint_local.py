"""OctoPrint loopback tests: fake HTTP only, no COM and no printer."""
import ast, json, unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from octoprint_local import OctoPrintLocal,_get,GET_PATHS,HOST,PORT
from test_serial_response import connection,TEMP

VERSION={"api":"0.1","server":"1.11.3","text":"OctoPrint 1.11.3"}
KEY="Mesa-specific-fake"
class Endpoint:
    def __init__(self,version=(200,VERSION),state="Operational",port="COM3"):
        self.version=version;self.state=state;self.port=port;self.calls=[]
    def __call__(self,path,key):
        self.calls.append((path,key))
        if path=="/api/version":return self.version
        if path=="/api/connection":return 200,{"current":{"state":self.state,"port":self.port,"baudrate":250000,"printerProfile":"BLU-3 V2"}}
        if path=="/api/printer":return 200,{"state":{"flags":{"printing":True,"operational":True}},"temperature":{"tool0":{"actual":200,"target":205},"bed":{"actual":60,"target":60}}}
        if path=="/api/job":return 200,{"state":"Printing","progress":{"completion":45.5}}
        raise AssertionError(path)
class HostTests(unittest.TestCase):
    def test_no_service_no_com_claim(self):
        ep=Endpoint(version=(0,None));client=OctoPrintLocal(ep,key_source=lambda:"")
        self.assertEqual(client.guard_direct("COM3",{})["estado"],"ausente")
        self.assertEqual(ep.calls,[("/api/version",None)])
    def test_missing_key_never_read_private_state(self):
        ep=Endpoint();client=OctoPrintLocal(ep,key_source=lambda:"")
        s=client.inventory(detailed=True)
        self.assertTrue(s["identificado"]);self.assertFalse(s["propriedade_comprovada"]);self.assertFalse(s["firmware_confirmado"])
        self.assertEqual(ep.calls,[("/api/version",None)])
        with self.assertRaisesRegex(ValueError,"disponibilidade"):client.guard_direct("COM3",{})
        client.guard_direct("COM3",{"usb_exclusivo_confirmado":True})
    def test_known_conflict_cannot_override(self):
        ep=Endpoint();client=OctoPrintLocal(ep,key_source=lambda:KEY)
        for flags in ({},{"usb_exclusivo_confirmado":True}):
            with self.assertRaisesRegex(ValueError,"OctoPrint está usando COM3"):client.guard_direct("COM3",flags)
        self.assertTrue(client.guard_direct("COM7",{})["propriedade_comprovada"])
    def test_closed_host_does_not_claim_port(self):
        ep=Endpoint(state="Closed",port="COM3");client=OctoPrintLocal(ep,key_source=lambda:KEY)
        s=client.guard_direct("COM3",{});self.assertFalse(s["conexao_ativa"]);self.assertFalse(s["propriedade_comprovada"])
    def test_authenticated_monitoring_only_and_no_secret_echo(self):
        ep=Endpoint();client=OctoPrintLocal(ep,key_source=lambda:KEY)
        s=client.inventory(detailed=True)
        self.assertTrue(s["leitura_autenticada"]);self.assertEqual(s["porta"],"COM3");self.assertEqual(s["baud"],250000)
        self.assertEqual(s["perfil_declarado"],"BLU-3 V2");self.assertFalse(s["firmware_confirmado"])
        self.assertEqual(s["progresso_reportado"],45.5);self.assertEqual(s["temperaturas"]["tool0"]["target"],205)
        self.assertFalse(s["pode_enviar"]);self.assertFalse(s["pode_calibrar"]);self.assertNotIn(KEY,json.dumps(s))
        self.assertEqual([path for path,key in ep.calls],["/api/version","/api/version","/api/connection","/api/printer","/api/job"])
        self.assertTrue(all(path in GET_PATHS for path,key in ep.calls))
    def test_unauthenticated_unknown_not_octoprint_claim(self):
        ep=Endpoint(version=(403,None));client=OctoPrintLocal(ep,key_source=lambda:"")
        s=client.inventory();self.assertFalse(s["identificado"]);self.assertFalse(s["propriedade_comprovada"]);self.assertTrue(s["conflito_potencial"])
        with self.assertRaises(ValueError):client.guard_direct("COM3",{})
    def test_guard_rechecks_cached_status(self):
        ep=Endpoint(state="Closed");client=OctoPrintLocal(ep,key_source=lambda:KEY,clock=lambda:7)
        self.assertEqual(client.inventory()["estado"],"desconectado");ep.state="Printing"
        self.assertEqual(client.inventory()["estado"],"desconectado")
        with self.assertRaises(ValueError):client.guard_direct("COM3",{"usb_exclusivo_confirmado":True})
    def test_http_fixed_loopback_no_redirect_no_mutation(self):
        response=Mock(status=302);http=Mock();http.getresponse.return_value=response;factory=Mock(return_value=http)
        self.assertEqual(_get("/api/version",KEY,connection=factory),(302,None))
        factory.assert_called_once_with(HOST,PORT,timeout=.65)
        http.request.assert_called_once_with("GET","/api/version",headers={"Accept":"application/json","User-Agent":"Mesa3D-OctoPrint-local/1","Cache-Control":"no-cache","X-Api-Key":KEY})
        http.close.assert_called_once()
        with self.assertRaises(ValueError):_get("/api/connection?command=disconnect",KEY,connection=factory)
        with self.assertRaises(ValueError):_get("https://other.host/api/version",KEY,connection=factory)
    def test_production_guard_before_physical_open(self):
        import threading
        tree=ast.parse(Path(__file__).with_name("servidor.py").read_text(encoding="utf-8"))
        selected=[node for node in tree.body if isinstance(node,ast.FunctionDef) and node.name in {"_procurar","conectar"}]
        from printer_discovery import select_serial_target
        import printer_setup
        conn=Mock();conn.trab=None;conn.info={};conn.situacao.return_value={"imprimindo":False}
        sw=Mock();sw.listar_portas.return_value=[{"porta":"COM3"}]
        imp=Mock();host=OctoPrintLocal(Endpoint(),key_source=lambda:KEY)
        env={"CON":conn,"SW":sw,"IMP":imp,"OCTOPRINT_LOCAL":host,"OCTO_CANDIDATE":SimpleNamespace(engaged=lambda:False),"MACHINE_LOCK":threading.RLock(),"PROBE_LOCK":threading.RLock(),
             "printer_discovery":SimpleNamespace(select_serial_target=select_serial_target),"printer_setup":printer_setup}
        exec(compile(ast.Module(body=selected,type_ignores=[]),"<server>","exec"),env)
        for name in ("_procurar","conectar"):
            with self.assertRaisesRegex(ValueError,"OctoPrint está usando COM3"):
                env[name]({"porta":"COM3","confirmado":True,"mesa":[235,235,280],"baud":250000,"usb_exclusivo_confirmado":True})
        conn.conectar.assert_not_called();imp.sondar_porta.assert_not_called()

class M115Tests(unittest.TestCase):
    def test_identity_without_ack_explained_and_quarantined(self):
        c=connection([[["FIRMWARE_NAME:Marlin 2.0.9.3"],[TEMP]]])
        with self.assertRaisesRegex(RuntimeError,"identidade recebida, mas faltou ACK correlato"):c.comando("M115",.03)
        self.assertTrue(c.estado["diagnostico_m115"]["payload_correlato"]);self.assertEqual(c.estado["diagnostico_m115"]["temperaturas_ignoradas"],1)
        with self.assertRaises(RuntimeError):c.comando("M105",.03)
        self.assertEqual(c.porta.sent,["M115"])
    def test_ack_without_identity_never_establishes_firmware(self):
        c=connection([[["ok"],[TEMP]]])
        with self.assertRaisesRegex(RuntimeError,"sem declaração de identidade"):c.comando("M115",.03)
        self.assertEqual(c.estado["diagnostico_m115"]["acks_antes_payload"],1)
        self.assertFalse(c.estado["diagnostico_m115"]["ack_correlato"])
    def test_no_line_distinguished_from_bad_framing(self):
        c=connection([[]])
        with self.assertRaisesRegex(RuntimeError,"nenhuma linha recebida"):c.comando("M115",.03)
    def test_access_denied_is_clear_and_no_retry(self):
        import impressoras
        from unittest.mock import patch
        c=impressoras.Conexao()
        with patch.object(impressoras.SW,"Porta",side_effect=OSError("não abriu COM3 erro 5")) as port:
            with self.assertRaisesRegex(RuntimeError,"COM exclusiva.*erro 5"):c.conectar("COM3",250000)
        port.assert_called_once_with("COM3",250000)
        self.assertIsNone(c.porta)
if __name__=="__main__":unittest.main()
