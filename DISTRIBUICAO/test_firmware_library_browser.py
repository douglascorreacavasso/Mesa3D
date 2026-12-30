"""Internal installation modal in real Chromium; all endpoints mocked."""
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/"PROGRAMA"/"web"
HTML="""<!doctype html><meta charset='utf-8'>
<link rel='stylesheet' href='/estilo.css'><link rel='stylesheet' href='/firmware-library.css'>
<button id='installLocal'>Instalação</button><div id='modal' hidden><div class='modal-caixa'><header><h3></h3></header><div class='modal-corpo'></div></div></div>
<script type='module'>
import {openFirmwareLibrary} from '/firmware-library-ui.mjs';
const modal=document.querySelector('#modal'),body=modal.querySelector('.modal-corpo');
window.calls=[];window.allow=false;window.reviewed=0;
const d={sessao:'token',pode_capturar:true,dispositivo:{porta:'COM7',conectada_fisicamente:true,firmware_declarado:'Robin_nano_v2.0.3.c',firmware_familia:'MKS Robin Nano',firmware_compatibilidade:'nao_homologada'},mesa3d:{versao:'3.3B',pode_encerrar:false},referencias:[{titulo:'Fabricante oficial',escopo:'Referência',motivo:'Não validado',url:'https://br.twotrees3d.com/pages/firmware-download'}],bloqueio_firmware:'Nenhum pacote aprovado'};
let closed;
document.querySelector('#installLocal').onclick=()=>openFirmwareLibrary({
 janela:(title,html,onclose)=>{if(closed)closed();closed=onclose;modal.hidden=false;modal.querySelector('h3').textContent=title;body.innerHTML=html;return body},
 closeWindow:()=>{modal.hidden=true;body.replaceChildren();if(closed)closed();},
 reviewConnection:()=>{window.reviewed+=1;},
 confirmAction:()=>window.allow,
 api:async(...args)=>{window.calls.push(args);return args[0].endsWith('catalogo')?d:{pasta:'Exportação simulada',arquivos:[{nome:'identidade.json',href:'/saida/Firmware_Configuracoes/20261229T235959Z-abcdef123456/identidade.json',sha256:'mock'}]};}
});
</script>"""
def check(browser,w,h):
    page=browser.new_page(viewport={"width":w,"height":h})
    def route(r):
        path=r.request.url.removeprefix("http://mesa.test")
        if path=="/":return r.fulfill(status=200,content_type="text/html; charset=utf-8",body=HTML)
        if path in ("/estilo.css","/firmware-library.css","/firmware-library-ui.mjs"):
            return r.fulfill(status=200,content_type="text/javascript; charset=utf-8" if path.endswith(".mjs") else "text/css; charset=utf-8",body=(WEB/path[1:]).read_text(encoding="utf-8"))
        return r.abort()
    page.route("**/*",route)
    errors=[];page.on("pageerror",lambda error:errors.append(str(error)))
    try:
        page.goto("http://mesa.test/")
        page.get_by_role("button",name="Instalação",exact=True).click()
        page.get_by_text("Robin_nano_v2.0.3.c",exact=False).wait_for()
        assert page.url=="http://mesa.test/"
        assert page.evaluate("window.calls")==[["/api/instalacao/catalogo"]]
        assert page.locator("#fwInstall").is_disabled()
        page.locator("#fwBackup").click()
        assert len(page.evaluate("window.calls"))==1
        page.evaluate("window.allow=true")
        page.locator("#fwBackup").click()
        page.get_by_text("Exportação simulada",exact=False).first.wait_for()
        assert page.evaluate("window.calls")[1]==["/api/instalacao/backup_config",{"porta":"COM7","sessao":"token","confirmado":True,"observacoes":{}}]
        assert page.locator("#fwExport a[download='identidade.json']").count()==1
        assert page.url=="http://mesa.test/"
        page.locator("#fwReview").click()
        assert page.evaluate("window.reviewed")==1 and not page.locator("#modal").is_visible()
        assert not errors,errors
        print(f"OK internal modal {w}x{h}, consent + export mock, no navigation")
    finally:
        page.close()
if __name__=="__main__":
    with sync_playwright() as pw:
        browser=pw.chromium.launch()
        try:
            for size in ((1180,666),(1440,900)):
                check(browser,*size)
        finally:
            browser.close()
