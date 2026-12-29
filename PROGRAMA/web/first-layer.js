// Candidate-only first-layer preparation; no USB or physical-send route.
(() => {
  const dialog = document.createElement('dialog');
  dialog.id = 'firstLayerDialog';
  dialog.setAttribute('aria-labelledby','firstLayerTitle');
  dialog.innerHTML = `<h3 id="firstLayerTitle">Primeira camada — quadrado de 5 a 10 mm</h3>
    <p>Moldura de 2 ou 3 camadas de 0,20 mm, uma volta por camada, sem enchimento, saia ou purga. Verifica visualmente saída e aderência do filamento.</p>
    <form id="firstLayerForm">
      <label>Lado externo <select id="flSize"><option value="5" selected>5 mm (mínimo)</option><option value="6">6 mm</option><option value="7">7 mm</option><option value="8">8 mm</option><option value="9">9 mm</option><option value="10">10 mm</option></select></label><label>Camadas <select id="flLayers"><option value="2">2 × 0,20 mm (0,40 mm)</option><option value="3" selected>3 × 0,20 mm (0,60 mm)</option></select></label><label>Material <select id="flMat" required><option value="">Selecione o material real</option><option>PLA</option><option>PETG</option></select></label>
      <label>Bico (mm) <input id="flNozzle" type="number" required min=".25" max=".8" step=".01"></label>
      <label>Filamento (mm) <input id="flFil" type="number" min="1.65" max="2.95" step=".01" required></label>
      <label>Temperatura do bico (°C) <input id="flTemp" type="number" min="185" max="250" required></label>
      <label>Temperatura da mesa (°C) <input id="flBed" type="number" min="0" max="90" required></label>
      <label>Velocidade primeira camada (mm/s) <input id="flSpeed" type="number" required min="5" max="25" value="15"></label>
      <label>Mesa confirmada X <input id="flX" type="number" min="40" max="1000" required> Y <input id="flY" type="number" min="40" max="1000" required> Z <input id="flZ" type="number" min="40" max="1000" required></label>
      <label><input id="flConfirm" type="checkbox" required> Conferi medidas, origem cartesiana, bico, material e temperaturas no equipamento ou perfil do fabricante.</label>
      <div class="botoes"><button class="principal" type="submit" id="flGenerate">Fatiar contorno e pré-checar</button><button type="button" id="flClose">Fechar</button></div>
      <progress id="flProgress" hidden></progress></form>
      <svg id="flPreview" viewBox="0 0 220 220" width="220" height="220" role="img" aria-label="Vista superior da trajetória real" hidden style="max-width:100%;background:#102f45;border:1px solid #286478"><polyline id="flLine" fill="none" stroke="#26e5b5" stroke-width="4"/></svg>
      <p id="flResult" role="status" aria-live="polite"></p>
      <button id="flExport" disabled>Exportar G-code candidato</button>
      <p class="nota">Não imprime, não abre COM e não identifica firmware. O envio físico continua sujeito ao adaptador homologado, à revisão manual e à segurança da máquina.</p>`;
  document.body.append(dialog);
  const q=id=>dialog.querySelector('#'+id);
  let result=null, generation=0;
  const invalidate=()=>{generation++; result=null;q('flExport').disabled=true;q('flPreview').setAttribute('hidden','');q('flResult').textContent='';q('flProgress').hidden=true;q('flGenerate').disabled=!!window.MESA_PREVIEW;};
  q('firstLayerForm').addEventListener('input',invalidate);
  q('flClose').onclick=()=>dialog.close();
  dialog.addEventListener('close',invalidate);
  const onOpen=()=>{
    if(dialog.open)return;
    invalidate();
    const a=window.IMP3D?.S?.aj || {};
    for(const [id,val] of [['flNozzle',a.bico],['flFil',a.filamento],['flTemp',a.temp_bico_primeira||a.temp_bico],['flBed',a.temp_mesa],['flX',a.mesa?.[0]],['flY',a.mesa?.[1]],['flZ',a.mesa?.[2]]])if(Number.isFinite(Number(val)) && val!==undefined && val!==null)q(id).value=val;
    q('flConfirm').checked=false;q('flMat').value='';q('flLayers').value='3';q('flSize').value='5';
    if(window.MESA_PREVIEW)q('flResult').textContent='Use a instalação Mesa3D local para gerar e validar o G-code.';
    dialog.showModal();
  };
  q('firstLayerForm').onsubmit=async event=>{
    event.preventDefault();
    if(window.MESA_PREVIEW||!event.target.reportValidity())return;
    invalidate();const thisGeneration=++generation;
    q('flGenerate').disabled=true;q('flProgress').hidden=false;q('flResult').textContent='Fatiando contorno e conferindo comandos…';
    try {
      const number=id=>q(id).valueAsNumber;
      const body={lado_mm:Number(q('flSize').value),camadas:Number(q('flLayers').value),material:q('flMat').value,bico:number('flNozzle'),filamento:number('flFil'),temp_bico:number('flTemp'),temp_mesa:number('flBed'),vel_primeira:number('flSpeed'),mesa:['flX','flY','flZ'].map(number),perfil_confirmado:q('flConfirm').checked};
      const res=await fetch('/api/teste/primeira-camada',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)});
      const r=await res.json();if(!res.ok||r.erro||!r.preflight?.aprovado_estatico||r.resumo?.camadas!==body.camadas)throw Error(r.erro||'Trajetória rejeitada.');
      if(thisGeneration!==generation||!dialog.open)return;
      result=r;const p=r.contorno_xy_mm;const xs=p.map(x=>x[0]),ys=p.map(x=>x[1]);const minX=Math.min(...xs),minY=Math.min(...ys);
      const scale=180/r.lado_mm, inset=20+r.largura_linha_mm*scale/2;
      q('flLine').setAttribute('stroke-width',String(r.largura_linha_mm*scale));
      q('flLine').setAttribute('stroke-linejoin','miter');
      q('flLine').setAttribute('points',p.map(([x,y])=>[inset+(x-minX)*scale,220-inset-(y-minY)*scale].join(',')).join(' '));
      q('flPreview').removeAttribute('hidden');q('flExport').disabled=false;
      q('flResult').textContent='Pré-checagem estática OK. '+r.resumo.camadas+' camadas de 0,20 mm; '+r.alturas_deposicao_mm.join(' / ')+' mm de Z; '+r.lado_mm+' × '+r.lado_mm+' mm nominais; linha nominal '+r.largura_linha_mm+' mm; '+r.comprimento_total_mm+' mm de trajetória total; '+r.resumo.filamento_mm+' mm de filamento comandado; '+r.material+'. Bico '+body.temp_bico+' °C, mesa '+body.temp_mesa+' °C. '+r.aviso;
    }catch(e){if(thisGeneration===generation)q('flResult').textContent='Erro: '+e.message;}
    finally{if(thisGeneration===generation){q('flProgress').hidden=true;q('flGenerate').disabled=false;}}
  };
  q('flExport').onclick=()=>{
    if(!result||!result.preflight.aprovado_estatico)return;
    const url=URL.createObjectURL(new Blob([result.texto_gcode],{type:'text/plain'}));
    const a=document.createElement('a');a.href=url;a.download=result.nome;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
  };
  document.getElementById('btFirstLayer')?.addEventListener('click',onOpen);
  window.MesaFirstLayerOpen=onOpen;
})();
