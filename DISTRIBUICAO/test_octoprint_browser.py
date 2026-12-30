"""OctoPrint/USB exclusive routing through real app entry point. All API calls are intercepted.
No printer, installed profile, actual slicing, serial device, or real project is used."""
import json,mimetypes,os
from pathlib import Path
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright
WEB=Path(__file__).resolve().parents[1]/'PROGRAMA'/'web'
DATA=json.loads((WEB/'preview-data.json').read_text(encoding='utf8'))
OUT=Path(__file__).resolve().parents[1]/'docs'/'browser-results'/'octoprint-local'
OUT.mkdir(parents=True,exist_ok=True)
def run():
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True,args=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader'])
  try:
   for w,h in [(1180,666),(1920,1046)]:
    page=browser.new_page(viewport={'width':w,'height':h}); errors=[];calls=[]
    page.on('pageerror',lambda e:errors.append(str(e)))
    host={'servico_local':True,'identificado':True,'estado':'conectado','conexao_ativa':True,'propriedade_comprovada':True,'porta':'COM7','baud':250000,'conflito_potencial':True,'perfil_declarado':'BLU-3 V2','firmware_confirmado':False,'progresso_reportado':45.5,'estado_job':'Printing','estado_octoprint':'Printing','temperaturas':{'tool0':{'actual':200,'target':205}},'aviso':'Somente leitura'}
    inventory={'portas_sistema':[{'porta':'COM7','nome':'fixture','provavel':''}],'conectado':{},'octoprint':host}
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
      elif path=='/api/octoprint/status':data=host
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
     page.locator('#mdDetectScan').click();page.locator('#mdDetectPopover').wait_for(state='visible')
     page.locator('#mdDetectDetail').filter(has_text='OctoPrint está usando COM7').wait_for()
     page.locator('#mdDetectReview').click()
     page.locator('#ipPorta').wait_for(state='visible')
     page.locator('#ipHost').filter(has_text='USB direto nessa porta bloqueado.').wait_for()
     page.locator('#ipProcurar').click()
     assert ('POST','/api/procurar') not in calls
     page.locator('#ipProfile').check()
     page.locator('#ipConectar').click()
     assert ('POST','/api/conectar') not in calls
     page.locator('#ipOctoPrint').click()
     page.locator('#opHostState').wait_for(state='visible')
     page.get_by_text('45.5% reportado',exact=False).wait_for()
     page.get_by_text('Firmware físico NÃO confirmado',exact=False).wait_for()
     assert ('GET','/api/octoprint/status') in calls
     assert all(method=='GET' or path=='/api/ajustes_perfil' for method,path in calls),calls
     assert not errors,errors
     page.screenshot(path=OUT/f'octo-{w}x{h}.png')
     print(f'OctoPrint routing {w}x{h}: PASS, no serial or external requests',flush=True)
    finally:page.close()
  finally:browser.close()
if __name__=='__main__':run()
