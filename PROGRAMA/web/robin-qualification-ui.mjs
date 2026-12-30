export function openQualification({janela,api,preview=false}){
 const c=janela('Qualificação do firmware · somente leitura',`<p>Confirme o protocolo e registre observações reais do painel. A leitura não homologa movimento, aquecimento ou impressão por USB.</p>
 <p id="rqStatus" role="status" aria-live="polite">Consultando sessão…</p>
 <button id="rqBaseline">1. Consultar identidade, unidades, posição, endstops e temperaturas</button>
 <h4>2. Registrar observações feitas pelo painel físico</h4><p>Não há comando de movimento nesta tela. Use somente o procedimento oficial seguro e não toque no hardware quente. Não faça um teste sem área livre e supervisão física.</p>
 <label>Etapa <select id="rqStage">${['homing','canto1','canto2','canto3','canto4','X','Y','Z','E'].map(x=>'<option>'+x+'</option>').join('')}</select></label>
 <button id="rqBefore">Ler antes</button><label><input id="rqObserved" type="checkbox"> Observei fisicamente a etapa realizada pelo painel, sem colisão ou anomalia.</label><button id="rqAfter">Ler depois e registrar</button>
 <h4>3. Evidência e pendências</h4><pre id="rqResult" style="white-space:pre-wrap;max-height:42vh;overflow:auto"></pre><button id="rqExport">Exportar relatório JSON</button>`);
 const e=id=>c.querySelector('#'+id); let state=null,busy=false;
 const render=()=>{
  for(const id of ['rqBaseline','rqBefore','rqAfter'])e(id).disabled=preview||busy||!state?.disponivel;
  if(state){e('rqBefore').disabled ||= !state.baseline||!!state.pendente;e('rqAfter').disabled ||= !state.pendente;
   e('rqResult').textContent=JSON.stringify({baseline:state.baseline,pendente:state.pendente,observacoes:state.observacoes,bloqueios:state.bloqueios,homologado:false,envio_usb_ativo:false},null,2);}
  e('rqExport').disabled=!state?.baseline;
 };
 const load=async()=>{if(preview){e('rqStatus').textContent='Prévia: não consulta hardware.';render();return;}try{state=await api('/api/qualificacao/robin');e('rqStatus').textContent=state.disponivel?'Sessão física ociosa; leituras aguardam sua autorização.':'Conecte uma impressora física ociosa e confirme a conexão. Nenhum envio automático.';}catch(err){e('rqStatus').textContent=err.message;}render();};
 const run=async(acao)=>{if(busy||!state?.disponivel)return;
  if(acao==='depois'&&!e('rqObserved').checked){e('rqStatus').textContent='Confirme primeiro a observação física; nenhum comando enviado.';return;}
  if(!confirm('Autoriza exclusivamente consultas de leitura da sessão atual? Nenhum movimento, aquecimento, alteração ou impressão será enviado.'))return;
  busy=true;render();e('rqStatus').textContent='Aguardando respostas correlacionadas da impressora…';
  try{state=await api('/api/qualificacao/robin',{acao,porta:state.porta,sessao:state.sessao,confirmado:true,etapa:e('rqStage').value,observado_no_painel:e('rqObserved').checked});e('rqStatus').textContent='Leituras registradas. O envio ativo por USB continua bloqueado para firmware não homologado.';e('rqObserved').checked=false;}
  catch(err){e('rqStatus').textContent='Interrompido: '+err.message;try{state=await api('/api/qualificacao/robin');}catch{state=null;}}
  finally{busy=false;render();}};
 e('rqBaseline').onclick=()=>run('leitura');e('rqBefore').onclick=()=>run('antes');e('rqAfter').onclick=()=>run('depois');
 e('rqExport').onclick=()=>{if(!state?.baseline)return;const a=document.createElement('a');const {sessao,...report}=state;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));a.href=url;a.download='mesa3d-qualificacao-leitura.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
 load();
}
