"""Actual HTTP/WebSocket clients against a loopback fake OctoPrint server only."""
import hashlib,json,queue,threading,unittest
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from email.parser import BytesParser
from email.policy import default
from urllib.parse import urlsplit
from websockets.sync.server import serve
from octoprint_transport import LocalREST,TerminalTransport,OctoConnection
from octoprint_candidate import OctoCandidate
from frame_usb import FLAGS

KEY="Mesa-specific-test"
class FakeOcto:
    def __init__(self):
        self.q=queue.Queue();self.stop=threading.Event();self.requests=[];self.commands=[];self.files={}
        self.state="Operational";self.selected=None;self.progress=0;self.pos=(100,95,20);self.step=160;self.temp=25;self.corrupt=False;self.change_on_upload=False;self.start_error=False
        self.flags=lambda:{"operational":True,"ready":self.state=="Operational","printing":self.state=="Printing","paused":False,"error":False}
    def rows(self,c):
        return {"M115":["FIRMWARE_NAME:Marlin 2.0.9.3 MACHINE_TYPE:BLU-3 V2","Cap:THERMAL_PROTECTION:1","ok"],
                "M503":["M92 X%s Y160 Z400 E415"%self.step,"M206 X0 Y0 Z0","M420 S0","ok"],
                "M211":["M211 S1 ; ON","Min: X0 Y-5 Z0 Max: X235 Y235 Z280","ok"],
                "M114":["X:%s Y:%s Z:%s E:0 Count X:0 Y:0 Z:0"%self.pos,"ok"],
                "M119":["x_min: open","y_min: open","z_min: open","ok"],
                "M105":["ok T:%s /0 B:25 /0"%self.temp]}[c]
    def ws_handler(self,ws):
        ws.send(json.dumps({"connected":{"version":"1.11.3","plugin_hash":"plugins-fake","config_hash":"config-fake"}}))
        assert json.loads(ws.recv()).get("subscribe",{}).get("state",{}).get("logs") is True
        assert json.loads(ws.recv())=={"auth":"fakeuser:fake-session"}
        ws.send(json.dumps({"history":{"state":{"flags":self.flags()},"logs":[">>> M115","<<< FIRMWARE_NAME:old","<<< ok"]}}))
        while not self.stop.is_set():
            try:c=self.q.get(timeout=.1)
            except queue.Empty:continue
            if c is None:break
            try:ws.send(json.dumps({"current":{"state":{"flags":self.flags()},"logs":[">>> "+c]+["<<< "+l for l in self.rows(c)]}}))
            except Exception:break
    def __enter__(self):
        core=self
        class Handler(BaseHTTPRequestHandler):
            def log_message(self,*args):pass
            def answer(self,status,value=None,raw=None):
                body=raw if raw is not None else (json.dumps(value).encode() if value is not None else b"")
                self.send_response(status);self.send_header("Content-Type","application/octet-stream" if raw is not None else "application/json")
                self.send_header("Content-Length",str(len(body)));self.end_headers();self.wfile.write(body)
            def authorized(self):
                if self.headers.get("X-Api-Key")!=KEY:self.answer(403,{});return False
                core.requests.append((self.command,self.path));return True
            def do_GET(self):
                if not self.authorized():return
                path=urlsplit(self.path).path
                if path=="/api/version":self.answer(200,{"api":"0.1","server":"1.11.3","text":"OctoPrint 1.11.3"})
                elif path=="/api/connection":self.answer(200,{"current":{"state":core.state,"port":"COM3","baudrate":250000,"printerProfile":"BLU3"}})
                elif path=="/api/printerprofiles/BLU3":self.answer(200,{"id":"BLU3","volume":{"width":235,"depth":235,"height":280}})
                elif path=="/api/printer":self.answer(200,{"state":{"flags":core.flags()},"temperature":{"tool0":{"actual":core.temp,"target":0},"bed":{"actual":25,"target":0}}})
                elif path=="/api/job":self.answer(200,{"state":core.state,"job":{"file":{"path":core.selected,"origin":"local"}},"progress":{"completion":core.progress}})
                elif path.startswith("/api/files/local/"):
                    name=path.rsplit("/",1)[-1];self.answer(200,{"name":name,"path":name,"origin":"local"}) if name in core.files else self.answer(404,{})
                elif path.startswith("/downloads/files/local/"):
                    name=path.rsplit("/",1)[-1]
                    if name not in core.files:self.answer(404,{})
                    else:self.answer(200,raw=core.files[name]+(b"corrupt" if core.corrupt else b""))
                else:self.answer(404,{})
            def do_POST(self):
                if not self.authorized():return
                path=self.path;raw=self.rfile.read(int(self.headers.get("Content-Length",0)))
                if path=="/api/files/local":
                    msg=BytesParser(policy=default).parsebytes(("Content-Type: "+self.headers["Content-Type"]+"\r\nMIME-Version: 1.0\r\n\r\n").encode()+raw)
                    fields={part.get_param("name",header="content-disposition"):part for part in msg.iter_parts()}
                    name=fields["file"].get_filename()
                    assert fields["select"].get_payload(decode=True)==b"false" and fields["print"].get_payload(decode=True)==b"false"
                    if name in core.files:self.answer(409,{});return
                    core.files[name]=fields["file"].get_payload(decode=True)
                    if core.change_on_upload:core.step=80
                    self.answer(201,{"files":{"local":{"name":name,"path":name,"origin":"local"}}});return
                d=json.loads(raw)
                if path=="/api/login" and d=={"passive":True}:self.answer(200,{"name":"fakeuser","session":"fake-session"})
                elif path=="/api/printer/command" and set(d)=={"command"} and d["command"] in ("M115","M503","M211","M114","M119","M105") and core.state=="Operational":
                    core.commands.append(d["command"]);core.q.put(d["command"]);self.answer(204)
                elif path.startswith("/api/files/local/") and d=={"command":"select","print":True}:
                    name=path.rsplit("/",1)[-1]
                    if core.state!="Operational" or name not in core.files:self.answer(409,{})
                    else:
                        core.selected=name;core.state="Printing";core.progress=13
                        self.answer(500,{}) if core.start_error else self.answer(204)
                elif path=="/api/job" and d=={"command":"cancel"} and core.state=="Printing":
                    core.state="Operational";self.answer(204)
                else:self.answer(403,{})
        self.http=ThreadingHTTPServer(("127.0.0.1",0),Handler);self.http_thread=threading.Thread(target=self.http.serve_forever,daemon=True);self.http_thread.start()
        self.ws_ctx=serve(self.ws_handler,"127.0.0.1",0)
        self.ws=self.ws_ctx.__enter__();self.ws_thread=threading.Thread(target=self.ws.serve_forever,daemon=True);self.ws_thread.start()
        return self
    def transport(self):return TerminalTransport(LocalREST(KEY,port=self.http.server_port),ws_port=self.ws.socket.getsockname()[1])
    def __exit__(self,*exc):
        self.stop.set();self.q.put(None);self.ws.shutdown();self.ws_ctx.__exit__(*exc);self.http.shutdown();self.http.server_close();self.http_thread.join(2);self.ws_thread.join(2)
def calibrate(f):
    m=OctoCandidate(f.transport,enabled=lambda:True)
    m.attach({"confirmado":True,"controle_exclusivo":True,"mesa":[235,235,280]})
    def act(acao,**data):
        s=m.survey.public();return m.survey_action({"acao":acao,"id":s.get("id"),"rev":s.get("rev"),**data})
    act("diagnosticar",confirmado=True)
    for p in [(10,15,10),(190,15,10),(190,175,10),(10,175,10),(100,95,10)]:
        f.pos=p;act("registrar",visual_confirmado=True,**({"folga_fisica_mm":10} if p==(100,95,10) else {}))
    f.pos=(100,95,20);act("registrar_altura_z",visual_confirmado=True,folga_fisica_mm=20)
    s=act("validar",medidas_confirmadas=True,plano_z_confirmado=True,medido_x=180,medido_y=160,altura_util=280)
    r=m.generate({"modo":"moldura20","lado_mm":20,"camadas":2,"perfil_confirmado":True,"material":"PLA","mesa":[235,235,280],"bico":.4,"filamento":1.75,"temp_bico":200,"temp_mesa":60,"vel_primeira":15,
                  "calibracao_id":s["id"],"calibracao_rev":s["rev"],"revalidar_leitura":True})
    receipt=r["recibo_octoprint"];d={"recibo_id":receipt["id"],"sha256":receipt["sha256"],**{k:True for k in FLAGS}}
    return m,r,d
class LoopbackTests(unittest.TestCase):
    def test_disabled_and_no_consent_no_transport_created(self):
        m=OctoCandidate(lambda: self.fail("network called"),enabled=lambda:False)
        with self.assertRaises(ValueError):m.attach({"confirmado":True})
        m.enabled=lambda:True
        with self.assertRaises(ValueError):m.attach({"confirmado":True,"controle_exclusivo":False,"mesa":[235,235,280]})
    def test_end_to_end_receipt_upload_verified_start_cancel(self):
        with FakeOcto() as f:
            m,r,d=calibrate(f)
            try:
                self.assertEqual(f.files,{});self.assertEqual(f.state,"Operational")
                with self.assertRaises(ValueError):m.send({**d,"sha256":"x"})
                with self.assertRaises(ValueError):m.send({**d,"texto_gcode":"G28"})
                self.assertEqual(f.files,{})
                result=m.send(d);self.assertEqual(result["estado"],"enviando");self.assertTrue(result["upload_verificado"])
                self.assertFalse(result["movimento_fisico_comprovado"]);self.assertEqual(result["progresso_reportado"],13)
                name=result["arquivo_host"];self.assertEqual(hashlib.sha256(f.files[name]).hexdigest(),r["sha256"])
                self.assertEqual(f.selected,name);self.assertEqual(set(f.commands),{"M115","M503","M211","M114","M119","M105"})
                with self.assertRaises(ValueError):m.send(d)
                m.stop({"recibo_id":d["recibo_id"],"sha256":d["sha256"],"confirmado":True});self.assertEqual(f.state,"Operational")
            finally:m.conn.close()
    def test_corrupt_upload_or_changed_configuration_never_start(self):
        for fault in ("corrupt","change_on_upload"):
            with FakeOcto() as f:
                m,r,d=calibrate(f)
                try:
                    setattr(f,fault,True)
                    with self.assertRaises((ValueError,RuntimeError)):m.send(d)
                    self.assertEqual(f.state,"Operational");self.assertIsNone(f.selected)
                    self.assertFalse(any(method=="POST" and path.startswith("/api/files/local/") for method,path in f.requests))
                finally:m.conn.close()
    def test_uncertain_start_never_retries_and_other_job_not_cancelled(self):
        with FakeOcto() as f:
            m,r,d=calibrate(f)
            try:
                f.start_error=True
                with self.assertRaises(RuntimeError):m.send(d)
                self.assertEqual(m.frame.public()["estado"],"inicio_desconhecido")
                self.assertEqual(f.state,"Printing")
                with self.assertRaises(ValueError):m.send(d)
                f.selected="another-job.gcode"
                with self.assertRaises(ValueError):m.stop({"recibo_id":d["recibo_id"],"sha256":d["sha256"],"confirmado":True})
                self.assertFalse(any(method=="POST" and path=="/api/job" for method,path in f.requests))
            finally:m.conn.close()
if __name__=="__main__":unittest.main()
