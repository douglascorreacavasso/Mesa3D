"""CAIN consultative Mesa3D UI regression using exact app hook + static isolated modules.
No printing server, real project files, host profile, device or external network.
The full-page responsive test separately verifies the real toolbar reachability.
"""
from pathlib import Path
import json, mimetypes, re
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

WEB = Path(__file__).resolve().parents[1] / 'PROGRAMA' / 'web'
app = (WEB / 'app.js').read_text(encoding='utf8')
index = (WEB / 'index.html').read_text(encoding='utf8')
button = re.search(r'<button\b[^>]*data-tool="cainAssembly"[^>]*>.*?</button>', index, re.S)
hook = re.search(r'function abrirCainMontagem\(\)\{.*?\n\}', app, re.S)
assert button and hook and 'tools.cainAssembly=abrirCainMontagem;' in app
assert 'href="cain-mesa.css"' in index and 'href="printer-discovery.css"' in index

HTML = """<!doctype html><meta charset="utf-8">
<link rel="stylesheet" href="/estilo.css"><link rel="stylesheet" href="/cain-mesa.css">
<div style="padding:10px;height:100vh;overflow:auto">""" + button.group(0) + """
<button id="close-fixture">Fechar laboratório de ensaio</button><section id="fixture-modal"></section></div>
<script type="module">
const modal=document.getElementById('fixture-modal');
let onClose=null;
function janela(title,markup,close){ modal.innerHTML=markup;onClose=close;return modal; }
const tools={};
""" + hook.group(0) + """
tools.cainAssembly=abrirCainMontagem;
document.querySelector('[data-tool="cainAssembly"]').onclick=tools.cainAssembly;
document.getElementById('close-fixture').onclick=()=>{onClose?.();modal.replaceChildren()};
window.fixtureReady=true;
</script>"""

def check():
    api, offsite, errors = [], [], []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(headless=True)
        context = browser.new_context(viewport={'width':1180,'height':666},
                                      service_workers='block')
        def intercept(route):
            u = urlparse(route.request.url)
            if u.netloc != 'mesa-cain.test':
                offsite.append(u.netloc)
                return route.abort()
            if u.path.startswith('/api/'):
                api.append((route.request.method,u.path))
                return route.abort()
            if u.path == '/':
                return route.fulfill(status=200,content_type='text/html; charset=utf-8',body=HTML)
            f = (WEB / u.path.lstrip('/')).resolve()
            if f.is_relative_to(WEB.resolve()) and f.is_file() and f.suffix in ('.mjs','.js','.css','.svg'):
                typ = 'text/javascript; charset=utf-8' if f.suffix in ('.mjs','.js') else (mimetypes.guess_type(f.name)[0] or 'text/plain')
                return route.fulfill(status=200,content_type=typ,body=f.read_bytes())
            return route.fulfill(status=404,body='')
        context.route('**/*',intercept)
        page = context.new_page()
        page.on('pageerror',lambda e:errors.append(str(e)))
        try:
            page.goto('http://mesa-cain.test/')
            page.wait_for_function('window.fixtureReady===true')
            page.locator('[data-tool="cainAssembly"]').click()
            page.locator('#cmMethod').wait_for()
            assert page.locator('#cmMethod').input_value()=='native', 'DFS padrão alterado'
            assert page.locator('#cmMethod option[value="adaptive"]').count()==1
            page.locator('#cmRun').click()
            page.wait_for_function("document.querySelector('#cmResults').querySelectorAll('.cm-card').length===2",timeout=30000)
            assert '2 sequências' in page.locator('#cmStatus').inner_text()
            assert page.locator('#cmMethod').input_value()=='native'
            page.locator('#cmFixture').select_option('blocked')
            page.locator('#cmRun').click()
            page.wait_for_function("document.querySelector('#cmStatus').textContent.startsWith('Abstenção')",timeout=30000)
            assert page.locator('#cmResults .cm-card').count()==0
            key='mesa3d-cain-neural-abstract-v2'
            labels=page.evaluate("(key)=>JSON.parse(localStorage.getItem(key)).examples.map(e=>e.y)",key)
            guard=page.evaluate("(key)=>JSON.parse(localStorage.getItem(key)).neural.state.functionalGuard",key)
            assert labels==[1,1,0] and guard is None, (labels,guard)
            page.locator('#close-fixture').click()
            assert page.locator('#cainMesaHost').count()==0
            assert not api and not offsite and not errors,(api,offsite,errors)
            print(json.dumps({'real_module_host':'PASS','default':'native_dfs','positive':2,'blocked':0,'cold_labels':labels,'weights_promoted':False,'api_calls':api,'external_requests':offsite,'page_errors':errors}))
        finally:
            context.close();browser.close()

if __name__=='__main__': check()
