"""Test native WebGL rails, geometric hit targets and explicit owner selection.
All controller calls intercepted; no physical I/O or start command."""
import json,os,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1];BASE='http://127.0.0.1:8881'
SHOTS=R/'docs'/'qa-tool-rails';SHOTS.mkdir(parents=True,exist_ok=True)
VIEWPORTS=[(900,600),(1100,700),(1180,666),(1400,866),(1920,1046)]
def run(width,height):
 with tempfile.TemporaryDirectory(prefix='mesa-rails-fixture-') as tmp:
  global BASE
  port=8881+VIEWPORTS.index((width,height))*10
  BASE=f'http://127.0.0.1:{port}'
  server_log=Path(tmp)/'fixture-server.log'
  log_handle=server_log.open('wb')
  p=subprocess.Popen([sys.executable,'-u','PROGRAMA/servidor.py'],cwd=R,env={**os.environ,'MESA3D_DATA':tmp,'IMP3D_PORTA':str(port)},stdout=log_handle,stderr=subprocess.STDOUT)
  try:
   for _ in range(150):
    if p.poll() is not None:raise RuntimeError('fixture exited before readiness')
    try:urllib.request.urlopen(BASE+'/api/estado',timeout=1).close();break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('fixture startup failed')
   with sync_playwright() as pw:
    b=pw.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking'])
    page=b.new_page(viewport={'width':width,'height':height});errors=[];posts=[];boot=True
    browser_events=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.on('console',lambda m:browser_events.append(('console',m.type,m.text[:500])) if m.type in ('error','warning') else None)
    page.on('requestfailed',lambda r:browser_events.append(('requestfailed',r.url,r.failure)))
    page.on('response',lambda r:browser_events.append(('response',r.status,r.url)) if r.status>=400 else None)
    s={'conectado':False,'imprimindo':False,'pausado':False,'linha':0,'total':0,'info':{},'log':[]}
    def reply(route,data):route.fulfill(status=200,content_type='application/json',body=json.dumps(data))
    def guard(route):
     url=route.request.url
     if not url.startswith(BASE+'/'):route.abort();return
     path=url[len(BASE):].split('?')[0]
     if route.request.method=='POST':
      if boot and path=='/api/ajustes_perfil':route.continue_();return
      posts.append(path);route.abort();return
     if path=='/api/situacao':reply(route,s);return
     if path=='/api/usb-direto/status':reply(route,{'ativo':False,'estado':s,'aviso':'fixture'});return
     if path=='/api/octoprint/status':reply(route,{'mode':False,'telemetry':{'state':'not_enabled'},'queue':[]});return
     if path=='/api/impressoras':reply(route,{'serial':[],'portas_sistema':[{'porta':'COM7','descricao':'Fixture'}],'rede':[],'conectado':{}});return
     if path=='/api/parada/estado':reply(route,{'state':'inactive','message':'fixture'});return
     route.continue_()
    page.route('**/*',guard);page.add_init_script("localStorage.setItem('imp3d_tour_visto','1');")
    page.goto(BASE+'/',wait_until='domcontentloaded')
    try:page.wait_for_function("window.MESA3D_READY===true&&window.IMP3D?.S?.perfis&&Object.keys(window.IMP3D.S.base||{}).length>0&&document.querySelector('#selFilamento').options.length>0",timeout=90000)
    except Exception:
     print('bootstrap failure',width,height,errors,posts,page.evaluate("()=>({ready:window.MESA3D_READY,perfis:!!window.IMP3D?.S?.perfis,base:Object.keys(window.IMP3D?.S?.base||{}).length,filamentos:document.querySelector('#selFilamento')?.options.length,webgl:document.querySelector('#falha3d')?.textContent,document:document.readyState})"),browser_events[-40:],flush=True);page.screenshot(path=SHOTS/f'bootstrap-{width}.png');raise
    boot=False
    # Real precision panel and tool hints. All boxes remain in the central cell.
    precision=page.locator('[data-gizmo=precisao]');precision.click()
    page.locator('#painelGizmo').wait_for(state='visible')
    precision.hover();page.locator('#railHint').wait_for(state='visible')
    assert 'Precisão' in page.locator('#railHint').inner_text()
    assert precision.get_attribute('title') is None
    assert precision.evaluate("(e)=>['none','normal'].includes(getComputedStyle(e,'::after').content)")
    def geometry():
     return page.evaluate("""()=>{const q=s=>document.querySelector(s),r=e=>e.getBoundingClientRect(),left=r(q('#barraGizmos')),right=r(q('#barraVista')),p=r(q('#painelGizmo')),t=r(q('#railHint'));const separated=x=>x.left>=left.right-1&&x.right<=right.left+1;const bad=[...document.querySelectorAll('#barraGizmos button,#barraVista button')].filter(e=>{const b=r(e);if(!b.width||!b.height)return true;const hit=document.elementFromPoint(b.x+b.width/2,b.y+b.height/2);return hit!==e&&!e.contains(hit);}).map(e=>e.getAttribute('aria-label'));return {panel:separated(p)&&p.top>=r(q('#selectionToolbar')).bottom-1,hint:separated(t),hintPointer:getComputedStyle(q('#railHint')).pointerEvents,bad,left:left.width,right:right.width,panelWidth:p.width,hintWidth:t.width,rects:{left:[left.left,left.right],right:[right.left,right.right],panel:[p.left,p.right],hint:[t.left,t.right]}};}""")
    result=geometry();assert result['panel'] and result['hint'] and result['hintPointer']=='none' and not result['bad'], (width,height,result)
    if width==1100:page.screenshot(path=SHOTS/'precisao-1100.png')
    # Camera gesture is real: named tooltip and actual pose change, no print action.
    iso=page.locator('[data-view=iso]');top=page.locator('[data-view=topo]')
    iso.click();before=page.evaluate('window.IMP3D.camera.position.toArray()')
    top.hover();assert 'Vista superior' in page.locator('#railHint').inner_text()
    result=geometry();assert result['hint'] and not result['bad'], (width,height,result)
    top.click();after=page.evaluate('window.IMP3D.camera.position.toArray()');assert before!=after
    if width==1100:page.screenshot(path=SHOTS/'camera-1100.png')
    # Native modal never falsely claims connected Octo or starts physical activity.
    page.locator('#btExtras').click();page.locator('[data-extra=impressora]').click()
    page.wait_for_function("document.querySelector('#ipOwnerState').textContent.includes('não selecionado')")
    assert page.locator('#ipOwnerReview').is_visible()
    assert page.locator('#ipTab-connection').get_attribute('aria-selected')=='true' and page.locator('.ipView').is_hidden()
    if width==1400:page.screenshot(path=SHOTS/'controlador-1400.png')
    page.locator('#ipOwnerReview').scroll_into_view_if_needed();owner=page.locator('#ipOwnerReview').bounding_box();assert owner['y']>=0 and owner['y']+owner['height']<=height,(width,height,owner)
    assert page.locator('#ipPanel-connection').is_visible()
    assert page.locator('#ipProcurar').is_disabled() and page.locator('#ipConectar').is_disabled()
    assert page.locator('#ipBaud').input_value()==''
    page.locator('#ipOwnerReview').click();assert page.locator('#ipPanel-connection').is_visible() and page.locator('#usbR9').is_hidden()
    assert 'Selecionar USB direto'==page.locator('#ipOwnerReview').inner_text()
    assert page.locator('#aviso').is_visible() and 'liberou a porta' in page.locator('#aviso').inner_text()
    assert not posts and not errors,(posts,errors)
    print(json.dumps({'viewport':[width,height],'geometry':result,'camera_changed':True,'owner_link':True,'physical_posts':0}),flush=True)
    page.close();b.close()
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
