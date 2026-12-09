from pathlib import Path
import subprocess,sys,time,urllib.request,os,tempfile
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]; shots=R/'docs/screenshots';shots.mkdir(parents=True,exist_ok=True)
with tempfile.TemporaryDirectory() as data:
 procs=[subprocess.Popen([sys.executable,'-m','http.server','8765','--bind','127.0.0.1'],cwd=R,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL),subprocess.Popen([sys.executable,'PROGRAMA/servidor.py'],cwd=R,env={**os.environ,'MESA3D_DATA':data},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)]
 try:
  for url in ['http://127.0.0.1:8765/','http://127.0.0.1:8862/api/estado']:
   for _ in range(50):
    try:urllib.request.urlopen(url,timeout=1).close();break
    except:time.sleep(.1)
   else:raise RuntimeError('Servidor indisponível: '+url)
  with sync_playwright() as p:
   b=p.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']);page=b.new_page(viewport={'width':1440,'height':900});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
   page.goto('http://127.0.0.1:8765/');page.frame_locator('#workbench').locator('#tela3d').wait_for();frame=page.frame_locator('#workbench');page.wait_for_timeout(2200);assert frame.locator('#tela3d').is_visible();assert page.locator('#desktop').is_visible();page.screenshot(path=shots/'01-portal-desktop.png');print('PASS portal desktop')
   page.locator('#download').click();page.locator('#status').get_by_text('Impossível',exact=False).wait_for();assert page.locator('#recommended').is_visible();page.screenshot(path=shots/'02-download.png');print('PASS download detection')
   for a in page.locator('#links a').all():assert urllib.request.urlopen('http://127.0.0.1:8765/'+a.get_attribute('href')).status==200
   print('PASS três arquivos de download')
   m=b.new_page(viewport={'width':390,'height':844},is_mobile=True,has_touch=True,user_agent='Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Mobile/15E148');m.goto('http://127.0.0.1:8765/');assert m.locator('#mobile').is_visible() and not m.locator('#desktop').is_visible();m.screenshot(path=shots/'03-mobile.png');print('PASS mobile')
   local=b.new_page(viewport={'width':1440,'height':900});local.on('pageerror',lambda e:errors.append(str(e)));local.goto('http://127.0.0.1:8862/');local.wait_for_timeout(1800);assert local.evaluate('window.MESA_LOCAL_SERVER===true && !window.MESA_PREVIEW');local.screenshot(path=shots/'04-bancada-local.png');print('PASS local sem modo demo')
   local.goto('http://127.0.0.1:8862/central.html');local.locator('#cc').wait_for();local.locator('#co').fill('[{"type":"sphere","center":[100,100,20],"radius":20}]');local.locator('#cc').click();assert 'sphere' in local.locator('#cr').inner_text();local.locator('#collision-lab').scroll_into_view_if_needed();local.screenshot(path=shots/'05-colisoes.png');print('PASS esfera na interface local')
   if errors:raise AssertionError(errors)
   b.close()
 finally:
  for pr in procs:pr.terminate();pr.wait(timeout=5)
