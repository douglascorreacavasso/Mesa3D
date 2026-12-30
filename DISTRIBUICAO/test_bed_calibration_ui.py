"""UI contract for guided bed calibration, using mock API and no physical backend."""
from pathlib import Path
from playwright.sync_api import sync_playwright

WEB=Path(__file__).resolve().parents[1]/'PROGRAMA'/'web'
HTML='''<!doctype html><html lang="pt-BR"><head><style>[hidden]{display:none!important}</style></head><body><main id="fixture"></main></body></html>'''
FIXTURE=r"""
async ({firmware})=>{
 const {openBedCalibration}=await import('/bed-calibration.mjs');
 window.calls=[];window.closeModal=null;window.legacy=0;
 const corners=['Frente esquerda','Frente direita','Fundo direita','Fundo esquerda'];
 let s={estado:'sem_sessao'};
 window.deferStep=false;window.resolveStep=null;
 const api=async(path,d)=>{
   window.calls.push({path,d:d||null});
   if(path==='/api/situacao')return {conectado:true,imprimindo:false,info:{porta:'COM7',firmware,mesa_configurada:[220,220,250]}};
   if(path!='/api/calibracao/acao')throw Error('Endpoint inesperado: '+path);
   if(d.acao==='status')return structuredClone(s);
   if(d.acao==='iniciar')s={id:'sessao',rev:0,estado:'em_andamento',modo:d.modo,cantos:[],referencias_xy_mm:[[10,10],[210,10],[210,210],[10,210]],leitura_mm:null};
   else{
     if(d.id!==s.id||d.rev!==s.rev)throw Error('revisao divergente');
     if(d.acao==='ler')s.leitura_mm=[10+s.cantos.length,20,6];
     else if(d.acao==='passo'){
       if(window.deferStep)await new Promise(resolve=>{window.resolveStep=resolve;});
       s.leitura_mm=[30,20,6];
     }
     else if(d.acao==='confirmar_canto'){
       s.cantos.push({canto:corners[s.cantos.length],observado_mm:s.leitura_mm});
       s.leitura_mm=null;
       if(s.cantos.length===4)s.estado='pronta';
     }
     else if(d.acao==='pausar')s.estado='pausada';
     else if(d.acao==='retomar')s.estado='em_andamento';
     else if(d.acao==='salvar'){s.estado='salva';s.arquivo='fixture.json';}
     else if(d.acao==='cancelar')s.estado='cancelada';
     else throw Error('Acao inesperada');
     s.rev++;
   }
   return structuredClone(s);
 };
 await openBedCalibration({janela:(_,html,close)=>{const root=document.querySelector('#fixture');root.innerHTML=html;window.closeModal=close;return root;},
   api,mesa:[220,220,250],preview:false,ask:()=>true,legacyExport:async()=>{window.legacy++;return 'fixture sem hardware';}});
}
"""


def run():
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True)
        try:
            for firmware in ('MKS Robin','Marlin'):
                page=b.new_page(viewport={'width':1180,'height':666})
                errors=[]
                page.on('pageerror',lambda e:errors.append(str(e)))
                def route(r):
                    if r.request.url=='http://bed-calibration.test/':
                        return r.fulfill(status=200,content_type='text/html',body=HTML)
                    if r.request.url=='http://bed-calibration.test/bed-calibration.mjs':
                        return r.fulfill(status=200,content_type='text/javascript',body=(WEB/'bed-calibration.mjs').read_bytes())
                    return r.fulfill(status=403,body='')
                page.route('**/*',route)
                page.goto('http://bed-calibration.test/')
                page.evaluate(FIXTURE,{'firmware':firmware})
                assert page.locator('#bcStart').is_disabled()
                for ident in ('bcPerfil','bcHome','bcClear','bcStops'):
                    page.locator('#'+ident).check()
                assert page.locator('#bcStart').is_enabled()
                assert page.locator('#bcMode option[value=ativo]').is_disabled()==(firmware!='Marlin')
                if firmware=='Marlin':
                    page.locator('#bcMode').select_option('ativo')
                    assert page.locator('#bcStart').is_disabled()
                    page.locator('#bcCartesian').check()
                page.locator('#bcStart').click()
                page.wait_for_function("document.querySelector('#bcCurrent').textContent.includes('1/4')")
                assert page.locator('#bcConfirm').is_disabled()
                if firmware=='MKS Robin':
                    assert not page.locator('#bcActive').is_visible()
                    for i in range(4):
                        page.locator('#bcRead').click()
                        page.wait_for_function("!document.querySelector('#bcVisual').disabled")
                        page.locator('#bcVisual').check()
                        page.locator('#bcConfirm').click()
                        page.wait_for_function(f"document.querySelector('#bcProgress').value==={i+1}")
                    page.locator('#bcSave').click()
                    page.wait_for_function("document.querySelector('#bcReport').textContent.includes('fixture.json')")
                    ops=page.evaluate("calls.filter(x=>x.d).map(x=>x.d.acao)")
                    assert ops==['status','iniciar']+['ler','confirmar_canto']*4+['salvar'],ops
                else:
                    assert page.locator('#bcActive').is_visible()
                    page.locator('#bcStep').select_option('20')
                    assert page.locator('[data-cal-axis=Z]').first.is_disabled()
                    page.evaluate("window.deferStep=true")
                    page.locator('[data-cal-axis=X][data-cal-dir=\"1\"]').click()
                    page.wait_for_function("!!window.resolveStep")
                    assert page.locator('[data-cal-axis=X]').first.is_disabled()
                    page.locator('#bcPause').click()
                    page.evaluate("window.resolveStep()")
                    page.wait_for_function("!document.querySelector('#bcResume').disabled")
                    ops=page.evaluate("calls.filter(x=>x.d).map(x=>x.d.acao)")
                    assert ops==['status','iniciar','passo','pausar'],ops
                    step=page.evaluate("calls.find(x=>x.d?.acao==='passo').d")
                    assert step["eixo"]=="X" and step["delta_mm"]==20 and step["confirmado"] is True
                    assert "linha" not in step
                    assert page.locator('#bcRead').is_disabled()
                assert not errors,errors
                page.close()
                print('PASS UI guardada',firmware)
        finally:
            b.close()
if __name__=='__main__':run()
