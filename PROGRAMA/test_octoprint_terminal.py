"""Pure fake transport. No networking, credentials, OctoPrint or printer accessed."""
import unittest
from octoprint_terminal import TerminalSession,CorrelationError
from test_serial_response import TEMP,XYZ
BASE={"host_instance":"fake-node-1","stream_id":"fake-ws","porta":"COM3","baud":250000,"perfil":"BLU3","connection_epoch":"epoch1","autenticado":True,"historico_drenado":True,"operacional":True,"ociosa":True}
def event(*logs,**kwargs):return {"type":"current","stream_id":"fake-ws","operacional":True,"ociosa":True,"logs":list(logs),**kwargs}
class Fake:
    def __init__(self,events=(),before=(),status=204):
        self.events=list(events);self.before=list(before);self.result=status;self.sent=[];self.state=dict(BASE);self.after=None
    def snapshot(self):return dict(self.state if self.after is None or not self.sent else self.after)
    def drain_live(self):r=self.before;self.before=[];return r
    def enqueue_read(self,c):self.sent.append(c);return self.result
    def next_live(self,timeout):return self.events.pop(0) if self.events else None
class TerminalTests(unittest.TestCase):
    def session(self,f):return TerminalSession(f,autorizado=True,controle_exclusivo=True)
    def test_explicit_consent_no_network(self):
        f=Fake()
        for a,b in ((False,True),(True,False),(1,True)):
            with self.assertRaises(ValueError):TerminalSession(f,autorizado=a,controle_exclusivo=b)
        self.assertEqual(f.sent,[])
    def test_rest_204_alone_not_ack(self):
        f=Fake();s=self.session(f)
        with self.assertRaisesRegex(CorrelationError,"Timeout"):s.query("M115")
        self.assertTrue(s.quarantined)
        with self.assertRaises(CorrelationError):s.query("M115")
        self.assertEqual(f.sent,["M115"])
    def test_live_markers_split_payload_ack_and_capabilities(self):
        f=Fake([event(">>> M115"),event("<<< FIRMWARE_NAME:Marlin 2.0.9.3","<<< Cap:THERMAL_PROTECTION:1"),event("<<< ok")])
        s=self.session(f);result=s.query("M115")
        self.assertTrue(result["ack_correlato"]);self.assertIn("Cap:THERMAL_PROTECTION:1",result["linhas"])
        self.assertFalse(result["prova_movimento_fisico"]);self.assertFalse(result["prova_identidade_exclusiva"])
    def test_numbered_send_split_m211_and_auto_temperature(self):
        f=Fake([event("Send: N42 M211*123"),event("Recv: M211 S1 ; ON","Recv: "+TEMP),event("Recv: Min: X0 Y-5 Z0 Max: X235 Y235 Z280","Recv: ok")],
               before=[event(">>> M105","<<< "+TEMP)])
        self.assertTrue(self.session(f).query("M211")["ack_correlato"])
    def test_delayed_identity_and_early_ack_not_reused(self):
        for logs in (["<<< FIRMWARE_NAME:Marlin 2.0.9.3","<<< ok"],["<<< ok"],["<<< "+XYZ,"<<< ok"]):
            f=Fake(before=[event(*logs)]);s=self.session(f)
            with self.assertRaises(CorrelationError):s.query("M115")
            self.assertEqual(f.sent,[])
        f=Fake([event(">>> M115","<<< ok","<<< FIRMWARE_NAME:Marlin 2.0.9.3")])
        with self.assertRaises(CorrelationError):self.session(f).query("M115")
    def test_history_auth_disconnection_and_new_stream_invalidate(self):
        for e in ({"type":"history","stream_id":"fake-ws","logs":[">>> M115","<<< FIRMWARE_NAME:Marlin 2.0.9.3","<<< ok"]},
                  {"type":"reauthRequired","stream_id":"fake-ws"},{"type":"current","stream_id":"other-ws","logs":[]},
                  {"type":"disconnect","stream_id":"fake-ws"}):
            f=Fake([e]);s=self.session(f)
            with self.assertRaises(CorrelationError):s.query("M115")
            self.assertTrue(s.quarantined)
    def test_parallel_or_repeated_commands_never_correlate(self):
        for cmd in ("M105","G28","M115"):
            f=Fake([event(">>> M115","<<< FIRMWARE_NAME:Marlin 2.0.9.3",">>> "+cmd,"<<< ok")])
            with self.assertRaises(CorrelationError):self.session(f).query("M115")
    def test_missing_outgoing_marker_and_thermal_ack_are_not_firmware_ack(self):
        for logs in (["<<< FIRMWARE_NAME:Marlin 2.0.9.3","<<< ok"],[">>> M115","<<< FIRMWARE_NAME:Marlin 2.0.9.3","<<< "+TEMP]):
            with self.assertRaises(CorrelationError):self.session(Fake([event(*logs)])).query("M115")
    def test_live_identity_position_and_endstops(self):
        for cmd,lines in (("M114",[XYZ]),("M119",["X_min: open","Y_min: open","Z_min: open"]),("M503",["M92 X160 Y160 Z400 E415"])):
            f=Fake([event(">>> "+cmd,*["<<< "+l for l in lines],"<<< ok")]);r=self.session(f).query(cmd)
            self.assertTrue(r["ack_correlato"])
    def test_changed_profile_or_host_connection_after_response_invalidates(self):
        for key,value in (("connection_epoch","new"),("perfil","changed"),("porta","COM7"),("ociosa",False)):
            f=Fake([event(">>> M114","<<< "+XYZ,"<<< ok")]);f.after={**BASE,key:value}
            with self.assertRaises(CorrelationError):self.session(f).query("M114")
    def test_no_active_gcode_injection_even_with_consent(self):
        f=Fake();s=self.session(f)
        for cmd in ("G28","M104 S200","M105\nG1 X1","M115 S1","M503;G28","m115"):
            with self.assertRaises(ValueError):s.query(cmd)
        self.assertEqual(f.sent,[])
    def test_rest_error_and_firmware_error_quarantine(self):
        for f in (Fake(status=409),Fake([event(">>> M115","<<< Error: printer halted")])):
            s=self.session(f)
            with self.assertRaises(CorrelationError):s.query("M115")
            self.assertTrue(s.quarantined)
    def test_background_poll_must_be_complete_before_arm(self):
        f=Fake(before=[event(">>> M105")]);s=self.session(f)
        with self.assertRaises(CorrelationError):s.query("M115")
        self.assertEqual(f.sent,[])
if __name__=="__main__":unittest.main()
