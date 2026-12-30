import importlib.util,os,pathlib,shutil,sys,threading,json,urllib.request
from http.server import ThreadingHTTPServer
from playwright.sync_api import sync_playwright
root=pathlib.Path(os.environ['MESA_BESTIARIO_QA']);install=pathlib.Path(os.environ['MESA_BESTIARIO_BASE']); web=root/'PROGRAMA/web';data=root/'QA-DADOS';data.mkdir(exist_ok=True)
# Candidate shares read-only native backend code, never launches watcher or connection.
for f in (install/'web').rglob('*'):
    if f.is_file():
        dest=web/f.relative_to(install/'web')
        if not dest.exists():dest.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(f,dest)
for k,v in {'MESA3D_DATA':str(data),'IMP3D_GEP':str(data/'gep.sqlite'),'IMP3D_GEP_SCAN':str(data/'scan.sqlite'),'IMP3D_FORJA_GEP':str(data/'missing-gep'),'IMP3D_PORTA':'0'}.items():os.environ[k]=v
sys.path.insert(0,str(install));spec=importlib.util.spec_from_file_location('mesa3d_bestiario_qa',install/'servidor.py');serv=importlib.util.module_from_spec(spec);spec.loader.exec_module(serv)
serv.WEB=str(web);serv.aprender=lambda *a,**k:None
assert serv.CON.porta is None
report={}
with ThreadingHTTPServer(('127.0.0.1',0),serv.H) as srv:
    serv.PORTA=srv.server_address[1];base='http://127.0.0.1:'+str(serv.PORTA);threading.Thread(target=srv.serve_forever,daemon=True).start()
    def get(path):
        with urllib.request.urlopen(base+path,timeout=10) as res:return res.read()
    report['menu_conhecimento']=b'conhecimento.html' in get('/')
    before=json.loads(get('/api/conhecimento'))
    edge=pathlib.Path(os.environ['ProgramFiles(x86)'])/'Microsoft/Edge/Application/msedge.exe'
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=str(edge),headless=True,args=['--disable-extensions','--enable-unsafe-swiftshader','--use-angle=swiftshader'])
        page=browser.new_page(viewport={'width':1360,'height':1000});errors=[];posts=[];page.on('pageerror',lambda e:errors.append(str(e)))
        def route(r):
            if r.request.method!='GET':posts.append((r.request.method,r.request.url));r.abort()
            else:r.continue_()
        page.route('**/api/**',route)
        page.goto(base+'/conhecimento.html',wait_until='domcontentloaded')
        page.wait_for_function("document.querySelector('#bt-status').textContent.includes('61 cenários')")
        report['pagina_nativa']=True;report['casos_carregados']=page.locator('#bt-list details').count();assert report['casos_carregados']==61
        def chat(msg,typ):
            page.locator('#bt-q').fill(msg);page.locator('#bt-send').click()
            page.locator('.bt-reply').last.wait_for();assert page.locator('.bt-reply').last.get_attribute('data-tipo')==typ
        chat('O bico está alto e o filamento enrola','casos')
        assert page.locator('.bt-reply').last.get_by_text('Bico alto, linha arredondada e solta').count()>0
        chat('O bico raspou a mesa e arrancou tapete','critico')
        page.locator('#bt-follow').check();chat('PETG, na primeira camada','critico')
        chat('Qual a capital da França?','incerto')
        page.locator('#bt-biblioteca > summary').click();page.locator('#bt-search').fill('TPU');assert page.locator('#bt-list details').count()>=1
        page.locator('#bt-search').fill('');page.locator('#bt-cat').select_option('Segurança');assert page.locator('#bt-list details').count()>=4
        page.locator('#bt-cat').select_option('Todos')
        chat('Aumentei fluxo e 120% não resolveu, falta material','casos')
        page.locator('.bt-reply').last.get_by_text('Ajudou',exact=True).click();assert page.evaluate("JSON.parse(localStorage.getItem('Mesa3D.bestiario.feedback.v1')).length")==1
        assert 'não modifica a base' in page.locator('.bt-reply').last.inner_text().lower()
        page.locator('#bt-form').scroll_into_view_if_needed();page.screenshot(path=str(root/'prova-bestiario-nativo.png'),full_page=False)
        report.update(consultas=5,seguimento_critico=True,busca=True,feedback_nao_validado=True,erros_js=errors,posts_api=posts)
        assert not errors and not posts,report
        browser.close()
    after=json.loads(get('/api/conhecimento'));assert before==after;report['grafo_inalterado']=True
    assert serv.CON.porta is None;report['porta_fisica_nunca_aberta']=True
    srv.shutdown()
(root/'PROVA-BESTIARIO-HTTP.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8');print(json.dumps(report,ensure_ascii=True))
