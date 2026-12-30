"""Real browser of session dropdown; all APIs/geometry simulated, no physical backend."""
from pathlib import Path
import re
from playwright.sync_api import sync_playwright
WEB=Path(__file__).resolve().parents[1]/'PROGRAMA'/'web'
source=(WEB/'index.html').read_text(encoding='utf8')
control=re.search(r'<div id="sessionControl".*?</div>',source,re.S).group()
menu=re.search(r'<div id="sessionMenu".*?id="sessionMenuStatus".*?</div>',source,re.S).group()
html='<!doctype html><link rel="stylesheet" href="/session-menu.css"><div style="width:200px;overflow:auto">'+control+'</div>'+menu+'<button id="outside" style="position:fixed;right:8px;bottom:8px">outside</button>'
fixture=r"""
async()=>{
 const {mountSessionMenu}=await import('/session-menu.mjs');
 window.calls=[];window.notices=[];window.answers=[];window.restored=[];
 let k=0;const none=()=>({available:false});
 window.meta={manual:none(),manualPrevious:none(),automatic:none(),automaticPrevious:none()};
 window.makeSave=(n=0,rev)=>({available:true,saved:1700000000,objects:n,...(rev?{revision:rev}:{})});
 window.fail=false;window.conflict=false;
 const api=async(path,d)=>{
   calls.push({path,d:d||null});
   if(path==='/api/sessao/status'){if(fail)throw Error('offline');return structuredClone(meta);}
   if(path==='/api/sessao'&&d){meta.manualPrevious=meta.manual;meta.manual=makeSave(d.objetos.length);return {ok:true};}
   if(path==='/api/autosave'&&d){if(conflict)return {ok:false,conflict:true};meta.automaticPrevious=meta.automatic;meta.automatic=makeSave(d.objetos.length,d.revision+1);return {ok:true,revision:d.revision+1};}
   throw Error('Unexpected or physical API '+path);
 };
 window.session=mountSessionMenu({api,encode:()=>({schema:1,objetos:[{id:++k}]}),restore:async path=>{restored.push(path);return true;},notice:(...x)=>notices.push(x),ask:msg=>{answers.push(msg);return window.answer!==false;},intervalMs:3600000});
}
"""
def run():
 with sync_playwright() as p:
    browser=p.chromium.launch(headless=True)
    try:
        page=browser.new_page(viewport={'width':1180,'height':700})
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        def route(r):
            path=r.request.url
            if path=='http://session.test/':return r.fulfill(status=200,content_type='text/html',body=html)
            for name,kind in [('session-menu.mjs','text/javascript'),('session-menu.css','text/css')]:
                if path=='http://session.test/'+name:return r.fulfill(status=200,content_type=kind,body=(WEB/name).read_bytes())
            return r.fulfill(status=403,body='')
        page.route('**/*',route);page.goto('http://session.test/');page.evaluate(fixture)
        assert page.locator('#sessionMenu').is_hidden()
        assert page.evaluate('calls.length')==0
        page.locator('#sessionMenuToggle').click()
        page.wait_for_function("document.querySelector('[data-status=manual]').textContent==='Nenhum ponto salvo.'")
        for name in ('restoreSession','previousSession','autoRecover','autoPrevious'):
            assert page.locator('#'+name).is_disabled()
        assert page.locator('#sessionMenu').is_visible()
        bb=page.locator('#sessionMenu').bounding_box()
        assert bb['x']>=0 and bb['x']+bb['width']<=1180 and bb['y']+bb['height']<=700,bb
        page.locator('#sessionSaveNow').click()
        page.wait_for_function("!document.querySelector('#restoreSession').disabled")
        assert page.locator('#previousSession').is_disabled()
        page.locator('#sessionSaveNow').click()
        page.wait_for_function("!document.querySelector('#previousSession').disabled")
        page.locator('#autoSession').click()
        page.wait_for_function("!document.querySelector('#autoRecover').disabled")
        assert page.locator('#autoPrevious').is_disabled()
        page.evaluate('session.tick()')
        page.wait_for_function("!document.querySelector('#autoPrevious').disabled")
        page.locator('#autoSession').click()
        page.wait_for_function("document.querySelector('#sessionAutoStatus').textContent.includes('desativado')")
        assert page.locator('#autoRecover').is_enabled()
        assert page.locator('#autoPrevious').is_enabled()
        page.locator('#autoPrevious').click()
        page.wait_for_function("document.querySelector('#sessionMenu').hidden")
        assert page.evaluate('restored')==['/api/autosave/anterior']
        page.locator('#sessionMenuToggle').click()
        page.wait_for_function("!document.querySelector('#autoRecover').disabled")
        page.evaluate('window.answer=false')
        page.locator('#autoSession').click()
        page.wait_for_function('answers.length===1')
        assert page.locator('#sessionControl').get_attribute('data-auto')=='false'
        page.evaluate('window.answer=true;window.conflict=true')
        page.locator('#autoSession').click()
        page.wait_for_function("document.querySelector('#sessionAutoStatus').textContent.includes('conflito')")
        page.keyboard.press('Escape')
        assert page.locator('#sessionMenu').is_hidden()
        page.evaluate('window.fail=true')
        page.locator('#sessionMenuToggle').click()
        page.wait_for_function("document.querySelector('#sessionMenuStatus').textContent.includes('Não foi possível')")
        for name in ('restoreSession','previousSession','autoRecover','autoPrevious'):
            assert page.locator('#'+name).is_disabled()
        page.locator('#outside').click()
        assert page.locator('#sessionMenu').is_hidden()
        assert not errors,errors
        assert page.evaluate("calls.every(x=>['/api/sessao/status','/api/sessao','/api/autosave'].includes(x.path))")
        print('PASS split save dropdown, real checkpoint gating, prior/auto restore, opt-in, conflict, error, viewport and Escape')
    finally:browser.close()
if __name__=='__main__':run()
