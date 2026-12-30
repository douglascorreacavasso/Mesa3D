"""Browser QA of the real discovery strip. Every request is intercepted; no hardware/server."""
import json
import re
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/"PROGRAMA"/"web"
WORK=ROOT/"docs"/"detection-results"
WORK.mkdir(parents=True,exist_ok=True)
MARKUP=(WEB/"index.html").read_text(encoding="utf-8")
STRIP=MARKUP[MARKUP.index('<div id="detectorImpressora"'):MARKUP.index('<!-- detector-end -->')].strip()
HTML="""<!doctype html><meta charset="utf-8"><link rel="stylesheet" href="/estilo.css"><link rel="stylesheet" href="/printer-discovery.css">
<header id="topo"><div id="topoDir">"""+STRIP+"""<button class="bt-topo">Salvar sessão</button></div></header><main></main>
<script type="module">
import {mountDetection,requestInventory} from '/printer-discovery.mjs';
window.reviewed=[];window.detector=mountDetection({root:document.getElementById('detectorImpressora'),request:requestInventory,openPanel:port=>window.reviewed.push(port),interval:60000});
</script>"""

def check(browser,width,height,mode):
    page=browser.new_page(viewport={"width":width,"height":height})
    calls=[]; errors=[]
    page.on("pageerror", lambda error:errors.append(str(error)))
    inventory={"portas_sistema":[{"porta":"COM7","nome":"Ponte CH340","provavel":""}] if mode=="candidate" else [],"conectado":{}}
    def intercept(route):
        path=route.request.url.removeprefix("http://mesa.test")
        if path.startswith("/api/"):
            calls.append((route.request.method,path))
            data=(inventory if path=="/api/impressoras" else {"suportado":True,"dispositivos":[{"nome":"Ponte CH340","status":"Error"}]})
            route.fulfill(status=200,content_type="application/json",body=json.dumps(data))
        elif path=="/":
            route.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML)
        elif path in ("/estilo.css","/printer-discovery.css","/printer-discovery.mjs","/octoprint-local.mjs"):
            route.fulfill(status=200,content_type=("text/javascript; charset=utf-8" if path.endswith(".mjs") else "text/css; charset=utf-8"),body=(WEB/path[1:]).read_text(encoding="utf-8"))
        else:
            route.abort()
    page.route("**/*",intercept)
    try:
        page.goto("http://mesa.test/")
        page.locator("#detectorImpressora[data-state='"+mode+"']").wait_for()
        assert calls==[("GET","/api/impressoras")],calls
        assert page.locator("#mdDetectProgress").get_attribute("value")=="2"
        button=page.get_by_role("button",name="Detectar impressora",exact=True)
        assert button.is_visible()
        box=button.bounding_box()
        assert 0<=box["x"] and box["x"]+box["width"]<=width
        strip=page.locator("#detectorImpressora").bounding_box()
        assert strip["height"]<=40,strip
        assert page.locator("#topoDir #detectorImpressora").count()==1
        assert not page.locator("#mdDetectPopover").is_visible()
        header_before=page.locator("#topo").bounding_box()["height"]
        button.click()
        page.locator("#detectorImpressora[data-state='"+mode+"']").wait_for()
        assert page.locator("#mdDetectPopover").is_visible()
        assert page.locator("#topo").bounding_box()["height"]==header_before
        assert calls==[("GET","/api/impressoras"),("GET","/api/impressoras")],calls
        if mode=="candidate":
            assert "firmware ainda não confirmado" in page.locator("#mdDetectState").inner_text()
            page.get_by_role("button",name="Sim, revisar conexão").click()
            assert page.evaluate("window.reviewed")==["COM7"]
            assert calls==[("GET","/api/impressoras"),("GET","/api/impressoras")],calls
            assert not page.locator("#mdDetectPopover").is_visible()
        else:
            page.get_by_role("button",name="Sim, está ligada — busca profunda").click()
            page.get_by_text("PnP encontrou",exact=False).wait_for()
            assert calls==[("GET","/api/impressoras"),("GET","/api/impressoras"),("GET","/api/deteccao/pnp"),("GET","/api/impressoras")],calls
            assert page.locator("#mdDetectProgress").get_attribute("value")=="3"
        assert not errors,errors
        page.screenshot(path=str(WORK/f"{mode}-{width}x{height}.png"))
        print(mode,width,height,"OK; GETs simulados:",calls)
    finally:
        page.close()

if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        try:
            for size in [(900,600),(1180,666),(1440,900)]:
                for mode in ("candidate","none"):
                    check(browser,*size,mode)
        finally:
            browser.close()
