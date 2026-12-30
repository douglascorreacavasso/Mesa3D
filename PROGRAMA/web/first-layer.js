// Candidate-only first-layer preparation; no USB or physical-send route.
(() => {
  const dialog = document.createElement('dialog');
  dialog.id = 'firstLayerDialog';
  dialog.setAttribute('aria-labelledby','firstLayerTitle');
  dialog.style.cssText='width:min(660px,calc(100vw - 24px));max-height:calc(100vh - 24px);padding:0;overflow:hidden;background:var(--painel,#081525);color:var(--texto,#defaff);border:1px solid var(--borda,#20c9ff);border-radius:12px;box-sizing:border-box';
  dialog.innerHTML = `<header style="display:flex;align-items:center;gap:12px;padding:12px 16px;border-bottom:1px solid var(--borda,#28536b)"><h3 id="firstLayerTitle" style="margin:0;flex:1">Teste de impressão — molduras e contornos</h3><button type="button" id="flClose" aria-label="Fechar configuração da moldura" title="Fechar (Esc)" style="font-size:24px;line-height:1;min-width:36px;min-height:36px">×</button></header><div id="flBody" class="modal-corpo" style="overflow:auto;max-height:calc(100vh - 105px);box-sizing:border-box">
    <p>Moldura de 20 × 20 mm, faixa vazada de 5 mm, abertura central de 10 × 10 mm, paredes finas ligadas por quatro nervuras. Alternativas econômicas disponíveis. Sem enchimento, saia ou purga.</p>
    <p id="flTransport" role="status">Transporte USB direto</p><form id="firstLayerForm">
      <label>Modelo <select id="flMode"><option value="moldura20" selected>Moldura conectada 20 mm, faixa vazada 5 mm</option><option value="economica20">Contorno 20 mm, parede única econômica</option><option value="mini">Mini teste de primeira camada (5–10 mm)</option></select></label><label id="flSizeRow" hidden>Lado externo mini <select id="flSize"><option value="5" selected>5 mm (mínimo)</option><option value="6">6 mm</option><option value="7">7 mm</option><option value="8">8 mm</option><option value="9">9 mm</option><option value="10">10 mm</option></select></label><label>Camadas <select id="flLayers"><option value="2">2 × 0,20 mm (0,40 mm)</option><option value="3">3 × 0,20 mm (0,60 mm)</option><option value="25" selected>25 × 0,20 mm (5 mm)</option><option value="50">50 × 0,20 mm (10 mm)</option></select></label><label>Material <select id="flMat" required><option value="">Selecione o material real</option><option>PLA</option><option>PETG</option></select></label>
      <label>Bico (mm) <input id="flNozzle" type="number" required min=".25" max=".8" step=".01"></label>
      <label>Filamento (mm) <input id="flFil" type="number" min="1.65" max="2.95" step=".01" required></label>
      <label>Temperatura do bico (°C) <input id="flTemp" type="number" min="185" max="250" required></label>
      <label>Temperatura da mesa (°C) <input id="flBed" type="number" min="0" max="90" required></label>
      <label>Velocidade primeira camada (mm/s) <input id="flSpeed" type="number" required min="5" max="25" value="15"></label>
      <label>Mesa confirmada X <input id="flX" type="number" min="40" max="1000" required> Y <input id="flY" type="number" min="40" max="1000" required> Z <input id="flZ" type="number" min="40" max="1000" required></label>
      <p id="flCalibration" role="status">Verificando diagnóstico e centro físico...</p><button type="button" id="flCalibrate">Abrir perfil pós-flash / medir centro</button> <button type="button" id="flFlowReview">Revisar alimentação de filamento no assistente</button>
      <label><input id="flConfirm" type="checkbox" required> Conferi origem e nivelamento/Z, bico, material e temperaturas; confirmei alimentação física do filamento no painel. Não é teste de impressão.</label>
      <div class="botoes"><button class="principal" type="submit" id="flGenerate">Revalidar leitura e fatiar candidato</button></div>
      <progress id="flProgress" hidden></progress></form>
      <svg id="flPreview" viewBox="0 0 220 220" width="220" height="220" role="img" aria-label="Vista superior da trajetória real" hidden style="max-width:100%;background:#102f45;border:1px solid #286478"><polyline id="flLine" fill="none" stroke="#26e5b5" stroke-width="4"/></svg>
      <p id="flResult" role="status" aria-live="polite"></p>
      <button id="flExport" disabled>Exportar G-code candidato</button>
      <fieldset id="flUsbPanel" hidden><legend id="flSendLegend">Envio USB dedicado deste recibo</legend>
      <p>Envio manual somente após verificações físicas. A impressão começa fria; aguarde bico e mesa ≤45 °C e alvos zerados. ACK não prova movimento.</p>
      <label><input type="checkbox" id="flUsbFlow"> Vi filamento realmente saindo no teste de fluxo e confirmei material.</label>
      <label><input type="checkbox" id="flUsbPlane"> Conferi plano/nivelamento, perfil cartesiano, home e folga física do cabeçote; área desobstruída.</label>
      <label><input type="checkbox" id="flUsbStopConfirm"> Estou presente e com parada física acessível; entendo que pausa/stop do host não é parada de emergência.</label>
      <div class="botoes"><button id="flUsbSend" disabled>Confirmar e iniciar USB</button><button id="flUsbStop" hidden>Solicitar parada do envio</button></div><progress id="flUsbProgress" hidden></progress><p id="flUsbStatus" role="status" aria-live="polite"></p></fieldset>
      <p class="nota">Gerar/exportar não imprime nem abre COM. Envio dedicado é uma segunda ação explícita, vinculada a este recibo, à configuração física validada e ao adaptador Marlin reconhecido.</p></div>`;
  document.body.append(dialog);
  const q=id=>dialog.querySelector('#'+id);
  let result=null, generation=0, calibration=null, usbReceipt=null, activeUSB=null, usbTimer=null, usbBusy=false, transport='usb';
  const basePath=()=>transport==='octoprint'?'/api/octoprint/primeira-camada':'/api/teste/primeira-camada';
  const calibrationPath=()=>transport==='octoprint'?'/api/octoprint/pos-flash/status':'/api/pos-flash/status';
  const usbApi=async(path,data)=>{const r=await fetch(basePath()+'/'+path,data===undefined?{}:{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});const j=await r.json();if(!r.ok||j.erro)throw Error(j.erro||'Falha de comunicação.');return j;};
  const canSend=()=>!usbBusy&&!activeUSB&&!!usbReceipt&&['flUsbFlow','flUsbPlane','flUsbStopConfirm'].every(id=>q(id).checked);
  const updateUSB=()=>{q('flUsbSend').disabled=!canSend();};
  const statusMessage=s=>{const active=['enviando','parada_solicitada','utilizado','inicio_solicitado','inicio_desconhecido'].includes(s.estado);q('flUsbProgress').hidden=!active;
    if(transport==='octoprint'&&Number.isFinite(s.progresso_reportado)){q('flUsbProgress').max=100;q('flUsbProgress').value=s.progresso_reportado;}
    else if(Number.isFinite(s.linhas_total)&&s.linhas_total>0){q('flUsbProgress').max=s.linhas_total;q('flUsbProgress').value=s.linhas_ack||0;}
    q('flUsbStop').hidden=s.estado!=='enviando';
    q('flUsbStatus').textContent=(transport==='octoprint'?(s.estado==='enviando'?'OctoPrint reporta impressão · '+(s.progresso_reportado??'?')+'%.':s.estado==='inicio_solicitado'?'Início solicitado ao OctoPrint; aguardando trabalho vinculado.':s.estado==='inicio_desconhecido'?'Início incerto; não repita. Confira OctoPrint e painel físico.':s.estado==='host_reportou_conclusao'?'OctoPrint reportou conclusão; resultado físico não comprovado.':s.aviso||'Estado reportado pelo host.') : (s.estado==='enviando'?'Transmissão em andamento · '+(s.linhas_ack||0)+'/'+(s.linhas_total||0)+' ACK.':s.estado==='transmissao_concluida'?'Transmissão concluída (ACKs), resultado físico não comprovado.':s.estado==='parada_solicitada'?'Parada solicitada ao host; confirme no painel.':s.estado==='interrompida'||s.estado==='conexao_alterada'||s.estado==='sem_recibo'?'Envio interrompido/conexão alterada. Confira o painel físico.':s.aviso||'Recibo preparado.'))+(s.erro?' Erro: '+s.erro:'');
    if(!active&&activeUSB){activeUSB=null;clearInterval(usbTimer);usbTimer=null;q('flGenerate').disabled=calibration?.estado!=='validada'||!!window.MESA_PREVIEW;}
    updateUSB();
  };
  async function pollUSB(){try{const s=await usbApi('status');if(dialog.open)statusMessage(s);}catch(e){if(dialog.open)q('flUsbStatus').textContent='Estado desconhecido; verifique o painel físico. '+e.message;}}
  for(const id of ['flUsbFlow','flUsbPlane','flUsbStopConfirm'])q(id).onchange=updateUSB;
  q('flUsbSend').onclick=async()=>{
    if(!canSend()||!confirm('Confirma iniciar AGORA o envio '+(transport==='octoprint'?'via OctoPrint local':'USB')+' deste recibo de moldura, com máquina ociosa, fria, nivelada, fluxo observado e parada física acessível?'))return;
    usbBusy=true;updateUSB();q('flUsbStatus').textContent='Revalidando configuração e recibo antes do envio…';
    const r=usbReceipt;
    try{const s=await usbApi('enviar',{recibo_id:r.id,sha256:r.sha256,confirmado:true,fluxo_confirmado:q('flUsbFlow').checked,nivelamento_confirmado:q('flUsbPlane').checked,home_folga_confirmados:q('flUsbPlane').checked,perfil_cartesiano_confirmado:q('flUsbPlane').checked,parada_fisica_acessivel:q('flUsbStopConfirm').checked});
      activeUSB=r;usbReceipt=null;q('flGenerate').disabled=true;statusMessage(s);if(activeUSB&&dialog.open)usbTimer=setInterval(pollUSB,1000);}
    catch(e){q('flUsbStatus').textContent='Envio não confirmado: '+e.message+' Confira a máquina antes de repetir.';usbReceipt=null;if(transport==='octoprint'){activeUSB=r;q('flGenerate').disabled=true;await pollUSB();if(activeUSB&&dialog.open)usbTimer=setInterval(pollUSB,1000);}}
    finally{usbBusy=false;updateUSB();}
  };
  q('flUsbStop').onclick=async()=>{
    if(!activeUSB||!confirm('Solicitar parada do envio? Se houver risco, use o controle físico imediatamente.'))return;
    try{const r=activeUSB;const s=await usbApi('parar',{recibo_id:r.id,sha256:r.sha256,confirmado:true});statusMessage(s);}catch(e){q('flUsbStatus').textContent='Parada não confirmada: '+e.message+' Verifique o painel físico.';}
  };
  const invalidate=()=>{generation++; result=null;usbReceipt=null;if(!activeUSB){q('flUsbPanel').hidden=true;}updateUSB();q('flExport').disabled=true;q('flPreview').setAttribute('hidden','');q('flResult').textContent='';q('flProgress').hidden=true;q('flGenerate').disabled=!!window.MESA_PREVIEW||calibration?.estado!=='validada'||!!activeUSB;};
  q('firstLayerForm').addEventListener('input',invalidate);
  const applyMode=()=>{
    const mini=q('flMode').value==='mini';
    q('flSizeRow').hidden=!mini;
    for(const opt of q('flLayers').options)if(Number(opt.value)>3)opt.disabled=mini;
    q('flLayers').value=mini?'3':'25';
  };
  q('flMode').addEventListener('change',()=>{applyMode();invalidate();});
  q('flClose').onclick=()=>dialog.close();
  dialog.addEventListener('cancel',e=>{e.preventDefault();dialog.close();});
  dialog.addEventListener('close',()=>{clearInterval(usbTimer);usbTimer=null;invalidate();document.getElementById('btUniversal')?.focus();});
  q('flCalibrate').onclick=()=>{dialog.close();window.MesaPostFlashOpen?.(transport);};
  q('flFlowReview').onclick=()=>{dialog.close();window.MesaPrinterReview?.(transport);};
  const onOpen=(mode)=>{
    if(dialog.open)return;
    const desired=(mode==='octoprint'||(mode!=='usb'&&window.MESA_FRAME_TRANSPORT==='octoprint'))?'octoprint':'usb';
    if(!activeUSB)transport=desired;
    q('flTransport').textContent=transport==='octoprint'?'Transporte OctoPrint local · sessão própria calibrada':'Transporte USB direto';
    q('flSendLegend').textContent='Envio dedicado '+(transport==='octoprint'?'OctoPrint local':'USB')+' deste recibo';
    q('flUsbSend').textContent='Confirmar e iniciar '+(transport==='octoprint'?'OctoPrint':'USB');
    calibration=null;invalidate();
    const a=window.IMP3D?.S?.aj || {};
    for(const [id,val] of [['flNozzle',a.bico],['flFil',a.filamento],['flTemp',a.temp_bico_primeira||a.temp_bico],['flBed',a.temp_mesa],['flX',a.mesa?.[0]],['flY',a.mesa?.[1]],['flZ',a.mesa?.[2]]])if(Number.isFinite(Number(val)) && val!==undefined && val!==null)q(id).value=val;
    q('flConfirm').checked=false;q('flMat').value='';q('flMode').value='moldura20';q('flSize').value='5';applyMode();
    if(window.MESA_PREVIEW)q('flResult').textContent='Use a instalação Mesa3D local para gerar e validar o G-code.';
    q('flBody').scrollTop=0;
    dialog.showModal();q('flClose').focus();
    if(activeUSB){q('flUsbPanel').hidden=false;pollUSB();usbTimer=setInterval(pollUSB,1000);}
    q('flCalibration').textContent='Diagnóstico válido e centro físico associado são obrigatórios.';
    if(!window.MESA_PREVIEW)fetch(calibrationPath()).then(r=>r.json()).then(s=>{
      if(!dialog.open)return;
      calibration=s;q('flGenerate').disabled=s.estado!=='validada'||!!activeUSB;
      q('flCalibration').textContent=s.estado==='validada'?'Centro lógico confirmado: '+s.centro_logico_mm.join(', ')+' mm · medidas físicas registradas separadamente.':'Conclua as medidas físicas pós-flash antes de exportar.';
    }).catch(()=>{q('flCalibration').textContent='Não foi possível verificar o centro. Geração bloqueada.';});
  };
  q('firstLayerForm').onsubmit=async event=>{
    event.preventDefault();
    if(window.MESA_PREVIEW||activeUSB||calibration?.estado!=='validada'||!event.target.reportValidity())return;
    invalidate();const thisGeneration=++generation;
    q('flGenerate').disabled=true;q('flProgress').hidden=false;q('flResult').textContent='Fatiando contorno e conferindo comandos…';
    try {
      const number=id=>q(id).valueAsNumber;
      const body={modo:q('flMode').value,lado_mm:Number(q('flSize').value),camadas:Number(q('flLayers').value),material:q('flMat').value,bico:number('flNozzle'),filamento:number('flFil'),temp_bico:number('flTemp'),temp_mesa:number('flBed'),vel_primeira:number('flSpeed'),mesa:['flX','flY','flZ'].map(number),perfil_confirmado:q('flConfirm').checked,calibracao_id:calibration.id,calibracao_rev:calibration.rev,revalidar_leitura:true};
      const res=await fetch(basePath(),{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
      const r=await res.json();if(!res.ok||r.erro||!r.preflight?.aprovado_estatico||r.resumo?.camadas!==body.camadas)throw Error(r.erro||'Trajetória rejeitada.');
      if(thisGeneration!==generation||!dialog.open)return;
      result=r;usbReceipt=(transport==='octoprint'?r.recibo_octoprint:r.recibo_usb)||null;q('flUsbPanel').hidden=!usbReceipt;
      for(const id of ['flUsbFlow','flUsbPlane','flUsbStopConfirm'])q(id).checked=false;
      q('flUsbStatus').textContent='Recibo preparado. Nenhuma transmissão iniciada.';updateUSB();
      const paths=r.trajetorias_xy_mm||[r.contorno_xy_mm];const p=paths.flat();
      const xs=p.map(x=>x[0]),ys=p.map(x=>x[1]);const minX=Math.min(...xs),minY=Math.min(...ys);
      const scale=180/r.lado_mm,inset=20+r.largura_linha_mm*scale/2;
      q('flPreview').replaceChildren();
      for(const path of paths){
        const line=document.createElementNS('http://www.w3.org/2000/svg','polyline');
        line.setAttribute('fill','none');line.setAttribute('stroke','#26e5b5');
        line.setAttribute('stroke-width',String(r.largura_linha_mm*scale));
        line.setAttribute('stroke-linejoin','miter');line.setAttribute('stroke-linecap','butt');
        line.setAttribute('points',path.map(([x,y])=>[inset+(x-minX)*scale,220-inset-(y-minY)*scale].join(',')).join(' '));
        q('flPreview').append(line);
      }
      q('flPreview').removeAttribute('hidden');q('flExport').disabled=false;
      q('flResult').textContent='Pré-checagem estática OK. '+r.resumo.camadas+' camadas de 0,20 mm; '+r.resumo.altura_mm+' mm de altura; Z '+r.alturas_deposicao_mm[0]+' a '+r.alturas_deposicao_mm.at(-1)+' mm; '+r.lado_mm+' × '+r.lado_mm+' mm nominais; linha nominal '+r.largura_linha_mm+' mm; '+r.comprimento_total_mm+' mm de trajetória total; '+r.resumo.filamento_mm+' mm de filamento comandado / '+r.resumo.gramas+' g estimados; '+(r.banda_mm?'Faixa '+r.banda_mm+' mm, abertura '+r.abertura_mm+' mm, '+r.nervuras+' nervuras. ':'')+r.material+'. Bico '+body.temp_bico+' °C, mesa '+body.temp_mesa+' °C. '+r.aviso;
    }catch(e){if(thisGeneration===generation)q('flResult').textContent='Erro: '+e.message;}
    finally{if(thisGeneration===generation){q('flProgress').hidden=true;q('flGenerate').disabled=false;}}
  };
  q('flExport').onclick=()=>{
    if(!result||!result.preflight.aprovado_estatico)return;
    const url=URL.createObjectURL(new Blob([result.texto_gcode],{type:'text/plain'}));
    const a=document.createElement('a');a.href=url;a.download=result.nome;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  window.MesaFirstLayerOpen=onOpen;
})();
