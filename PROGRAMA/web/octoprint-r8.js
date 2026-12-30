(()=>{'use strict';
const el=id=>document.getElementById(id),dlg=el('octoR8');if(!dlg)return;
let data=null,busy=false,epoch=0,mode=false,chosen='',ranges=[],lastProfile='';
const msg=x=>el('ocStatus').textContent=String(x||'');
const pinfo=()=>window.MESA_OCTO_PROJECT?.()||{arquivo:null,perfil:'',fluxo:[]};
const num=x=>Number.isFinite(x)?String(Math.round(x*10)/10):'—';
const duration=x=>Number.isFinite(x)?Math.floor(x/60)+'m '+Math.round(x%60)+'s':'—';
async function call(path,body){const r=await fetch('/api/octoprint/'+path,{method:body?'POST':'GET',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined,cache:'no-store',credentials:'same-origin'});const d=await r.json();if(!r.ok||d.erro)throw Error(d.erro||'HTTP '+r.status);return d}
function opt(select,items,label,fn=x=>x){const old=select.value;select.replaceChildren();let o=document.createElement('option');o.value='';o.textContent=label;select.append(o);for(const i of items){o=document.createElement('option');o.value=String(i);o.textContent=fn(i);select.append(o)}if([...select.options].some(o=>o.value===old))select.value=old}
function draw(d){data=d;mode=d.mode===true;const t=d.telemetry||{},g=t.progress||{},f=t.file||{},temp=t.temperature||{},item=(d.queue||[]).find(x=>x.id===chosen),active=d.active;
msg(d.message||'');el('ocMode').textContent=mode?'Desabilitar OctoPrint':'Habilitar OctoPrint';el('ocMode').disabled=busy||!!active||!!d.usb_claimed;
el('ocState').textContent=t.state||'—';el('ocConn').textContent=(t.connection||'—')+(t.port?' • '+t.port:'');
const th=v=>v?num(v.actual)+' / '+num(v.target):'—';el('ocNozzle').textContent=th(temp.tool0);el('ocBed').textContent=th(temp.bed);el('ocLayer').textContent=d.layer_estimate==null?'—':String(d.layer_estimate);
el('ocTime').textContent=duration(g.printTime)+' / '+duration(g.printTimeLeft);el('ocFile').textContent=f.path||f.name||'—';el('ocProgress').value=Number.isFinite(g.completion)?g.completion:0;el('ocPercent').textContent=Number.isFinite(g.completion)?num(g.completion)+'% (controlador)':'Sem leitura';
opt(el('ocPort'),t.ports||[],'Selecionar');opt(el('ocBaud'),t.baudrates||[],'Selecionar');const inactive=['offline','closed','disconnected'].includes(t.state);el('ocConnect').disabled=busy||!mode||!inactive||!!active;el('ocDisconnect').disabled=busy||!mode||t.state!=='operational'||!!active;
const queue=el('ocQueue');queue.replaceChildren();for(const r of d.queue||[]){const o=document.createElement('option');o.value=r.id;o.textContent=r.label+' • '+r.stage+' • '+r.quality;queue.append(o)}if(!queue.options.length){const o=document.createElement('option');o.value='';o.textContent='Nenhum item';queue.append(o)}if(![...queue.options].some(o=>o.value===chosen))chosen=queue.value;queue.value=chosen;
const it=(d.queue||[]).find(x=>x.id===chosen),idle=mode&&!active&&t.state==='operational'&&!d.usb_claimed;
el('ocItem').textContent=it?it.name+' • '+it.layers+' camadas • bico '+it.nozzle+'°C / mesa '+it.bed+'°C • '+it.size+' bytes • '+it.quality:'—';
el('ocPrepare').disabled=busy||!pinfo().arquivo;
el('ocUpload').disabled=busy||!idle||it?.stage!=='prepared';el('ocSelect').disabled=busy||!idle||!['uploaded','selected'].includes(it?.stage);el('ocStart').disabled=busy||!idle||it?.stage!=='selected';
el('ocPause').disabled=busy||active!==chosen||d.gate!=='released'||t.state!=='printing';el('ocResume').disabled=busy||active!==chosen||d.gate!=='released'||t.state!=='paused';el('ocCancel').disabled=busy||active!==chosen||!['printing','paused'].includes(t.state);el('ocRemove').disabled=busy||!it||active===chosen;
el('ocFeedbackSave').disabled=busy||!['completed','cancelled','needs_review'].includes(it?.stage);
el('ocHistory').textContent=(d.quality_history||[]).slice(-5).map(x=>x.resultado+' • controlador: '+x.controller_stage+(x.nota?' • '+x.nota:'')).join(' | ')||'Sem avaliações físicas registradas.';
const profile=pinfo().perfil,ref=d.calibration?.[profile];el('ocZReport').textContent=ref?'Perfil '+profile+' • referência lógica '+ref.referencia_logica_mm+' mm (medição informada)':'Nenhuma referência neste perfil.';el('ocZSave').disabled=busy||!idle;el('ocZApply').disabled=busy||!ref;
}
async function refresh(){if(busy)return;const i=++epoch;try{const d=await call('status');if(epoch===i&&!busy)draw(d)}catch(e){if(epoch===i&&!busy)msg('Sem resposta confiável: '+e.message)}}
async function act(path,body){if(busy)return;busy=true;++epoch;try{const d=await call(path,body);if(d.item)chosen=d.item.id;msg(d.message||'Etapa concluída.')}catch(e){msg(e.message)}finally{busy=false;const old=el('ocStatus').textContent;await refresh();if(old)msg(old)}}
function ensure(text){return window.confirm(text)}
function action(acao,extra={}){return act('acao',{acao,id:chosen,confirmado:true,...extra})}
window.MESA_OCTO_MODE=()=>mode;window.MESA_OCTO_OPEN=()=>{if(!dlg.open)dlg.showModal();ranges=structuredClone(pinfo().fluxo||[]);flowRender();refresh()};
el('btOctoMonitor').onclick=window.MESA_OCTO_OPEN;el('ocClose').onclick=()=>dlg.close();el('ocQueue').onchange=e=>{chosen=e.target.value;if(data)draw(data)};
el('ocMode').onclick=()=>{if(ensure(mode?'Desabilitar OctoPrint? Desconecte-o primeiro.':'Habilitar OctoPrint como dono exclusivo da conexão?'))act('modo',{ativo:!mode,confirmado:true})};
el('ocConnect').onclick=()=>{if(el('ocPort').value&&el('ocBaud').value&&ensure('Conectar somente pelo OctoPrint (pode reinicializar controlador)?'))action('connect',{port:el('ocPort').value,baudrate:Number(el('ocBaud').value)})};
el('ocDisconnect').onclick=()=>{if(ensure('Desconectar impressora ociosa?'))action('disconnect')};
el('ocPrepare').onclick=()=>{const a=pinfo().arquivo;if(a&&ensure('Preparar uma cópia exclusiva OctoPrint do fatiamento atual, sem enviar?'))act('preparar',{arquivo:a,confirmado:true})};
el('ocUpload').onclick=()=>{if(ensure('Enviar somente o arquivo candidato para OctoPrint, sem selecionar/imprimir?'))action('upload')};
el('ocSelect').onclick=()=>{if(ensure('Selecionar o arquivo candidato, sem iniciar?'))action('select')};
el('ocStart').onclick=()=>{const area=el('ocArea').checked,profile=el('ocProfile').checked,supervise=el('ocSupervise').checked;if(!area||!profile||!supervise){msg('Confirme área, perfil/material/scripts e supervisão.');return}if(ensure('Iniciar impressão supervisionada? Mantenha o programa aberto.')){action('start',{area_livre:area,perfil_confirmado:profile,supervisao:supervise});for(const x of ['ocArea','ocProfile','ocSupervise'])el(x).checked=false}};
el('ocPause').onclick=()=>action('pause');el('ocResume').onclick=()=>{if(ensure('Retomar o trabalho confirmado?'))action('resume')};el('ocCancel').onclick=()=>{if(ensure('Cancelar trabalho atual?'))action('cancel')};el('ocRemove').onclick=()=>{if(ensure('Retirar da fila local (arquivo permanece)?'))action('remove')};
el('ocFeedbackSave').onclick=()=>{if(el('ocFeedback').value)action('feedback',{resultado:el('ocFeedback').value,nota:el('ocNote').value})};
function flowRender(){el('ocFlowList').textContent=ranges.length?ranges.map(x=>x.de+'–'+x.ate+': '+x.fluxo+'%').join(' | '):'Nenhuma faixa.'}
el('ocFlowAdd').onclick=()=>{const de=Number(el('ocFlowFrom').value),ate=Number(el('ocFlowTo').value),fluxo=Number(el('ocFlowValue').value);if(!Number.isInteger(de)||!Number.isInteger(ate)||de<1||ate<de||ate>4000||!Number.isFinite(fluxo)||fluxo<50||fluxo>150||ranges.length>=20||ranges.some(r=>de<=r.ate&&ate>=r.de)){msg('Faixa inválida ou sobreposta.');return}ranges.push({de,ate,fluxo});ranges.sort((a,b)=>a.de-b.de);flowRender()};
el('ocFlowClear').onclick=()=>{ranges=[];flowRender()};el('ocFlowApply').onclick=()=>{if(ensure('Aplicar ao próximo fatiamento SCAN3D?')){window.MESA_OCTO_FLOW?.(structuredClone(ranges));msg('Faixas aplicadas ao próximo fatiamento; nenhum trabalho atual mudou.')}};
el('ocZSave').onclick=()=>{const p=pinfo().perfil;if(!p||!el('ocGauge').checked){msg('Selecione perfil e confirme calibre/bico/superfície.');return}if(ensure('Guardar leitura lógica M114 neste perfil, sem alterar firmware?'))act('calibracao-z',{perfil:p,m114:el('ocM114').value,espessura:Number(el('ocThickness').value),confirmado:true,calibre_conhecido:true,bico_frio:true,superficie_integra:true})};
el('ocZApply').onclick=()=>{const p=pinfo().perfil,ref=data?.calibration?.[p];if(ref&&ensure('Usar referência lógica '+ref.referencia_logica_mm+' mm no próximo fatiamento?'))try{window.MESA_OCTO_Z?.(p,ref.referencia_logica_mm);msg('Ajuste pendente de teste físico, somente próximo fatiamento.')}catch(e){msg(e.message)}};
refresh();setInterval(()=>{if(dlg.open)refresh()},3000);
})();