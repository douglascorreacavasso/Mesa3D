"""Real desktop web UI against synthetic HTTP responses; no device or server operations."""
import base64, json, threading
from functools import partial
from http.server import ThreadingHTTPServer, SimpleHTTPRequestHandler
from pathlib import Path
from playwright.sync_api import sync_playwright, expect
ROOT=Path(__file__).resolve().parents[1]; WEB=ROOT/'PROGRAMA'/'web'
CAT=json.loads((WEB/'preview-data.json').read_text(encoding='utf-8'))
MODELS=json.loads((WEB/'testes-universais'/'catalogo.json').read_text(encoding='utf-8'))
STL=(WEB/'testes-universais'/MODELS[0]['arquivo']).read_bytes()
PNG=base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mP8/x8AAwMCAO+jR6kAAAAASUVORK5CYII=')
PREFIX='/saida/scan3d_foto_'+'a'*32+'/foto3d.stl'
VIDEO='/saida/scan3d_video_'+'b'*32+'/escaneado.stl'
VIDEO_PNG='/saida/scan3d_video_'+'b'*32+'/preview_yaw0.png'
class Quiet(SimpleHTTPRequestHandler):
    def log_message(self,*args): pass
with ThreadingHTTPServer(('127.0.0.1',0),partial(Quiet,directory=str(WEB))) as server:
    thread=threading.Thread(target=server.serve_forever,daemon=True);thread.start();base=f'http://127.0.0.1:{server.server_port}'
    try:
        with sync_playwright() as pw:
            browser=pw.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
            page=browser.new_page(viewport={'width':1384,'height':772});calls=[];errors=[]
            page.on('pageerror',lambda e:errors.append(str(e)))
            page.add_init_script("window.MESA_LOCAL_SERVER=true; try{localStorage.setItem('imp3d_tour_visto','1')}catch{}")
            def intercept(route):
                path=route.request.url.removeprefix(base); method=route.request.method
                if path in (PREFIX,VIDEO):
                    calls.append((method,path));route.fulfill(status=200,body=STL,content_type='application/octet-stream');return
                if path==VIDEO_PNG:
                    route.fulfill(status=200,body=PNG,content_type='image/png');return
                if not path.startswith('/api/'):route.continue_();return
                calls.append((method,path)); status=200
                if path=='/api/perfis': val=CAT['profiles']
                elif path=='/api/ajustes_perfil':
                    q=route.request.post_data_json; val=CAT['adjustments'][json.dumps([q['impressora'],q['impressao'],q['filamento']],ensure_ascii=False,separators=(',',':'))]
                elif path=='/api/estado': val={'versao':'3.3B','scan3d':True,'scan3d_foto':True,'scan3d_video':True}
                elif path=='/api/impressoras': val={'portas_sistema':[],'serial':[],'conectado':{}}
                elif path=='/api/foto3d':
                    q=route.request.post_data_json; assert q['imagem'].startswith('data:image/png;base64,') and q['altura_mm']==100
                    val={'arquivos':{'stl':PREFIX},'recorte':'data:image/png;base64,'+base64.b64encode(PNG).decode(),'experimental':True}
                elif path=='/api/video3d':
                    q=route.request.post_data_json; assert q['video'].startswith('data:video/') and q['formato']=='.avi' and q['altura_mm']==100 and q['volta_graus']==360
                    val={'arquivos':{'stl':VIDEO,'preview':VIDEO_PNG},'relatorio':{'quadros_amostrados':24},'experimental':True}
                else: status=403;val={'erro':'Rotas de hardware e outras operações não disponíveis nesta fixture.'}
                route.fulfill(status=status,content_type='application/json',body=json.dumps(val))
            page.route('**/*',intercept);page.goto(base+'/index.html',wait_until='domcontentloaded')
            page.wait_for_function('window.IMP3D && window.IMP3D.S.perfis',timeout=25000)
            page.locator('#btExtras').click();page.locator('[data-extra="scan3d"]').click()
            expect(page.locator('#scanBuild')).to_be_enabled(timeout=15000)
            expect(page.locator('#scanAdd')).to_be_disabled()
            page.locator('#scanPhoto').set_input_files({'name':'fixture.png','mimeType':'image/png','buffer':PNG})
            page.locator('#scanBuild').click();expect(page.locator('#scanAdd')).to_be_enabled(timeout=15000)
            expect(page.locator('#scanPreview')).to_be_visible();assert page.evaluate('IMP3D.S.objetos.length')==0
            page.locator('#scanAdd').click();page.wait_for_function('IMP3D.S.objetos.length===1')
            assert page.evaluate('IMP3D.S.objetos[0].nome')=='Foto SCAN3D'
            assert calls.count(('POST','/api/foto3d'))==1 and calls.count(('GET',PREFIX))==1,calls
            page.locator('#btExtras').click();page.locator('[data-extra="scan3d"]').click()
            expect(page.locator('#scanBuild')).to_be_enabled(timeout=15000)
            page.locator('#scanMode').select_option('video');expect(page.locator('#scanRotationRow')).to_be_visible()
            page.locator('#scanPhoto').set_input_files({'name':'fixture.avi','mimeType':'video/x-msvideo','buffer':b'RIFF'+b'\x00'*4+b'AVI '})
            page.locator('#scanBuild').click();expect(page.locator('#scanAdd')).to_be_enabled(timeout=15000)
            expect(page.locator('#scanStatus')).to_contain_text('24 quadros analisados');assert page.evaluate('IMP3D.S.objetos.length')==1
            page.locator('#scanAdd').click();page.wait_for_function('IMP3D.S.objetos.length===2')
            assert page.evaluate('IMP3D.S.objetos.at(-1).nome')=='Vídeo SCAN3D'
            assert calls.count(('POST','/api/video3d'))==1 and calls.count(('GET',VIDEO))==1,calls
            allowed={'/api/ajustes_perfil','/api/foto3d','/api/video3d'}
            assert all(method!='POST' or path in allowed for method,path in calls),calls
            assert not errors,errors;print('PASS: foto e vídeo local mock HTTP + explicit click + actual STL; no physical POST',flush=True);browser.close()
    finally:server.shutdown();thread.join()
