"""Navigation regression in real Chromium; no physical API or printer."""
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1]/'PROGRAMA'/'web'
PAGES=('manual.html','gerencia.html','conhecimento.html','ferramentas-gcode.html','central.html','/distribuicao/')
def run():
    for file in PAGES[:-1]:
        assert 'data-mesa-return' in (ROOT/file).read_text(encoding='utf-8'), file
    fixture='<body><input id="workbench" value="preserved"><link rel="stylesheet" href="/estilo.css">'+''.join(f'<button data-mesa-page="{p}">{p}</button>' for p in PAGES)+'<script type="module">import {mountInternalPages} from "/internal-pages.mjs";mountInternalPages();window.ready=true;</script>'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,args=['--disable-background-networking','--disable-extensions'])
        page=browser.new_page(viewport={'width':1180,'height':666})
        def route(r):
            u=urlparse(r.request.url)
            if u.netloc!='mesa-nav.test':return r.fulfill(status=403,body='')
            if u.path in ('/','/index.html'):return r.fulfill(status=200,content_type='text/html',body=fixture)
            if u.path=='/internal-pages.mjs':return r.fulfill(status=200,content_type='text/javascript',body=(ROOT/'internal-pages.mjs').read_bytes())
            if u.path=='/estilo.css':return r.fulfill(status=200,content_type='text/css',body=(ROOT/'estilo.css').read_bytes())
            if u.path=='/manual.html':return r.fulfill(status=200,content_type='text/html',body=(ROOT/'manual.html').read_bytes())
            if u.path in ('/'+v for v in PAGES[:-1]) or u.path==PAGES[-1]:return r.fulfill(status=200,content_type='text/html',body='<a data-mesa-return href="/index.html">Voltar à Mesa</a>')
            return r.fulfill(status=404,body='')
        page.route('**/*',route)
        page.goto('http://mesa-nav.test/');page.wait_for_function('window.ready===true')
        page.locator('#workbench').fill('nova geometria em memória')
        for path in PAGES:
            page.locator(f'[data-mesa-page="{path}"]').click()
            dialog=page.locator('#mesaInternalDialog')
            dialog.wait_for(state='visible')
            assert page.url=='http://mesa-nav.test/'
            inner=page.frame_locator('#mesaInternalFrame')
            inner.locator('a[data-mesa-return]').wait_for(state='visible')
            assert page.locator('#mesaInternalBack').is_visible()
            inner.locator('a[data-mesa-return]').click()
            dialog.wait_for(state='hidden')
            assert page.locator('#workbench').input_value()=='nova geometria em memória'
        page.locator('[data-mesa-page="manual.html"]').click()
        page.locator('#mesaInternalBack').click()
        page.locator('#mesaInternalDialog').wait_for(state='hidden')
        page.locator('[data-mesa-page="manual.html"]').click()
        page.keyboard.press('Escape')
        page.locator('#mesaInternalDialog').wait_for(state='hidden')
        page.goto('http://mesa-nav.test/manual.html');page.locator('a[data-mesa-return]').click()
        page.wait_for_url('http://mesa-nav.test/index.html')
        browser.close()
        print('6 overlays + return, Escape, direct manual: PASS')
if __name__=='__main__':run()
