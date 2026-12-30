"""Real Chromium for dedicated OctoPrint receipt GUI; all requests mocked, no hardware."""
from pathlib import Path
from playwright.sync_api import sync_playwright
WEB=Path(__file__).resolve().parents[1]/'PROGRAMA'/'web'
HTML="""<!doctype html><meta charset="utf-8"><button id="btUniversal" onclick="window.MesaFirstLayerOpen('octoprint')">Abrir</button>
<script>
window.IMP3D={S:{aj:{bico:.4,filamento:1.75,temp_bico:200,temp_mesa:60,mesa:[235,235,280]}}};
window.calls=[];let state={estado:'sem_recibo'};
window.fetch=async(url,opt={})=>{
 const d=opt.body?JSON.parse(opt.body):null;calls.push({url,d});
 let r;
 if(url==='/api/octoprint/pos-flash/status')r={estado:'validada',id:'calib',rev:7,centro_logico_mm:[100,95]};
 else if(url==='/api/octoprint/primeira-camada')r={modo:'moldura20',preflight:{aprovado_estatico:true},resumo:{camadas:d.camadas,altura_mm:5,filamento_mm:2,gramas:.01},contorno_xy_mm:[[90,85],[110,85],[110,105],[90,85]],lado_mm:20,largura_linha_mm:.45,alturas_deposicao_mm:[.2,5],comprimento_total_mm:80,material:d.material,nome:'fixture.gcode',texto_gcode:'synthetic',recibo_octoprint:{id:'token',sha256:'hash'}};
 else if(url.endsWith('/enviar')){state={estado:'enviando',progresso_reportado:13};r=state;}
 else if(url.endsWith('/parar')){state={estado:'parada_solicitada',progresso_reportado:15};r=state;}
 else if(url.endsWith('/status'))r=state;
 else throw Error('Unexpected '+url);
 return new Response(JSON.stringify(r),{status:200,headers:{'Content-Type':'application/json'}});
};
</script><script src="/first-layer.js"></script>"""
def run():
 with sync_playwright() as pw:
  b=pw.chromium.launch(headless=True);p=b.new_page(viewport={'width':1180,'height':666})
  errors=[];p.on('pageerror',lambda e:errors.append(str(e)))
  def route(r):
   if r.request.url=='http://frameusb.test/':return r.fulfill(status=200,content_type='text/html; charset=utf-8',body=HTML)
   if r.request.url=='http://frameusb.test/first-layer.js':return r.fulfill(status=200,content_type='text/javascript; charset=utf-8',body=(WEB/'first-layer.js').read_bytes())
   return r.fulfill(status=403,body='')
  p.route('**/*',route);p.goto('http://frameusb.test/');p.locator('#btUniversal').click()
  p.locator('#flMat').select_option('PLA');p.locator('#flConfirm').check();p.locator('#flGenerate').click()
  p.locator('#flUsbPanel').wait_for(state='visible');assert not p.locator('#flUsbSend').is_enabled()
  assert p.locator('#flExport').is_enabled();assert not p.evaluate("calls.some(x=>x.url.endsWith('/enviar'))")
  for item in ('flUsbFlow','flUsbPlane','flUsbStopConfirm'):p.locator('#'+item).check()
  p.once('dialog',lambda d:d.dismiss());p.locator('#flUsbSend').click()
  assert not p.evaluate("calls.some(x=>x.url.endsWith('/enviar'))")
  p.once('dialog',lambda d:d.accept());p.locator('#flUsbSend').click()
  p.locator('#flUsbStop').wait_for(state='visible')
  p.locator('#flUsbStatus').filter(has_text='OctoPrint reporta impressão').wait_for()
  assert '13%' in p.locator('#flUsbStatus').inner_text()
  assert p.locator('#flUsbProgress').get_attribute('value')=='13'
  assert p.evaluate("calls.every(x=>x.url.startsWith('/api/octoprint/'))")
  d=p.evaluate("calls.find(x=>x.url.endsWith('/enviar')).d")
  assert set(d)=={'recibo_id','sha256','confirmado','fluxo_confirmado','nivelamento_confirmado','home_folga_confirmados','perfil_cartesiano_confirmado','parada_fisica_acessivel'}
  assert d['recibo_id']=='token' and d['sha256']=='hash' and all(v is True for k,v in d.items() if k not in ('recibo_id','sha256'))
  p.once('dialog',lambda d:d.accept());p.locator('#flUsbStop').click()
  p.wait_for_function("calls.some(x=>x.url.endsWith('/parar'))")
  assert not errors,errors;b.close()
  print('Receipt OctoPrint UI: generate/export, decline, explicit send, explicit stop PASS; all mock.')
if __name__=='__main__':run()
