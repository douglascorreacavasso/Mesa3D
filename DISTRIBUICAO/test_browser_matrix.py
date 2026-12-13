"""Real browser clicks; fails on blocked navigation, WebGL failure or missing handlers."""
import os,sys,subprocess,time,tempfile,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];osname=os.environ.get('RUNNER_OS',sys.platform);browser=os.environ.get('MESA_BROWSER','chromium');shots=R/'docs'/'browser-results'/f'{osname}-{browser}';shots.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as data:
 p=subprocess.Popen([sys.executable,'PROGRAMA/servidor.py'],cwd=R,env={**os.environ,'MESA3D_DATA':data,'IMP3D_PORTA':'8877'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
 try:
  for _ in range(100):
   try:urllib.request.urlopen('http://127.0.0.1:8877/api/estado',timeout=1).close();break
   except OSError:time.sleep(.1)
  else:raise RuntimeError('Servidor não iniciou')
  with sync_playwright() as pw:
   opts={}
   if browser=='chromium':opts['args']=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']
   if browser=='firefox' and osname=='Linux':
    opts['firefox_user_prefs']={'webgl.force-enabled':True,'webgl.disabled':False}
    if os.environ.get('MESA_FIREFOX_XVFB')=='1':opts['headless']=False
   if os.environ.get('MESA_BROWSER_EXECUTABLE'):opts['executable_path']=os.environ['MESA_BROWSER_EXECUTABLE']
   b=getattr(pw,browser).launch(**opts);page=b.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.add_init_script("try { localStorage.setItem('imp3d_tour_visto','1'); } catch(e) {}")
   try:
    page.goto('http://127.0.0.1:8877/',wait_until='domcontentloaded')
    try:page.wait_for_function('window.IMP3D && window.IMP3D.S.perfis',timeout=20000)
    except Exception as exc:
     print('Falha de inicialização:', page.url, 'pageerrors:', errors, 'WebGL:', page.evaluate("""() => {try{return !!document.createElement('canvas').getContext('webgl2')}catch(e){return String(e)}}"""),flush=True)
     raise
    assert page.locator('#tela3d').is_visible();assert page.evaluate('!!document.querySelector("canvas")');page.screenshot(path=shots/'01-bancada.png')
    page.locator('[data-tool="cube"]').click();page.wait_for_function('IMP3D.todosMeshes().length===1');page.locator('[data-tool="sphere"]').click();page.wait_for_function('IMP3D.todosMeshes().length===2')
    page.locator('#btReferenceScale').click();page.locator('#refAxis').select_option('x');page.locator('#refCm').fill('1');page.locator('#refApply').click();page.wait_for_function('IMP3D.todosMeshes().every(m=>Math.abs(m.scale.x-0.5)<0.03)');page.screenshot(path=shots/'02-escala.png')
    page.locator('#btDeleteParts').click();page.locator('#partsList input').first.check();page.locator('#partsDelete').click();page.wait_for_function('IMP3D.todosMeshes().length===1');page.screenshot(path=shots/'03-exclusao.png')
    page.locator('#btUniversal').click();page.locator('#testModel').select_option('labirinto');page.locator('#testLoad').click();page.wait_for_function('IMP3D.todosMeshes().length===2');page.screenshot(path=shots/'04-labirinto.png')
    page.locator('#btUniversal').click();page.locator('#testPrusa').wait_for();page.screenshot(path=shots/'05-assistente.png');assert not errors,errors
    print('PASS cinco etapas visuais:',browser,osname)
   finally:
    try:page.screenshot(path=shots/'ultima.png')
    except Exception:pass
    (shots/'pageerrors.txt').write_text('\n'.join(errors),encoding='utf8');b.close()
 finally:p.terminate();p.wait(timeout=5)
