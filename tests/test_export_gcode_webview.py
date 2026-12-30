"""Windows WebView2 smoke: real local HTTP write through the same frontend module.
No production server, user downloads, hardware, or profile."""
import hashlib
import json
import pathlib
import sys
import tempfile
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import webview
from export_gcode import export_gcode, export_catalog_stl

TEXT = "; synthetic WebView2 export\r\nG90\r\n"
EXPECTED = hashlib.sha256(TEXT.encode()).hexdigest()
ROOT = pathlib.Path(__file__).resolve().parents[1]


def main():
    with tempfile.TemporaryDirectory() as temp:
        out = pathlib.Path(temp)
        module = (ROOT / "PROGRAMA/web/gcode-export.mjs").read_bytes()
        html = ("""<!doctype html><meta charset="utf-8"><script type="module">
import {saveGcode,saveCatalogStl} from './gcode-export.mjs';
window.MESA_LOCAL_SERVER=true;
window.result=null;
(async()=>{
 try {const r=await saveGcode(%s,'webview-test.gcode');
 const stl=await saveCatalogStl('labirinto');window.result={ok:true,confirmed:r.confirmed,sha256:r.sha256,bytes:r.bytes,stl:stl.confirmed,stlHash:stl.sha256};}
 catch(e){window.result={ok:false,error:String(e)};}
})();
</script>""" % json.dumps(TEXT)).encode()
        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *args): pass
            def reply(self, status, body, kind):
                self.send_response(status)
                self.send_header("Content-Type", kind)
                self.send_header("Content-Length", str(len(body)))
                self.end_headers(); self.wfile.write(body)
            def do_GET(self):
                if self.path == "/":
                    self.reply(200, html, "text/html; charset=utf-8")
                elif self.path == "/gcode-export.mjs":
                    self.reply(200, module, "text/javascript; charset=utf-8")
                else:
                    self.reply(404, b"", "text/plain")
            def do_POST(self):
                if self.path not in ("/api/exportar-gcode", "/api/exportar-stl-universal"):
                    return self.reply(404, b"", "text/plain")
                request = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
                try:
                    result = (export_gcode(request, out) if self.path == "/api/exportar-gcode" else export_catalog_stl(request, ROOT / "PROGRAMA/web/testes-universais", out))
                    self.reply(200, json.dumps(result).encode(), "application/json")
                except Exception as exc:
                    self.reply(400, json.dumps({"erro": str(exc)}).encode(), "application/json")
        server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        window = webview.create_window("Mesa3D synthetic export smoke", "http://127.0.0.1:%d/" % server.server_port, width=400, height=300)
        outcome = []
        def check():
            try:
                if not window.events.loaded.wait(40):
                    raise RuntimeError("WebView2 load timeout")
                for _ in range(80):
                    value = window.evaluate_js("window.result")
                    if value:
                        outcome.append(value); return
                    time.sleep(.25)
                raise RuntimeError("WebView2 export timeout")
            except Exception as exc:
                outcome.append({"ok": False, "error": str(exc)})
            finally:
                window.destroy()
        try:
            webview.start(check, gui="edgechromium", debug=False, private_mode=True)
        finally:
            server.shutdown(); server.server_close()
        assert outcome and outcome[0].get("ok") and outcome[0].get("confirmed"), outcome
        assert outcome[0]["sha256"] == EXPECTED and outcome[0]["bytes"] == len(TEXT.encode()), outcome
        assert (out / "webview-test.gcode").read_bytes() == TEXT.encode()
        original = (ROOT / "PROGRAMA/web/testes-universais/labirinto.stl").read_bytes()
        assert outcome[0]["stl"] and outcome[0]["stlHash"] == hashlib.sha256(original).hexdigest()
        assert (out / "labirinto.stl").read_bytes() == original
        print("WebView2 actual HTTP G-code + STL export: verified files and hashes")


if __name__ == "__main__":
    if sys.platform != "win32":
        raise SystemExit("Windows-only WebView2 smoke")
    main()
