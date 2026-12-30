(()=>{'use strict';
const el=id=>document.getElementById(id),dlg=el('usbR9');if(!dlg)return;
let data=null,mode=false,busy=false,ranges=[];
const msg=t=>el('usbR9Msg').textContent=String(t||'');
async function api(route,body){const r=await fetch(route,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,cache:'no-store'});const d=await r.json();if(!r.ok||d.erro)throw Error(d.erro||'Falha HTTP');return d}
const project=()=>window.MESA_OCTO_PROJECT?.()||{perfil:'',arquivo:null,fluxo:[]};
function render(d){data=d;mode=d.ativo===true;const s=d.estado||{},t=s.telemetria||{},f=s.fase_usb||'ociosa';el('usbR9Mode').textContent=mode?'Liberar modo USB':'Selecionar USB direto';el('usbR9Mode').disabled=!!s.conectado||!!s.imprimindo;el('usbR9Open').disabled=!mode;el('usbR9Pause').disabled=!mode||!s.imprimindo;el('usbR9Pause').textContent=s.pausado?'Retomar':'Pausar';el('usbR9Cancel').disabled=!mode||!s.imprimindo;el('usbR9Emergency').disabled=!mode||!s.imprimindo;el('usbR9Cal').disabled=!mode||!s.conectado||!!s.imprimindo;el('usbR9Feedback').disabled=!mode||!s.sha256_usb||!!s.imprimindo;
 el('usbR9Connection').textContent=s.conectado?(s.info?.porta||'Conectada')+' • '+(s.info?.firmware||'sem identidade'):'Desconectada';el('usbR9Phase').textContent=f;el('usbR9File').textContent=s.arquivo||'-';el('usbR9Temp').textContent=(s.bico||'-')+' / cama '+(s.cama||'-');el('usbR9Progress').value=s.total?100*(s.linha||0)/s.total:0;el('usbR9Lines').textContent=(s.linha||0)+'/'+(s.total||0)+' ACK de linhas • camada '+(s.camada??'-');el('usbR9Quality').textContent=s.qualidade_fisica||'não avaliada';el('usbR9Heat').textContent=s.cancelamento_termico?.detalhe||'Sem confirmação térmica';el('usbR9QualityHistory').textContent=(d.quality_history||[]).slice(-5).map(x=>x.arquivo+' • '+x.resultado+' • '+x.fase_controlador).join('\n');
 el('usbR9CalRef').textContent=d.calibration?.[project().perfil]?.referencia_logica_mm??'-';el('usbR9Profile').textContent=project().perfil||'Selecione perfil';
 if(s.erro_envio)msg(s.erro_envio);else if(!busy)msg(d.aviso);
}
async function refresh(){try{render(await api('/api/usb-direto/status'))}catch(e){msg(e.message)}}
const doIt=async(fn)=>{if(busy)return;busy=true;try{await fn()}catch(e){msg(e.message)}finally{busy=false;refresh()}};
el('btUsbNative').onclick=()=>{dlg.showModal();ranges=structuredClone(project().fluxo||[]);flowRender();refresh()};
window.MESA_USB_DIRECT_MODE=()=>mode;window.MESA_USB_DIRECT_OPEN=()=>el('btUsbNative').click();
el('usbR9Close').onclick=()=>dlg.close();
el('usbR9Mode').onclick=()=>doIt(async()=>{if(!mode&&!el('usbR9Released').checked)throw Error('Confirme que OctoPrint/outro controlador liberou a porta e não reconectará.');if(!confirm(mode?'Liberar opção USB direto?':'Selecionar Mesa3D como único controlador USB? Não abrirá a porta.'))return;render(await api('/api/usb-direto/selecionar',{ativo:!mode,confirmado:true,octoprint_liberado:el('usbR9Released').checked}))});
el('usbR9Open').onclick=()=>{dlg.close();window.MesaPrinterReview?.()};
el('usbR9Pause').onclick=()=>doIt(async()=>{const s=data?.estado;if(s?.pausado&&!confirm('Retomar o envio após confirmar segurança?'))return;await api('/api/pausar',{sim:!s?.pausado})});
el('usbR9Cancel').onclick=()=>doIt(async()=>{if(confirm('Cancelar? Movimentos já enfileirados ainda podem continuar até a confirmação.')){const r=await api('/api/parada/cancelar',{target:'usb'});msg(r.message)}});
el('usbR9Emergency').onclick=()=>doIt(async()=>{if(confirm('Solicitar M112 de emergência? Pode exigir reinicialização; confirme parada e temperatura no painel físico.'))await api('/api/emergencia',{})});
el('usbR9Cal').onclick=()=>doIt(async()=>{if(!el('usbR9Gauge').checked)throw Error('Confirme calibre conhecido, bico e mesa frios, superfície íntegra, homing/zero lógico nesta superfície e posicionamento manual sem pressão.');const r=await api('/api/usb-direto/calibracao-z',{perfil:project().perfil,espessura:Number(el('usbR9GaugeMM').value),confirmado:true,calibre_conhecido:true,bico_frio:true,superficie_integra:true,homing_confirmado:true,superficie:el('usbR9Surface').value});msg('Leitura lógica registrada: '+r.referencia_logica_mm+' mm. Não é sensor absoluto.')});
el('usbR9CalApply').onclick=()=>{try{const p=project().perfil,ref=data?.calibration?.[p],z=ref?.referencia_logica_mm;if(ref?.superficie!==el('usbR9Surface').value||!el('usbR9Gauge').checked)throw Error('Colete nova leitura nesta superfície e confirme homing.');if(!Number.isFinite(z))throw Error('Colete a referência primeiro.');if(confirm('Aplicar somente ao próximo fatiamento?'))window.MESA_OCTO_Z(p,z)}catch(e){msg(e.message)}};
function flowRender(){el('usbR9Flow').textContent=ranges.map(x=>x.de+'–'+x.ate+' : '+x.fluxo+'%').join(' | ')||'Sem faixas'}
el('usbR9FlowAdd').onclick=()=>{const de=Number(el('usbR9From').value),ate=Number(el('usbR9To').value),fluxo=Number(el('usbR9FlowPct').value);if(!Number.isInteger(de)||!Number.isInteger(ate)||de<1||ate<de||ate>4000||fluxo<50||fluxo>150||ranges.length>=20||ranges.some(x=>de<=x.ate&&ate>=x.de))return msg('Faixa inválida ou sobreposta.');ranges.push({de,ate,fluxo});ranges.sort((a,b)=>a.de-b.de);flowRender()};
el('usbR9FlowClear').onclick=()=>{ranges=[];flowRender()};el('usbR9FlowApply').onclick=()=>{window.MESA_OCTO_FLOW?.(structuredClone(ranges));msg('Fluxo aplicado ao próximo fatiamento, independente da velocidade.')};
el('usbR9PurgeApply').onclick=()=>{try{window.MESA_USB_PURGE?.(Number(el('usbR9PurgeMM').value),Number(el('usbR9PurgeLift').value));msg('Purga mínima aplicada ao próximo fatiamento; refatie a peça.')}catch(e){msg(e.message)}};
el('usbR9Feedback').onclick=()=>doIt(async()=>{await api('/api/usb-direto/feedback',{resultado:el('usbR9Result').value,nota:el('usbR9Note').value});msg('Resultado físico registrado separadamente.')});
refresh();setInterval(()=>{if(dlg.open)refresh()},1500)
})();
