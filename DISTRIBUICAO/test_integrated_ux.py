"""Combined UX through real app entry point. All API calls are intercepted.
No printer, installed profile, actual slicing, serial device, or real project is used."""
import json,mimetypes,os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
WEB=Path(__file__).resolve().parents[1]/'PROGRAMA'/'web'
DATA=json.loads((WEB/'preview-data.json').read_text(encoding='utf8'))
OUT=Path(__file__).resolve().parents[1]/'docs'/'browser-results'/'integrated-ux'
OUT.mkdir(parents=True,exist_ok=True)
def run():
 with sync_playwright() as pw:
  browser=pw.chromium.launch(executable_path=os.environ.get('MESA3D_CHROMIUM_PATH') or None,headless=True,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
  try:
   for w,h in [(1180,666),(1920,1046)]:
    page=browser.new_page(viewport={'width':w,'height':h}); errors=[];calls=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    inventory={'portas_sistema':[{'porta':'COM7','nome':'fixture','provavel':''}],'conectado':{}}
    page.add_init_script("window.MESA_LOCAL_SERVER=true;try{localStorage.setItem('imp3d_tour_visto','1')}catch{}")
    def handler(r):
     request=r.request;url=urlparse(request.url); path=url.path
     if url.netloc!='localhost':return r.fulfill(status=403,body='')
     if path.startswith('/api/'):
      calls.append((request.method,path))
      if path=='/api/perfis':data=DATA['profiles']
      elif path=='/api/ajustes_perfil':
       q=request.post_data_json;key=json.dumps([q['impressora'],q['impressao'],q['filamento']],ensure_ascii=False,separators=(',',':'))
       data=DATA['adjustments'].get(key)
       if data is None:raise AssertionError('missing genuine demo profile '+key)
      elif path=='/api/impressoras':data=inventory
      elif path=='/api/estado':data={'versao':'fixture','scan3d':True}
      elif path=='/api/situacao':data={'conectado':False}
      elif path=='/api/prusa/status':data={'disponivel':True}
      elif path=='/api/sessao/status':data={k:{'available':False} for k in ('manual','manualPrevious','automatic','automaticPrevious')}
      elif path=='/api/pesquisa/fatiadores':data={'componentes_experimentais':[{'motor':'OrcaSlicer','materializado':True,'integridade_verificada':True},{'motor':'CuraEngine','materializado':False,'integridade_verificada':False}]}
      elif path=='/api/pesquisa/bancada':
       assert request.post_data_json.get('otimizar_trajetos') is True and len(request.post_data_json.get('pecas',[]))==1
       data={'resultados':[{'motor':'SCAN3D','candidato_estatico':True,'metricas':{'depositos':4},'segundos_lab':.1},{'motor':'SCAN3D','variante':'trajetos conservadores','candidato_estatico':True,'metricas':{'depositos':4},'segundos_lab':.1}],'automatico_envio':False,'validacao_fisica':False}
      elif path=='/api/pos-flash/status':data={'estado':'sem_sessao'}
      elif path=='/api/instalacao/catalogo':data={'pode_capturar':False,'dispositivo':{'conectada_fisicamente':False},'mesa3d':{'versao':'fixture','pode_encerrar':False},'referencias':[],'bloqueio_firmware':'Nenhum pacote aprovado'}
      else:return r.fulfill(status=403,content_type='application/json',body='{"erro":"API não permitida no teste"}')
      return r.fulfill(status=200,content_type='application/json',body=json.dumps(data,ensure_ascii=False))
     f=(WEB/(path.lstrip('/') or 'index.html')).resolve()
     if f.is_relative_to(WEB) and f.is_file():
      kind='text/javascript' if f.suffix in ('.js','.mjs') else mimetypes.guess_type(f.name)[0] or 'application/octet-stream'
      return r.fulfill(status=200,content_type=kind,body=f.read_bytes())
     return r.fulfill(status=404,body='')
    page.route('**/*',handler)
    try:
     page.goto('http://localhost/index.html',wait_until='domcontentloaded')
     page.wait_for_function("window.MESA3D_READY && window.IMP3D?.S?.aj?.altura_camada!==undefined",timeout=20000)
     page.locator('[data-tool="cube"]').click()
     stamp=page.evaluate('IMP3D.S.objetos[0].inst[0].uuid')
     assert not page.locator('#managerLink').is_visible() and not page.locator('#knowledgeLink').is_visible()
     assert page.locator('#btFirstLayer').count()==0
     page.locator('#mdDetectScan').click();page.locator('#mdDetectPopover').wait_for(state='visible')
     page.locator('#mdDetectDismiss').click()
     page.locator('#sessionMenuToggle').click();page.locator('#sessionMenu').wait_for(state='visible')
     page.locator('#restoreSession').wait_for(state='visible');assert not page.locator('#restoreSession').is_enabled()
     page.keyboard.press('Escape');page.locator('#sessionMenu').wait_for(state='hidden')
     toggle=page.locator('#btPainel');toggle.click();assert toggle.inner_text()=='→' and not page.locator('#lateral').is_visible()
     toggle.click();assert toggle.inner_text()=='←' and page.locator('#lateral').is_visible()
     assert not page.locator('#btManual').is_visible() # approved compact mode
     page.locator('#practiceMore').click()
     page.locator('#btManual').wait_for(state='visible')
     page.locator('#btManual').click();page.locator('#mesaInternalDialog').wait_for(state='visible')
     page.frame_locator('#mesaInternalFrame').locator('a[data-mesa-return]').wait_for(state='visible')
     page.locator('#mesaInternalClose').click();page.locator('#mesaInternalDialog').wait_for(state='hidden')
     assert page.evaluate('IMP3D.S.objetos[0].inst[0].uuid')==stamp
     page.locator('#installLocal').click();page.locator('#fwLibrary').wait_for(state='visible')
     assert not page.locator('#fwInstall').is_enabled()
     page.locator('#fwCatalog').click();page.locator('#fcEvaluate').wait_for(state='visible')
     page.locator('#fcBack').click();page.locator('#fwLibrary').wait_for(state='visible')
     page.locator('#modal .fechar').click();page.locator('#modal').wait_for(state='hidden')
     page.locator('#btUniversal').click();card=page.locator('[data-test-model="moldura20"]')
     card.wait_for(state='visible');card.click()
     page.locator('#firstLayerDialog').wait_for(state='visible')
     page.locator('#flClose').click();page.locator('#firstLayerDialog').wait_for(state='hidden')
     page.locator('#btExtras').click();page.locator('#menuExtras').wait_for(state='visible')
     specific=page.locator('[data-extra="pecas"]')
     assert specific.is_visible() # offline selected BLU3 profile, not a model claim
     page.locator('#btExtras').click()
     for model,expected,ack in [('BLU-3 V2',True,True),('Ender 3',False,True),('',False,False),('BLU-3 V1',False,True)]:
      inventory['conectado']={'porta':'COM7','modelo':model,'m115_ack':ack,'firmware_conflito':False,'firmware_origem':'M115:FIRMWARE_NAME'}
      page.locator('#mdDetectScan').click();page.locator('#mdDetectScan').wait_for(state='visible')
      page.wait_for_function("!document.getElementById('mdDetectScan').disabled")
      page.locator('#mdDetectDismiss').click();page.locator('#btExtras').click()
      assert specific.is_visible()==expected,(model,page.locator('#extrasCompatStatus').inner_text())
      page.locator('#btExtras').click()
     page.locator('#btExtras').click();page.locator('[data-extra="laboratorioFatiadores"]').click();page.locator('#slRun').wait_for(state='visible')
     page.get_by_text('OrcaSlicer: Componente materializado e integridade verificada').wait_for()
     assert ('POST','/api/pesquisa/bancada') not in calls
     page.locator('#slConservative').check();page.locator('#slRun').click()
     page.get_by_text('Comparação concluída. Resultados estáticos, nenhuma impressão.').wait_for()
     assert ('POST','/api/pesquisa/bancada') in calls
     page.locator('#modal .fechar').click();page.locator('#modal').wait_for(state='hidden')
     page.locator('#btDiagnostico').click();page.locator('#modal').wait_for(state='visible')
     page.get_by_text('Concluído · 2/2 verificações',exact=False).wait_for(timeout=10000)
     page.keyboard.press('Escape');page.locator('#modal').wait_for(state='hidden')
     assert page.evaluate('IMP3D.S.objetos[0].inst[0].uuid')==stamp
     assert all(method=='GET' or path in ('/api/ajustes_perfil','/api/pesquisa/bancada') for method,path in calls),calls
     assert not errors,errors
     page.screenshot(path=OUT/f'combined-{w}x{h}.png')
     print(f'Integrated {w}x{h}: PASS; all live requests simulated',flush=True)
    finally:page.close()
  finally:browser.close()
if __name__=='__main__':run()
