"""Real native Mesa3D UI entry points, grouped controls, and controller selection.
All API writes are intercepted; the only simulated allowed action is a mode selection.
Never acquires a printer, sends G-code, heats, moves, or starts a physical job.
"""
import json,os,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
BASE='http://127.0.0.1:8883'
SHOTS=ROOT/'docs'/'qa-print-panel-sections'
SHOTS.mkdir(parents=True,exist_ok=True)
VIEWPORTS=[(900,600),(1100,700),(1400,866),(1920,1046)]
GROUPS={
 'monitor':['ipMonitorCanvas','ipViewNote'],
 'connection':['ipOwnerReview','ipOwnerReleased','ipPorta','ipBaud','ipProcurar','ipConectar','ipDesconectar','ipReviewProfile','ipDetected'],
 'profile':['ipProfileStatus','ipDims','ipProfile','ipLoadedMaterial','ipConfirmMaterial','ipMaterialInfo','ipMaterialStatus','ipChangeMaterial'],
 'calibration':['ipIdentify','ipQualify','ipPostFlash','ipHomed','ipFree','ipExtrude','ipFlowYes','ipFlowNo','ipTests','ipCalibrarMesa','ipRecovery'],
 'diagnostics':['ipEstado','ipCmd','ipEnviarCmd','ipLog'],
}
ALWAYS=['ipMainState','ipMainNote','ipMainProgress','ipMainFile','ipETA','ipElapsed','ipPercent','ipImprimir','ipPausar','ipContinuar','ipCancelar','ipEmerg','ipWarnings','ipScanProgress','ipScanPhase','ipGuide']

def run(width,height):
 with tempfile.TemporaryDirectory(prefix='mesa-print-sections-fixture-') as tmp:
  global BASE
  port=8883+VIEWPORTS.index((width,height))*10
  BASE=f'http://127.0.0.1:{port}'
  server_log=Path(tmp)/'fixture-server.log'
  log_handle=server_log.open('wb')
  p=subprocess.Popen([sys.executable,'-u','PROGRAMA/servidor.py'],cwd=ROOT,env={**os.environ,'MESA3D_DATA':tmp,'IMP3D_PORTA':str(port)},stdout=log_handle,stderr=subprocess.STDOUT)
  try:
   for _ in range(150):
    if p.poll() is not None:raise RuntimeError('fixture exited before readiness')
    try:urllib.request.urlopen(BASE+'/api/estado',timeout=1).close();break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('fixture startup failed')
   with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking'])
    page=browser.new_page(viewport={'width':width,'height':height});errors=[];writes=[];unexpected=[]
    boot={'active':True};owner={'active':False,'unavailable':False,'hold_inventory':False};pending_inventory=[];confirm_mode={'accept':False};s={'conectado':False,'imprimindo':False,'pausado':False,'linha':0,'total':0,'fase_usb':'ociosa','info':{},'log':[]}
    browser_events=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:browser_events.append(('console',m.type,m.text[:500])) if m.type in ('error','warning') else None)
    page.on('requestfailed',lambda r:browser_events.append(('requestfailed',r.url,r.failure)))
    page.on('response',lambda r:browser_events.append(('response',r.status,r.url)) if r.status>=400 else None)
    page.on('dialog',lambda d:d.accept() if confirm_mode['accept'] else d.dismiss())
    page.add_init_script("localStorage.setItem('imp3d_tour_visto','1');")
    def reply(route,data,status=200):route.fulfill(status=status,content_type='application/json',body=json.dumps(data))
    def guard(route):
     url=route.request.url
     if not url.startswith(BASE+'/'):unexpected.append(url);route.abort();return
     path=url[len(BASE):].split('?')[0]
     if route.request.method=='POST':
      if boot['active'] and path=='/api/ajustes_perfil':route.continue_();return
      payload=route.request.post_data_json
      if path=='/api/usb-direto/selecionar':
       writes.append((path,payload))
       if payload!={'ativo':True,'confirmado':True,'octoprint_liberado':True} or s['conectado'] or s['imprimindo']:unexpected.append((path,payload));route.abort();return
       owner['active']=True;reply(route,{'ativo':True,'estado':s});return
      unexpected.append((path,payload));route.abort();return
     if path=='/api/situacao':reply(route,s);return
     if path=='/api/usb-direto/status':reply(route,{'erro':'fixture owner unavailable'} if owner['unavailable'] else {'ativo':owner['active'],'estado':s,'aviso':'fixture'},503 if owner['unavailable'] else 200);return
     if path=='/api/octoprint/status':reply(route,{'mode':False,'telemetry':{'state':'not_enabled'},'queue':[]});return
     if path=='/api/impressoras':
      if owner['hold_inventory']:pending_inventory.append(route);return
      reply(route,{'serial':[],'portas_sistema':[{'porta':'COM7','descricao':'Fixture'}],'rede':[],'conectado':{}});return
     if path=='/api/parada/estado':reply(route,{'state':'inactive','message':'fixture'});return
     if path=='/api/impressao/visualizacao':reply(route,{'available':False,'reason':'Fixture sem G-code'});return
     route.continue_()
    page.route('**/*',guard)
    page.goto(BASE+'/',wait_until='domcontentloaded')
    try:page.wait_for_function("window.MESA3D_READY===true&&window.IMP3D?.S?.perfis&&Object.keys(window.IMP3D.S.base||{}).length>0&&document.querySelector('#selFilamento').options.length>0",timeout=90000)
    except Exception:
     print('bootstrap failure',width,height,errors,unexpected,page.evaluate("()=>({ready:window.MESA3D_READY,perfis:!!window.IMP3D?.S?.perfis,base:Object.keys(window.IMP3D?.S?.base||{}).length,filamentos:document.querySelector('#selFilamento')?.options.length,webgl:document.querySelector('#falha3d')?.textContent,document:document.readyState})"),browser_events[-40:],flush=True)
     page.screenshot(path=SHOTS/f'bootstrap-{width}.png');raise
    boot['active']=False
    page.locator('#btExtras').click();page.locator('[data-extra=impressora]').click()
    page.wait_for_function("document.querySelector('#ipOwnerState').textContent.includes('não selecionado')")
    assert page.locator('#ipTab-connection').get_attribute('aria-selected')=='true'
    assert page.locator('#ipPanel-connection').is_visible() and page.locator('.ipDesk').count()==1
    for key in ALWAYS+[x for ids in GROUPS.values() for x in ids]:
     assert page.locator('#'+key).count()==1,key
    page.evaluate("()=>window.__panelRef=document.querySelector('.ipDesk')")
    for group,ids in GROUPS.items():
     page.locator('#ipTab-'+group).click()
     assert page.evaluate("()=>window.__panelRef===document.querySelector('.ipDesk')")
     assert page.locator('#ipTools .ipSection:not([hidden])').count()==1,group
     assert page.locator('#ipTab-'+group).get_attribute('aria-selected')=='true'
     assert page.locator('#ipPanel-'+group).is_visible()
     for key in ids:
      assert page.locator('#ipPanel-'+group+' #'+key).count()==1,(group,key)
     assert page.locator('#ipImprimir').is_visible() and page.locator('#ipImprimir').is_disabled()
     assert page.locator('#ipPausar').is_visible() and page.locator('#ipCancelar').is_visible()
     assert page.locator('#ipPanel-'+group).evaluate("(e)=>e.scrollWidth<=e.clientWidth+2"),(width,height,group)
     page.screenshot(path=SHOTS/f'{width}-{group}.png') if width==1400 else None
    page.locator('#ipTab-connection').click()
    page.locator('#ipTab-connection').focus();page.keyboard.press('ArrowRight')
    assert page.locator('#ipTab-profile').get_attribute('aria-selected')=='true'
    assert page.locator('#ipTab-profile').evaluate('(e)=>document.activeElement===e')
    page.locator('#ipProfile').check();page.keyboard.press('Tab');page.locator('#ipTab-calibration').click()
    page.locator('#ipTab-connection').click();page.locator('#ipReviewProfile').click()
    assert page.locator('#ipPanel-profile').is_visible() and page.locator('#ipProfile').is_checked()
    assert not writes and not unexpected
    page.locator('#ipTab-connection').click()
    # Keep passive inventory in flight while testing controller selection; this read-only
    # GET must not intermittently swallow clicks or authorize physical activity.
    with page.expect_request(lambda r:r.url==BASE+'/api/impressoras' and r.method=='GET',timeout=15000):
     owner['hold_inventory']=True
    assert page.locator('#ipOwnerReview').is_enabled()
    # No controller selection without release checkbox and affirmative confirmation.
    page.locator('#ipOwnerReview').click();assert 'liberou a porta' in page.locator('#aviso').inner_text()
    assert page.locator('#ipProcurar').is_disabled() and page.locator('#ipConectar').is_disabled()
    page.locator('#ipOwnerReleased').check();page.locator('#ipOwnerReview').click();assert not writes
    confirm_mode['accept']=True
    try:
     with page.expect_request(lambda r:r.url==BASE+'/api/usb-direto/selecionar' and r.method=='POST',timeout=30000):
      page.locator('#ipOwnerReview').click()
     page.wait_for_function("document.querySelector('#ipOwnerReview').textContent==='Liberar modo USB'",timeout=30000)
    except Exception:
     print('owner transition failure',width,height,errors,unexpected,writes,page.evaluate("()=>({owner:document.querySelector('#ipOwnerState')?.textContent,label:document.querySelector('#ipOwnerReview')?.textContent,disabled:document.querySelector('#ipOwnerReview')?.disabled,released:document.querySelector('#ipOwnerReleased')?.checked,notice:document.querySelector('#aviso')?.textContent})"),flush=True)
     page.screenshot(path=SHOTS/f'owner-{width}.png');raise
    assert page.evaluate("()=>window.__panelRef===document.querySelector('.ipDesk')")
    assert page.locator('#usbR9').is_hidden() and page.locator('#ipProcurar').is_enabled()
    assert len(writes)==1 and not unexpected and pending_inventory
    owner['hold_inventory']=False
    for route in pending_inventory:reply(route,{'serial':[],'portas_sistema':[{'porta':'COM7','descricao':'Fixture'}],'rede':[],'conectado':{}})
    owner['unavailable']=True
    page.wait_for_function("document.querySelector('#ipOwnerState').textContent.includes('não confirmado')")
    assert page.locator('#ipOwnerReview').is_disabled() and page.locator('#ipConectar').is_disabled() and page.locator('#ipProcurar').is_disabled()
    owner['unavailable']=False
    s.update(conectado=True,imprimindo=True,fase_usb='enviando',linha=1,total=5,arquivo='fixture.gcode',info={'porta':'COM7'},inicio=time.time()-5,sha256_usb='a'*64)
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Imprimindo'")
    page.locator('#ipTab-diagnostics').click()
    assert page.locator('#ipPausar').is_enabled() and page.locator('#ipCancelar').is_enabled()
    assert page.locator('#ipEnviarCmd').is_disabled() and page.locator('#ipImprimir').is_disabled()
    assert len(writes)==1 and not unexpected and not errors,(writes,unexpected,errors)
    print(json.dumps({'viewport':[width,height],'sections':5,'same_dom':True,'exclusive_panels':True,'owner_selection_mock':1,'physical_posts':0,'guarded_in_print':True}),flush=True)
    page.close();browser.close()
  except Exception:
   log_handle.flush()
   print('fixture server tail',server_log.read_bytes()[-8000:].decode('utf-8','replace'),flush=True)
   raise
  finally:
   if p.poll() is None:
    p.terminate()
    try:p.wait(timeout=20)
    except subprocess.TimeoutExpired:p.kill();p.wait(timeout=10)
   log_handle.close()
if __name__=='__main__':
 if len(sys.argv)==3:
  size=(int(sys.argv[1]),int(sys.argv[2]));assert size in VIEWPORTS
  run(*size)
 else:
  for width,height in VIEWPORTS:
   subprocess.run([sys.executable,'-B',str(Path(__file__).resolve()),str(width),str(height)],check=True,timeout=210)
