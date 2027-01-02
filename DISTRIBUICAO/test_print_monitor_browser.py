"""Native send panel; fabricated controller states and projection. Every action is intercepted."""
import json,os,subprocess,sys,tempfile,time,urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright
R=Path(__file__).resolve().parents[1]
SHOTS=R/"docs"/"qa-print-monitor";SHOTS.mkdir(parents=True,exist_ok=True)
BASE="http://127.0.0.1:8879"
sys.path.insert(0,str(R/"PROGRAMA"))
import gcode_preflight as GP
def main():
 with tempfile.TemporaryDirectory(prefix="mesa-monitor-fixture-") as tmp:
  proc=subprocess.Popen([sys.executable,"PROGRAMA/servidor.py"],cwd=R,env={**os.environ,"MESA3D_DATA":tmp,"IMP3D_PORTA":"8879"},stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
  try:
   for _ in range(100):
    try:urllib.request.urlopen(BASE+"/api/estado",timeout=1).close();break
    except OSError:time.sleep(.1)
   else:raise RuntimeError("Mesa3D fixture did not boot")
   with sync_playwright() as pw:
    browser=pw.chromium.launch(args=["--use-gl=angle","--use-angle=swiftshader","--enable-unsafe-swiftshader","--disable-background-networking"])
    page=browser.new_page(viewport={"width":1400,"height":1000});errors=[];posts=[];reviews=[];unexpected=[];reads=[];boot={"active":True};fail={"status":False};profile_read={"allow":False}
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.on("dialog",lambda d:d.accept())
    page.add_init_script("localStorage.setItem('imp3d_tour_visto','1');")
    s={"conectado":True,"info":{"porta":"COM7","baud":250000,"firmware":"Marlin","firmware_conflito":False,"m115_ack":True,"firmware_declarado":"Marlin fixture 2.0","modelo":"BLU-3 V2","instancia_usb_sha256":"c"*64,"mesa_configurada":[235,235,280],"conexao_confirmada_em":time.time()-100},"imprimindo":True,"pausado":False,"pausa_confirmada":False,"fase_usb":"enviando","arquivo":"peca-fixture.gcode","inicio":time.time()-40,"linha":4,"total":12,"sha256_usb":"a"*64,"falta_s":91,"bico":"200/200","cama":"60/60","cancelamento_termico":{"confirmado":False,"detalhe":"Envio em andamento"},"log":["Fixture. Nenhum dispositivo."]}
    iden={"inicio":s["inicio"],"arquivo":s["arquivo"],"total":12,"porta":"COM7","sha256_usb":"a"*64}
    projection={"available":True,"identity":iden,"total":12,"physical_position_confirmed":False,"source_sha256":"a"*64,"sampled":False,
        "segments":[[1,0,0,0,0,0,0,2],[3,0,0,0,10,10,.3,0],[4,10,10,.3,30,10,.3,1],[6,30,10,.3,30,30,.3,1],[7,30,30,.3,10,30,.3,1],[8,10,30,.3,10,10,.3,1],[9,10,10,.3,10,10,.6,0],[10,10,10,.6,30,10,.6,1],[11,30,10,.6,30,30,.6,1],[12,0,0,0,0,0,0,3]]}
    def json_reply(route,data,status=200):route.fulfill(status=status,content_type="application/json",body=json.dumps(data))
    def guard(route):
     url=route.request.url;method=route.request.method
     if not url.startswith(BASE+"/"):unexpected.append(url);route.abort();return
     path=url[len(BASE):].split("?")[0]
     if method=="POST":
      if (boot["active"] or profile_read["allow"]) and path=="/api/ajustes_perfil":route.continue_();return
      payload=route.request.post_data_json
      if path=="/api/gcode/preflight":
       review=GP.audit(payload["gcode"],payload["mesa"]);reviews.append({"sha256":review["sha256"]});json_reply(route,review);return
      if path=="/api/pausar":
       posts.append((path,payload));s.update(pausado=bool(payload["sim"]),pausa_confirmada=False);json_reply(route,s);return
      if path=="/api/cancelar":
       posts.append((path,payload));s.update(imprimindo=False,pausado=False,pausa_confirmada=False,fase_usb="cancelado",cancelamento_termico={"confirmado":True,"detalhe":"Fixture: alvos zero reportados; não prova física."});json_reply(route,s);return
      unexpected.append((path,payload));route.abort();return
     if path=="/api/situacao":
      reads.append(path);json_reply(route,{"erro":"fixture sem comunicação"} if fail["status"] else s,503 if fail["status"] else 200);return
     if path=="/api/impressao/visualizacao":reads.append(path);json_reply(route,projection);return
     if path=="/api/impressoras":json_reply(route,{"serial":[],"portas_sistema":[{"porta":"COM7","descricao":"Fixture","instancia_usb_sha256":s["info"]["instancia_usb_sha256"]}],"rede":[],"conectado":s["info"] if s["conectado"] else {}});return
     if path=="/api/usb-direto/status":json_reply(route,{"ativo":True,"estado":s});return
     if path=="/api/parada/estado":json_reply(route,{"state":"inactive","message":"Fixture somente"});return
     if path=="/api/octoprint/status":json_reply(route,{"mode":False,"telemetry":{},"queue":[]});return
     route.continue_()
    page.route("**/*",guard)
    page.goto(BASE+"/",wait_until="domcontentloaded");page.wait_for_function("window.MESA3D_READY===true&&window.IMP3D?.S?.perfis&&Object.keys(window.IMP3D.S.base||{}).length>0&&document.querySelector(\'#selFilamento\').options.length>0");boot["active"]=False
    # Same native USB modal from actual Extras button (and Enviar handler).
    page.locator("#btExtras").click();page.locator('[data-extra="impressora"]').click()
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Imprimindo'")
    page.wait_for_function("document.querySelector('#ipMonitorCanvas').dataset.deposits==='1'")
    assert page.locator("#ipPanel-monitor").is_visible() and page.locator("#ipPanel-diagnostics").is_hidden()
    assert page.locator("#ipPausar").is_enabled() and page.locator("#ipContinuar").is_disabled() and page.locator("#ipImprimir").is_disabled()
    assert page.locator("#ipCancelar").is_enabled()
    assert "33,3" in page.locator("#ipPercent").inner_text()
    assert "~" in page.locator("#ipETA").inner_text()
    page.screenshot(path=SHOTS/"imprimindo.png")
    assert not posts and not unexpected,(posts,unexpected)
    s["linha"]=7
    page.wait_for_function("document.querySelector('#ipMonitorCanvas').dataset.deposits==='3'")
    assert page.locator("#ipMonitorCanvas").get_attribute("data-ack-ordinal")=="7"
    assert len([x for x in reads if x=="/api/impressao/visualizacao"])==1
    page.locator("#ipPausar").click()
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Pausando…'")
    assert page.locator("#ipContinuar").is_disabled()
    s.update(pausa_confirmada=True,fase_usb="pausado")
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Pausada'")
    assert page.locator("#ipPausar").is_disabled() and page.locator("#ipContinuar").is_enabled()
    assert page.locator("#ipETA").inner_text()=="—"
    page.screenshot(path=SHOTS/"pausada.png")
    s["fase_usb"]="enviando";page.locator("#ipContinuar").click()
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Imprimindo'")
    # Advanced safety/diagnostics retained and only shown on demand.
    page.locator("#ipTab-diagnostics").click();assert page.locator("#ipLog").is_visible();assert page.locator("#ipConectar").is_disabled();assert page.locator("#ipPanel-monitor").is_hidden()
    assert "200/200" in page.locator("#ipEstado").inner_text()
    page.locator("#ipTab-monitor").click()
    page.locator("#ipCancelar").click();page.wait_for_function("document.querySelector('#ipMainState').textContent==='Envio cancelado'")
    assert posts==[("/api/pausar",{"sim":True}),("/api/pausar",{"sim":False}),("/api/cancelar",{})],posts
    assert page.locator("#ipWarnings").is_visible()
    # Unknown/disconnect/error: no invented progress or automatic POST.
    fail["status"]=True
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Sem leitura confiável'")
    assert page.locator("#ipPercent").inner_text()=="—";assert page.locator("#ipMainProgress").get_attribute("value") is None
    assert page.locator("#ipPausar").is_disabled() and page.locator("#ipContinuar").is_disabled()
    page.screenshot(path=SHOTS/"sem-leitura.png")
    fail["status"]=False;s.update(conectado=False,imprimindo=False,fase_usb="erro",erro_envio="Fixture desconectada")
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Desconectada'")
    assert page.locator("#ipMonitorCanvas").is_hidden();assert page.locator("#ipETA").inner_text()=="—"
    # Reopen a different idle state. Native file-import path prepares a fabricated G-code only.
    s.update(conectado=True,imprimindo=False,fase_usb="controlador_concluiu",erro_envio="",linha=12,pausado=False,pausa_confirmada=False)
    page.wait_for_function("document.querySelector('#ipMainState').textContent==='Envio concluído'")
    page.locator("#modal .fechar").click()
    # Make the test operator select an actual PLA profile when needed.
    label=page.locator("#selFilamento option:checked").inner_text()
    if "PLA" not in label.upper():
     labels=page.locator("#selFilamento option").all_text_contents()
     target=next(x for x in labels if "PLA" in x.upper())
     profile_read["allow"]=True;page.locator("#selFilamento").select_option(label=target);page.wait_for_timeout(700);profile_read["allow"]=False
    q=page.evaluate("()=>({n:Number(IMP3D.S.aj.temp_bico),first:Number(IMP3D.S.aj.temp_bico_primeira),b:Number(IMP3D.S.aj.temp_mesa),mesa:IMP3D.S.aj.mesa})")
    s["info"]["mesa_configurada"]=q["mesa"]
    # No file is submitted to hardware. Only open a synthetic local preview.
    gc=f"G28\nG90\nM82\nM109 S{max(q['n'],q['first'])}\nM190 S{q['b']}\nG92 E0\nG0 X10 Y10 Z0.3 F1200\nG1 X30 E1\nG1 Y30 E2\nM104 S0\nM140 S0\nM84\n"
    page.locator("#btExtras").click()
    with page.expect_file_chooser() as fc:page.locator('[data-extra="abrirgcode"]').click()
    fc.value.set_files({"name":"arquivo-ficticio.gcode","mimeType":"text/plain","buffer":gc.encode()})
    page.wait_for_function("document.querySelector('#sliceSendState').textContent.includes('ainda não imprimindo')")
    assert page.locator("#btEnviar").is_enabled();page.screenshot(path=SHOTS/"fatiado.png")
    page.locator("#btEnviar").click()
    page.wait_for_function("document.querySelector('#ipPorta').value==='COM7'")
    assert page.locator("#ipBaud").input_value()=="250000"
    page.locator("#ipTab-connection").click();page.locator("#ipReviewProfile").click();page.locator("#ipProfile").check()
    page.wait_for_function("document.querySelector('#ipProfileStatus').dataset.ok==='true'")
    assert page.evaluate("JSON.parse(localStorage.getItem('mesa3d_usb_perfil_confirmado_v1')).identity.porta")=="COM7"
    page.locator("#modal .fechar").click();page.locator("#btEnviar").click()
    page.wait_for_function("document.querySelector('#ipProfileStatus').dataset.ok==='true'")
    assert page.locator("#ipProfile").is_checked()
    page.locator("#ipTab-profile").click()
    assert page.locator("#ipImprimir").is_disabled()
    page.locator("#ipLoadedMaterial").select_option("ABS");page.locator("#ipConfirmMaterial").check()
    assert page.locator("#ipImprimir").is_disabled();assert "difere" in page.locator("#ipMaterialStatus").inner_text()
    page.screenshot(path=SHOTS/"material-divergente.png")
    page.locator("#ipLoadedMaterial").select_option("PLA");page.locator("#ipConfirmMaterial").check()
    assert page.locator("#ipImprimir").is_enabled()
    page.screenshot(path=SHOTS/"perfil-confirmado.png")
    page.locator("#ipImprimir").click();page.wait_for_function("document.querySelector('#modal h3').textContent==='Confirmar envio'")
    assert "Filamento informado: PLA" in page.locator("#modal .modal-corpo").inner_text()
    assert "Bico:" in page.locator("#modal .modal-corpo").inner_text()
    assert "Pré-checagem estática" in page.locator("#modal .modal-corpo").inner_text()
    assert "SHA" in page.locator("#modal .modal-corpo").inner_text()
    assert len(reviews)==1
    page.locator('#modal [data-r="0"]').click()
    page.wait_for_function("document.querySelector('#ipProfileStatus')?.dataset.ok==='true'")
    # New identity invalidates prior confirmation; no write to the printer.
    s["info"]["instancia_usb_sha256"]="d"*64
    page.wait_for_function("document.querySelector('#ipProfileStatus').dataset.ok==='false'")
    assert page.locator("#ipImprimir").is_disabled()
    s["info"]["instancia_usb_sha256"]="c"*64;s["info"]["conexao_confirmada_em"]+=1
    page.wait_for_timeout(2300)
    assert page.locator("#ipProfileStatus").get_attribute("data-ok")=="false"
    assert page.locator("#ipImprimir").is_disabled()
    assert len(reviews)==1 and len(posts)==3 and not unexpected and not errors,(posts,unexpected,errors)
    print("PASS native USB panel:  one source GET, ACK 4→7 draws 1→3 deposits; paused gate; mocked native pause/resume/cancel only; stale/disconnect no fabricated progress; advanced preserved.")
    browser.close()
  finally:proc.terminate();proc.wait(timeout=10)
if __name__=="__main__":main()
