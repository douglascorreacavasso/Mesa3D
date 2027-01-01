"""Native Mesa3D Prepare UI: real canvas clicks and transforms on synthetic cubes only.
No printer, serial, external network, G-code generation, heat, or production profile.
"""
import hashlib,json,os,re,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]
SHOTS=R/'docs'/'qa-precision';SHOTS.mkdir(parents=True,exist_ok=True)
def near(a,b,tol=.08):return abs(a-b)<=tol
def state(page):
 return page.evaluate("""()=>IMP3D.todosMeshes().map(m=>({id:m.userData.obj.id,p:m.position.toArray(),s:m.scale.toArray(),q:m.quaternion.toArray(),geo:Array.from(m.geometry.attributes.position.array),ix:Array.from(m.geometry.index.array),group:m.userData.editGroup||null}))""")
def move(page,x,y):
 for id,val in [('px',x),('py',y)]:
  a=page.locator('#blocoManip input[data-m="'+id+'"]');a.fill(str(val));a.press('Enter')
def click_point(page,x,y):
 at=page.evaluate("""([x,y])=>{let m=IMP3D.todosMeshes()[0],p=m.position.clone();m.geometry.computeBoundingBox();p.set(m.position.x+x,m.position.y+y,m.position.z+m.geometry.boundingBox.max.z+.00001);p.project(IMP3D.camera);let r=document.querySelector('#tela3d').getBoundingClientRect();return [r.left+(p.x+1)*r.width/2,r.top+(1-p.y)*r.height/2]}""",[x,y])
 page.mouse.click(*at)
def read_number(text):
 return float(re.search(r'([0-9]+,[0-9]+)',text).group(1).replace(',','.'))
def pick(page,indices):
 rows=page.locator('#listaObj tbody tr')
 for k,i in enumerate(indices):rows.nth(i).click(modifiers=['Control'] if k else [])
def open_place(page):
 page.locator('[data-tool="precisionPlacement"]').click();page.locator('#ppApply').wait_for()
def dismiss(page):page.keyboard.press('Escape')
def main():
 with tempfile.TemporaryDirectory(prefix='mesa-precision-ui-') as tmp:
  proc=subprocess.Popen([sys.executable,'PROGRAMA/servidor.py'],cwd=R,env={**os.environ,'MESA3D_DATA':tmp,'IMP3D_PORTA':'8879'},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   for _ in range(100):
    try:urllib.request.urlopen('http://127.0.0.1:8879/api/estado',timeout=1).close();break
    except OSError:time.sleep(.1)
   else:raise RuntimeError('Servidor Mesa3D não iniciou')
   with sync_playwright() as pw:
    browser=pw.chromium.launch(args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-background-networking'])
    page=browser.new_page(viewport={'width':1600,'height':1000});errors=[];physical=[];startup_profile=[];boot={'active':True}
    page.on('pageerror',lambda e:errors.append(str(e)))
    page.add_init_script("localStorage.setItem('imp3d_tour_visto','1');")
    def guard(route):
     url=route.request.url
     if not url.startswith('http://127.0.0.1:8879/'):route.abort();return
     if route.request.method=='POST':
      # Native startup resolves a profile by a pure POST lookup (PF.ajustes reads packaged defaults).
      # Only this exact read-only route is allowed during bootstrap; all other POSTs remain blocked.
      if boot['active'] and url=='http://127.0.0.1:8879/api/ajustes_perfil':startup_profile.append(url);route.continue_();return
      physical.append(url);route.abort();return
     route.continue_()
    page.route('**/*',guard)
    page.goto('http://127.0.0.1:8879/',wait_until='domcontentloaded');page.wait_for_function("window.MESA3D_READY===true&&window.IMP3D?.S?.perfis&&Object.keys(window.IMP3D.S.base||{}).length>0&&document.querySelector('#selFilamento').options.length>0");boot['active']=False
    page.locator('[data-tool="cube"]').click();page.wait_for_function('IMP3D.todosMeshes().length===1')
    page.locator('[data-view="topo"]').click();page.locator('[data-view="frame"]').click();page.wait_for_timeout(200)
    baseline=state(page)
    page.locator('[data-gizmo="precisao"]').click();page.locator('#pzClear').wait_for()
    click_point(page,-4,0);click_point(page,4,0)
    page.wait_for_function('document.querySelector("#pzResult").textContent.includes("ΔX")')
    assert near(read_number(page.locator('#pzResult').inner_text()),8,.12),page.locator('#pzResult').inner_text()
    page.locator('#pzMeasure').select_option('angle')
    click_point(page,4,0);click_point(page,0,0);click_point(page,0,4)
    page.wait_for_function('document.querySelector("#pzResult").textContent.includes("°")')
    assert near(read_number(page.locator('#pzResult').inner_text()),90,1.0)
    page.locator('#pzMeasure').select_option('circle');page.locator('#pzTolerance').fill('0.2')
    for x,y in ((4,0),(0,4),(-4,0),(0,-4)):click_point(page,x,y)
    circle=page.locator('#pzResult').inner_text();page.screenshot(path=SHOTS/'precisao-circulo.png')
    assert 'Ø' in circle and 'amostras coerentes' in circle,circle
    assert near(read_number(circle),8,.3),circle
    page.locator('#pzMeasure').select_option('distance');page.locator('#pzSnap').select_option('vertex')
    page.locator('#pzRadius').fill('2.0')
    click_point(page,-9,-9);click_point(page,9,9)
    txt=page.locator('#pzResult').inner_text()
    assert 'ΔX' in txt and near(read_number(txt),28.284,.05),txt
    page.screenshot(path=SHOTS/'precisao-snap.png')
    assert state(page)==baseline,'measure/snap modified the mesh'
    page.locator('#pzSnap').select_option('off');click_point(page,0,0);click_point(page,0,0)
    assert 'repetido' in page.locator('#pzResult').inner_text()
    page.locator('#pzClear').click();assert '0 ponto' in page.locator('#pzCount').inner_text()
    page.locator('[data-gizmo="precisao"]').click()
    # Adding primitives uses native arrange; finish creating all four before explicit placement.
    for _ in range(3):page.locator('[data-tool="cube"]').click()
    for i,(x,y) in enumerate(((25,25),(55,60),(105,100),(180,180))):
     pick(page,[i]);move(page,x,y)
    before=state(page)
    assert len(before)==4 and all(near(a['p'][0],x) and near(a['p'][1],y) for a,(x,y) in zip(before,((25,25),(55,60),(105,100),(180,180)))),[(a['id'],a['p']) for a in before]
    pick(page,[0,1,2]);open_place(page)
    page.locator('#ppAxis').select_option('x');page.locator('#ppWhich').select_option('min');page.locator('#ppAnchor').select_option(index=0)
    page.screenshot(path=SHOTS/'alinhamento-previa.png')
    assert page.locator('#ppApply').is_enabled(),(page.locator('#ppResult').inner_text(),page.locator('#ppMoves').inner_text(),[(a['id'],a['p']) for a in before])
    page.locator('#ppApply').click();after=state(page)
    assert all(near(s['p'][0],25) for s in after[:3]),after
    assert after[3]==before[3]
    for x,y in zip(before,after):assert x['geo']==y['geo'] and x['ix']==y['ix'] and x['s']==y['s'] and x['q']==y['q']
    page.locator('[data-acao="desfazer"]').click();assert state(page)==before
    page.locator('[data-acao="refazer"]').click();assert state(page)==after
    page.locator('[data-acao="desfazer"]').click();assert state(page)==before
    pick(page,[0,1,2]);open_place(page);page.locator('#ppMode').select_option('distribute')
    page.locator('#ppAxis').select_option('x');assert page.locator('#ppApply').is_enabled(),page.locator('#ppResult').inner_text();page.locator('#ppApply').click();after2=state(page)
    assert near(after2[1]['p'][0],65) and near(after2[0]['p'][0],25) and near(after2[2]['p'][0],105),after2
    assert after2[3]==before[3]
    page.locator('[data-acao="desfazer"]').click();assert state(page)==before
    pick(page,[0,1,2]);open_place(page);page.locator('#ppMode').select_option('distribute')
    page.locator('#ppGap').fill('200');assert page.locator('#ppApply').is_disabled()
    dismiss(page);assert state(page)==before
    # Explicit 0.1mm grid step moved only selected unit; a no-op leaves history unchanged.
    pick(page,[0]);move(page,25.14,25)
    before_grid=state(page);open_place(page);page.locator('#ppMode').select_option('grid');page.locator('#ppStep').fill('0.1')
    assert page.locator('#ppApply').is_enabled(),page.locator('#ppResult').inner_text();page.locator('#ppApply').click();after_grid=state(page)
    assert near(after_grid[0]['p'][0],25.1,.001);assert after_grid[1:]==before_grid[1:]
    page.locator('[data-acao="desfazer"]').click();assert state(page)==before_grid
    # Group selected as one rigid unit: grid operation preserves member spacing and untouched objects.
    pick(page,[0,1]);page.locator('#selectionGroup').click();group_before=state(page)
    assert group_before[0]['group'] and group_before[0]['group']==group_before[1]['group']
    open_place(page);page.locator('#ppMode').select_option('grid');page.locator('#ppStep').fill('0.1')
    assert page.locator('#ppApply').is_enabled(),page.locator('#ppResult').inner_text();page.locator('#ppApply').click();group_after=state(page)
    assert near(group_before[1]['p'][0]-group_before[0]['p'][0],group_after[1]['p'][0]-group_after[0]['p'][0],.000001)
    assert group_after[2:]==group_before[2:] and group_after[0]['p']!=group_before[0]['p']
    page.locator('[data-acao="desfazer"]').click();assert state(page)==group_before
    # Simulate a selection changed by another native callback while the modal was open.
    pick(page,[0]);open_place(page);page.locator('#ppMode').select_option('grid');page.locator('#ppStep').fill('0.1')
    assert page.locator('#ppApply').is_enabled(),page.locator('#ppResult').inner_text();page.evaluate('IMP3D.selecionar(IMP3D.todosMeshes()[2])')
    page.locator('#ppApply').click();assert any(x in page.locator('#ppResult').inner_text() for x in ('mudou','alterada'));assert state(page)==group_before
    dismiss(page)
    assert not errors,errors
    # Only the packaged-profile read at bootstrap may use POST; geometry actions call no server command.
    assert not physical,physical
    print('Read-only profile bootstrap requests:',len(startup_profile))
    print('PASS native geometry: distance, angle, circle, hit snap, duplicate, clear, align, undo/redo, distribution, bounds, grid; geometry and non-selected unchanged.')
    browser.close()
  finally:proc.terminate();proc.wait(timeout=10)
if __name__=='__main__':main()
