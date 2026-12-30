"""Real isolated gallery verification using the distributed web demo; no physical backend."""
import json, threading, tempfile, os
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
WEB=ROOT/'PROGRAMA'/'web'
MODELS=json.loads((WEB/'testes-universais'/'catalogo.json').read_text(encoding='utf-8'))
OUT=ROOT/'docs'/'browser-results'/'universal-gallery'
OUT.mkdir(parents=True,exist_ok=True)

class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass

with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(WEB))) as server:
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start()
    url=f'http://127.0.0.1:{server.server_port}/index.html?preview=1'
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(executable_path=os.environ.get('MESA3D_CHROMIUM_PATH') or None,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
            for compact,motion in [(False,'no-preference'),(True,'reduce')]:
                page=browser.new_page(viewport={'width':1180 if compact else 1440,'height':666 if compact else 900},reduced_motion=motion)
                errors=[];posts=[];page.on('pageerror',lambda e:errors.append(str(e)))
                page.on('request',lambda req:posts.append(req.url) if req.method=='POST' else None)
                page.add_init_script("try{localStorage.setItem('imp3d_tour_visto','1')}catch{}")
                page.goto(url,wait_until='domcontentloaded')
                page.wait_for_function('window.IMP3D && window.IMP3D.S.perfis',timeout=25000)
                # Simple mode intentionally compacts advanced tools. Follow the real UI, not a hidden control.
                expect(page.locator('#btUniversal')).to_be_hidden()
                page.locator('#practiceMore').click()
                expect(page.locator('#btUniversal')).to_be_visible()
                page.locator('#btUniversal').click()
                cards=page.locator('#testGallery .test-gallery-card')
                assert len(MODELS)==5
                expect(cards).to_have_count(len(MODELS),timeout=15000)
                page.wait_for_function('document.querySelectorAll("#testGallery [data-preview=ready]").length===5',timeout=25000)
                assert page.evaluate('IMP3D.S.objetos.length')==0,"Preview added objects without click"
                first=cards.evaluate_all("""els=>els.map(b=>{const c=b.querySelector('canvas'),a=c.getContext('2d').getImageData(0,0,c.width,c.height).data;return {id:b.dataset.testModel,tri:Number(b.dataset.triangles),pixels:a.filter((v,i)=>i%4===3&&v>0).length,frames:Number(c.dataset.frames),img:c.toDataURL()}})""")
                assert [x['id'] for x in first]==[m['id'] for m in MODELS]
                assert all(x['tri']>0 and x['pixels']>0 for x in first),first
                page.locator('#testGallery').screenshot(path=OUT/f'galeria-{motion}.png')
                page.wait_for_timeout(800)
                second=cards.evaluate_all("""els=>els.map(b=>{const c=b.querySelector('canvas');return [Number(c.dataset.frames),c.toDataURL()]})""")
                if motion=='reduce':
                    assert all(x['img']==y[1] and x['frames']==y[0] for x,y in zip(first,second)),'Reduced motion is not static'
                else:
                    assert all(x['img']!=y[1] and x['frames']<y[0] for x,y in zip(first,second)),'No animation'
                if not compact:
                    # Each preview uses full parsed geometry; verify exact triangle count/name after click.
                    for i,model in enumerate([m for m in MODELS if m.get('acao')!='configurar-moldura']):
                        card=page.locator('#testGallery [data-test-model="'+model['id']+'"]')
                        card.click()
                        page.wait_for_function('n=>IMP3D.S.objetos.length===n',arg=i+1,timeout=10000)
                        obj=page.evaluate("""()=>{const x=IMP3D.S.objetos.at(-1);return {nome:x.nome,tri:x.geo.index.count/3}}""")
                        assert obj=={'nome':model['nome'],'tri':first[i]['tri']},(obj,model)
                        assert page.locator('#modal').is_hidden()
                        before=page.evaluate('Number(document.querySelector("#testGallery canvas").dataset.frames)')
                        page.wait_for_timeout(250)
                        assert page.evaluate('Number(document.querySelector("#testGallery canvas").dataset.frames)')==before,'Animation persisted after modal close'
                        if i+1<4:
                            page.locator('#btUniversal').click()
                            page.wait_for_function('document.querySelectorAll("#testGallery [data-preview=ready]").length===5',timeout=25000)
                    page.screenshot(path=OUT/'quatro-modelos-na-mesa.png')
                    # Fifth card must configure the approved default without adding a scene object.
                    for dismiss in ('escape','close'):
                        page.locator('#btUniversal').click()
                        moldura=page.locator('#testGallery [data-test-model="moldura20"]')
                        moldura.scroll_into_view_if_needed()
                        expect(moldura).to_have_attribute('data-preview','ready',timeout=25000)
                        moldura.click()
                        expect(page.locator('#firstLayerDialog')).to_be_visible()
                        expect(page.locator('#modal')).to_be_hidden()
                        assert page.evaluate('IMP3D.S.objetos.length')==4
                        expect(page.locator('#flMode')).to_have_value('moldura20')
                        expect(page.locator('#flLayers')).to_have_value('25')
                        expect(page.locator('#flClose')).to_be_visible()
                        page.locator('#flBody').evaluate('(e)=>e.scrollTop=e.scrollHeight')
                        box=page.locator('#flClose').bounding_box()
                        assert box and 0<=box['x']<=1440-box['width'] and box['y']>=0 and box['y']+box['height']<=900
                        if dismiss=='escape':page.keyboard.press('Escape')
                        else:page.locator('#flClose').click()
                        expect(page.locator('#firstLayerDialog')).to_be_hidden()
                        expect(page.locator('#modal')).to_be_hidden()
                        expect(page.locator('#btUniversal')).to_be_focused()
                else:
                    page.locator('#modal .fechar').click()
                assert not posts,posts
                assert not errors,errors
                print('PASS',motion,[(x['id'],x['tri'],x['pixels']) for x in first],flush=True)
                page.close()
            browser.close()
    finally: server.shutdown();thread.join()
