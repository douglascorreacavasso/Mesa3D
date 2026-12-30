/* Operator-assisted four-corner survey. No G-code strings sent from UI. */
const checks=['bcPerfil','bcHome','bcClear','bcStops'];
const CORNERS=['Frente esquerda','Frente direita','Fundo direita','Fundo esquerda'];
const fmt=values=>Array.isArray(values)?values.map(x=>Number(x).toFixed(2)).join(' / ')+' mm':'—';
const gate=c=>({
  perfil_confirmado:c.querySelector('#bcPerfil').checked,
  homing_confirmado:c.querySelector('#bcHome').checked,
  area_livre:c.querySelector('#bcClear').checked,
  fins_curso_confirmados:c.querySelector('#bcStops').checked,
  cartesiana:c.querySelector('#bcCartesian').checked,
});
export function openBedCalibration({janela,api,mesa,preview=false,openConnection,legacyExport,ask=window.confirm.bind(window)}){
 let closed=false,busy=false,pauseRequested=false,pending=null,s=null,connection=null;
 const c=janela('Calibração guiada da mesa — 4 cantos',`
   <p><b>Levantamento de coordenadas e confirmação visual, sem homing automático.</b> Use mesa desobstruída, acompanhe a máquina e mantenha o bico elevado. Nunca avance até o batente. Não faz nivelamento de firmware, aquecimento ou extrusão automaticamente.</p>
   <p id="bcConn" role="status">Consultando conexão…</p>
   <button id="bcConnection" type="button">Abrir conexão da impressora</button>
   <fieldset class="grupo"><legend>Segurança — confirme fisicamente antes de iniciar ou retomar</legend>
    <label class="chk"><input type="checkbox" id="bcPerfil"> Perfil e dimensões reais confirmados; origem de X/Y e sentidos dos eixos verificados.</label><br>
    <label class="chk"><input type="checkbox" id="bcHome"> Homing concluído pelo painel físico, sem obstruções.</label><br>
    <label class="chk"><input type="checkbox" id="bcClear"> Área livre; bico com folga segura (no incremental, Z ≥ 5 mm).</label><br>
    <label class="chk"><input type="checkbox" id="bcStops"> Fins de curso conferidos no painel físico; nunca forçar a máquina.</label><br>
    <label>Modo <select id="bcMode"><option value="manual">Painel físico + leitura M114 (sem movimento USB)</option><option value="ativo" disabled>Incremental supervisionado — Marlin homologado</option></select></label>
    <label id="bcCartesianRow" class="chk" hidden><input type="checkbox" id="bcCartesian"> Confirmei cinemática Marlin cartesiana; não usar modo incremental em outra cinemática.</label><br>
    <button class="principal" id="bcStart" type="button" disabled>Iniciar 4 cantos</button>
   </fieldset>
   <section aria-label="Sequência dos quatro cantos" style="display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:6px">
    <div id="bcC3" class="lado-bloco">4 · Fundo esquerda</div><div id="bcC2" class="lado-bloco">3 · Fundo direita</div>
    <div id="bcC0" class="lado-bloco">1 · Frente esquerda</div><div id="bcC1" class="lado-bloco">2 · Frente direita</div>
   </section>
   <progress id="bcProgress" max="4" value="0" aria-label="Cantos confirmados" style="width:100%;margin-top:8px"></progress>
   <p id="bcCurrent" role="status" aria-live="polite">Ainda não iniciado (0/4).</p>
   <p id="bcHint" class="nota"></p>
   <div id="bcActive" hidden>
    <p>Selecione o incremento em milímetros. Cada clique exige autorização e envia, no máximo, um deslocamento em um eixo, seguido da espera e leitura. Não há busca automática de limite. Z é limitado a 2 mm por clique e não baixa de 5 mm.</p>
    <label>Passo <select id="bcStep"><option value="0.02">0,02 mm</option><option value="0.1">0,1 mm</option><option value="0.5">0,5 mm</option><option value="1">1 mm</option><option value="2">2 mm</option><option value="5" selected>5 mm</option><option value="10">10 mm</option><option value="20">20 mm (somente X/Y)</option></select></label>
    <div class="botoes"><button data-cal-axis="X" data-cal-dir="-1" type="button">X −</button><button data-cal-axis="X" data-cal-dir="1" type="button">X +</button><button data-cal-axis="Y" data-cal-dir="-1" type="button">Y −</button><button data-cal-axis="Y" data-cal-dir="1" type="button">Y +</button><button data-cal-axis="Z" data-cal-dir="-1" type="button">Z −</button><button data-cal-axis="Z" data-cal-dir="1" type="button">Z +</button></div>
   </div>
   <p id="bcReading" role="status">Coordenadas lógicas XYZ: —</p>
   <div class="botoes"><button id="bcRead" type="button" disabled>Ler posição atual (M114)</button></div>
   <label class="chk"><input id="bcVisual" type="checkbox" disabled> Observei a máquina parada e confirmei visualmente o canto atual e sua folga.</label>
   <div class="botoes"><button class="principal" id="bcConfirm" type="button" disabled>Confirmar canto</button>
    <button id="bcPause" type="button" disabled>Pausar entre ações</button><button id="bcResume" type="button" disabled>Retomar sessão</button><button class="perigo" id="bcCancel" type="button" disabled>Cancelar levantamento</button><button class="principal" id="bcSave" type="button" disabled>Salvar observações (sem alterar perfil)</button></div>
   <pre id="bcReport" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre>
   <p id="bcStatus" role="status" aria-live="polite"></p>
   <p class="nota">A pausa impede novos passos após a ação atual; não interrompe uma ordem já enviada. Em risco, use a parada/painel físico. M114 é leitura de posição lógica, não medição mecânica certificada.</p>
   <details><summary>Arquivo de nivelamento legado (recurso separado)</summary><p>Gera arquivo para revisão. Não envia comandos nem imprime automaticamente. O arquivo legado pode conter aquecimento/homing/movimentos; revise antes de qualquer execução no equipamento.</p><button id="bcLegacy" type="button">Gerar arquivo legado para revisão</button><p id="bcLegacyResult" class="nota"></p></details>`,()=>{
   closed=true;
   pauseRequested=true;
   if(!busy)void quietPause();
 });
 const el=id=>c.querySelector('#'+id);
 const request=(op,fields={})=>api('/api/calibracao/acao',{acao:op,...(s?.id?{id:s.id,rev:s.rev}:{}),...fields});
 async function quietPause(){
   if(!pauseRequested||!s?.id||!['em_andamento','pronta'].includes(s.estado))return;
   pauseRequested=false;
   try{s=await request('pausar');}catch(error){try{s=await request('status');if(['em_andamento','pronta'].includes(s.estado))s=await request('pausar');}catch(_){/* no follow-up motion; reopening shows actual status */}}
 }
 const modeActive=()=>((s&&['em_andamento','pronta','pausada'].includes(s.estado))?s.modo:el('bcMode').value)==='ativo';
 const allChecked=()=>checks.every(x=>el(x).checked)&&(!modeActive()||el('bcCartesian').checked);
 function show(){
   if(closed)return;
   const idx=s?.cantos?.length||0, running=s?.estado==='em_andamento', ready=s?.estado==='pronta', paused=s?.estado==='pausada', has=running||ready||paused;
   const profileMatch=connection?.info?.mesa_configurada?.map(Number).join(',')===mesa.map(Number).join(',');
   const firmware=connection?.info?.firmware;
   el('bcConn').textContent=connection?.conectado?'Conectada: '+connection.info.porta+' · '+(firmware||'firmware sem identificação')+' · Perfil conexão: '+fmt(connection.info.mesa_configurada)+(profileMatch?'':' — difere da bancada; reconecte com o perfil correto.'):'Nenhuma conexão ativa; abra a conexão USB.';
   el('bcMode').querySelector('[value="ativo"]').disabled=firmware!=='Marlin';
   if(firmware!=='Marlin'&&!has)el('bcMode').value='manual';
   el('bcMode').disabled=has||busy||preview;
   el('bcCartesianRow').hidden=!modeActive();
   el('bcStart').disabled=has||busy||preview||!allChecked()||!profileMatch||!connection?.conectado||!!connection?.imprimindo;
   el('bcProgress').value=idx;
   el('bcCurrent').textContent=idx===4?'4/4 · todos os cantos observados.':has?'Canto '+(idx+1)+'/4 · '+CORNERS[idx]:s?.estado==='salva'?'Levantamento salvo.':'Ainda não iniciado (0/4).';
   for(let i=0;i<4;i++){
     const node=el('bcC'+i), done=s?.cantos?.[i];
     node.textContent=(done?'✓ ':running&&i===idx?'▶ ':'')+(i+1)+' · '+CORNERS[i]+(done?' — '+fmt(done.observado_mm):'');
     node.style.border='1px solid '+(done?'var(--ok)':running&&i===idx?'var(--foco)':'var(--borda)');
     node.style.borderRadius='6px';
   }
   const ref=s?.referencias_xy_mm?.[idx];
   el('bcHint').textContent=running?(s.modo==='manual'?'Use exclusivamente o painel físico para posicionar o bico, com folga. Depois leia M114.':'Use incrementos pequenos e acompanhe um por vez. Pare antes das bordas físicas.')+(ref?' Referência XY interna nominal: '+fmt(ref)+'. Não é ordem de movimento.':''):'';
   el('bcActive').hidden=!(has&&s.modo==='ativo');
   el('bcReading').textContent='Coordenadas lógicas XYZ: '+fmt(s?.leitura_mm)+(s?.fora_nominal?' — fora do perfil nominal; somente registro observado.':'');
   el('bcVisual').disabled=!running||!s?.leitura_mm||busy;
   el('bcRead').disabled=!running||busy||preview;
   el('bcConfirm').disabled=!running||!s?.leitura_mm||!el('bcVisual').checked||busy||preview;
   el('bcPause').disabled=(!running&&!ready)||pauseRequested||preview;
   el('bcResume').disabled=!paused||busy||!allChecked()||preview;
   el('bcCancel').disabled=!has||busy||preview;
   el('bcSave').disabled=!ready||busy||preview;
   el('bcStep').disabled=!running||busy||preview;
   c.querySelectorAll('[data-cal-axis]').forEach(b=>{b.disabled=!running||busy||preview||s?.modo!=='ativo'||!allChecked()||(b.dataset.calAxis==='Z'&&+el('bcStep').value>2);});
   el('bcReport').textContent=(s?.cantos||[]).map((r,i)=>(i+1)+'. '+r.canto+' · XYZ '+fmt(r.observado_mm)+(r.fora_nominal?' · FORA NOMINAL':'')+' · confirmação visual do operador').join('\n')+(s?.envelope_observado_mm?'\nEnvelope XY observado (não são limites físicos certificados): X '+s.envelope_observado_mm.x_min+' → '+s.envelope_observado_mm.x_max+' mm; Y '+s.envelope_observado_mm.y_min+' → '+s.envelope_observado_mm.y_max+' mm.':'')+(s?.arquivo?'\nArquivo separado: '+s.arquivo+' · perfil preservado.':'');
   if(!busy)el('bcStatus').textContent=s?.aviso||'Nenhum comando de movimento será enviado sem autorização por passo.';
 }
 async function doAction(op,fields={},message='Processando…'){
   if(busy||closed||preview)return;
   busy=true;el('bcVisual').checked=false;show();el('bcStatus').textContent=message;
   try{s=await request(op,fields);}
   catch(error){
     const text=error?.message||String(error);
     try{s=await request('status');}catch(_){}
     if(!closed)el('bcStatus').textContent='Erro: '+text;
     busy=false;
     if(pauseRequested)await quietPause();
     show();if(!closed)el('bcStatus').textContent='Erro: '+text;
     return;
   }
   if(pauseRequested)await quietPause();
   busy=false;show();
 }
 checks.forEach(x=>el(x).onchange=show);
 el('bcMode').onchange=show;el('bcCartesian').onchange=show;
 el('bcVisual').onchange=show;el('bcStep').onchange=show;
 el('bcConnection').onclick=()=>openConnection?.();
 el('bcStart').onclick=()=>{if(!allChecked()||!connection?.conectado)return;void doAction('iniciar',{modo:el('bcMode').value,porta:connection.info.porta,mesa:mesa.slice(),...gate(c)},'Iniciando registro sem mover…');};
 el('bcRead').onclick=()=>{if(ask('A impressora está parada no canto indicado? Autoriza somente a leitura M114?'))void doAction('ler',{canto:s.cantos.length,confirmado:true},'Consultando coordenadas lógicas…');};
 c.querySelectorAll('[data-cal-axis]').forEach(b=>b.onclick=()=>{
   const axis=b.dataset.calAxis, delta=+el('bcStep').value*Number(b.dataset.calDir);
   if(allChecked()&&ask('Autoriza um único passo '+axis+' '+delta+' mm? Confirme folga e observe a máquina.'))void doAction('passo',{canto:s.cantos.length,eixo:axis,delta_mm:delta,confirmado:true,...gate(c)},'Executando um único incremento e conferindo a posição…');
 });
 el('bcConfirm').onclick=()=>{if(el('bcVisual').checked&&ask('Confirma visualmente o canto '+(s.cantos.length+1)+'? Será feita só uma nova leitura M114.'))void doAction('confirmar_canto',{canto:s.cantos.length,visual_confirmado:true},'Conferindo novamente e registrando…');};
 el('bcPause').onclick=()=>{
   if(busy){pauseRequested=true;el('bcPause').disabled=true;el('bcStatus').textContent='Pausa solicitada; aguarde a única ação em andamento. Em risco, use o painel físico.';}
   else void doAction('pausar',{},'Pausando o levantamento, sem movimento…');
 };
 el('bcResume').onclick=()=>{if(allChecked())void doAction('retomar',gate(c),'Retomando registro sem movimentar…');};
 el('bcCancel').onclick=()=>{if(ask('Cancelar este levantamento? As observações não salvas não serão promovidas ao perfil. Não será enviado movimento.'))void doAction('cancelar');};
 el('bcSave').onclick=()=>{if(ask('Salvar as quatro observações em arquivo independente, mantendo o perfil nominal intacto?'))void doAction('salvar',{confirmado:true},'Salvando observações separadas…');};
 el('bcLegacy').disabled=preview||!legacyExport;
 el('bcLegacy').onclick=async()=>{if(!ask('Gerar somente o arquivo legado para revisão? Não execute sem verificar o G-code e os limites.'))return;try{el('bcLegacy').disabled=true;const msg=await legacyExport();if(!closed)el('bcLegacyResult').textContent=String(msg||'Arquivo gerado para revisão.');}catch(e){if(!closed)el('bcLegacyResult').textContent=e.message;}finally{if(!closed)el('bcLegacy').disabled=false;}};
 if(preview){el('bcStatus').textContent='Demonstração: conexão e calibração física indisponíveis.';return;}
 pending=Promise.all([api('/api/situacao'),request('status')]).then(([state,session])=>{connection=state;s=session;if(closed){void quietPause();return;}show();}).catch(e=>{if(!closed)el('bcStatus').textContent='Não foi possível consultar estado: '+e.message;});
 return pending;
}
