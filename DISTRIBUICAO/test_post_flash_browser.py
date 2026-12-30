"""Real Chromium of read-only post-flash survey; no physical backend."""
from pathlib import Path
from playwright.sync_api import sync_playwright
WEB=Path(__file__).resolve().parents[1]/'PROGRAMA'/'web'
HTML="""<!doctype html><main><button id="start">Abrir</button><section id="modal"></section></main><script type=module>
import {openPostFlash} from '/post-flash.mjs';
const body=document.querySelector('#modal');let points=[],state={estado:'sem_sessao'};window.calls=[];window.returned=false;
const xy=[[10,15,10],[190,15,10],[190,175,10],[10,175,10],[100,95,10]];
document.querySelector('#start').onclick=()=>openPostFlash({janela:(title,html)=>{body.innerHTML=html;return body;},openFrame:()=>window.returned=true,api:async(path,d)=>{
 calls.push({path,d});if(path.endsWith('/status'))return state;
 if(d.acao==='diagnosticar')state={estado:'medicao',id:'mock',rev:0,porta:'COM3',baud:250000,configuracao:{passos:{X:160,Y:160,Z:400,E:415},offset:{X:0,Y:0,Z:0}},pontos:[]};
 else if(d.acao==='registrar'){points.push({nome:'Ponto '+(points.length+1),logico_mm:xy[points.length]});state={...state,pontos:[...points],rev:points.length};}
 else if(d.acao==='registrar_altura_z')state={...state,segunda_altura_z:{logico_mm:[100,95,20],folga_fisica_mm:20},rev:6};
 else if(d.acao==='validar')state={...state,estado:'validada',centro_logico_mm:[100,95],eixos:{X:{coerente:true},Y:{coerente:true}}};
 return state;
}});
</script>"""
def run():
 with sync_playwright() as pw:
  browser=pw.chromium.launch(headless=True)
  page=browser.new_page(viewport={'width':1180,'height':666});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
  def route(r):
   url=r.request.url
   if url=='http://postflash.test/':return r.fulfill(status=200,content_type='text/html',body=HTML)
   if url=='http://postflash.test/post-flash.mjs':return r.fulfill(status=200,content_type='text/javascript',body=(WEB/'post-flash.mjs').read_bytes())
   return r.fulfill(status=403,body='')
  page.route('**/*',route);page.goto('http://postflash.test/');page.locator('#start').click()
  assert not page.locator('#pfSurvey').is_visible();page.locator('#pfRead').click();page.locator('#pfSurvey').wait_for(state='visible')
  for i in range(5):
   if i==4:page.locator('#pfGap1').fill('10')
   page.locator('#pfRecord').click();page.wait_for_function(f"document.querySelectorAll('#pfPoints li').length=={i+1}")
  page.locator('#pfGap2').fill('20');page.locator('#pfRecordZ').click();page.locator('#pfMeasure').wait_for(state='visible')
  page.locator('#pfPlane').check();page.locator('#pfX').fill('180');page.locator('#pfY').fill('160');page.locator('#pfZ').fill('280')
  page.locator('#pfValidate').click();page.locator('#pfFrame').wait_for(state='visible');page.locator('#pfFrame').click()
  assert page.evaluate('window.returned')
  calls=page.evaluate('window.calls');assert [x['d']['acao'] for x in calls if x.get('d')]==['diagnosticar']+['registrar']*5+['registrar_altura_z','validar'],calls
  assert not errors,errors;browser.close()
  print('Post-flash UI: explicit read, five physical observations, measure, return PASS')
if __name__=='__main__':run()
