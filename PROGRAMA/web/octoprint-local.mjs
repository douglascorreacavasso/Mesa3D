// Local OctoPrint monitoring only. Never opens a serial port or sends a print command.
export function hostSummary(s) {
  if(!s || !s.servico_local)return 'OctoPrint local não encontrado.';
  if(s.propriedade_comprovada)return 'OctoPrint está usando '+s.porta+(s.baud?' · '+s.baud+' baud':'')+'. USB direto nessa porta bloqueado.';
  if(s.identificado&&s.estado==='desconectado')return 'OctoPrint local identificado, conexão fechada.';
  if(s.identificado)return 'OctoPrint local identificado; estado da COM não confirmado.';
  return 'Serviço local em 127.0.0.1:5000; estado do host/COM não confirmado.';
}
export function knownConflict(s,target){return !!(s?.propriedade_comprovada&&s.porta===target);}
export function needsExclusive(s,target){return !!(s?.servico_local&&s.conflito_potencial&&!knownConflict(s,target)&&!(s.propriedade_comprovada&&s.porta!==target));}
export function openOctoPrintStatus({janela,api,preview=false}){
  let closed=false,busy=false,timer=null;
  const c=janela('OctoPrint local · acompanhamento', `<section><p id="opHostState" role="status">Consultando somente o host local…</p>
    <progress id="opPrintProgress" max="100" hidden aria-label="Progresso reportado pelo OctoPrint"></progress><p id="opPrintState"></p>
    <dl><dt>Conexão / identidade declarada</dt><dd id="opIdentity">—</dd><dt>Temperaturas reportadas</dt><dd id="opTemperatures">—</dd></dl>
    <p id="opHelp" class="nota"></p><button id="opRefresh">Atualizar estado</button>
    <p class="nota">Este modo não abre COM, não conecta/desconecta o OctoPrint, não envia impressão, não movimenta nem aquece. O progresso informado pelo host não comprova movimento ou deposição.</p>
    <p class="nota">O endereço fixo é http://127.0.0.1:5000/. Configure uma chave exclusiva da Mesa3D no ambiente do programa (MESA3D_OCTOPRINT_API_KEY) para leitura autorizada; nenhuma chave de outro programa é usada.</p></section>`,()=>{closed=true;if(timer)clearInterval(timer);});
  const el=id=>c.querySelector('#'+id);
  const refresh=async()=>{
    if(closed||busy)return;busy=true;el('opRefresh').disabled=true;
    try{
      if(preview){el('opHostState').textContent='Demonstração: host físico não consultado.';return;}
      const s=await api('/api/octoprint/status');if(closed)return;
      el('opHostState').textContent=hostSummary(s);
      el('opHelp').textContent=s.aviso||'Nenhuma conexão externa comprovada.';
      el('opIdentity').textContent=[s.estado_octoprint,s.porta,s.baud?String(s.baud)+' baud':'',s.perfil_declarado?'perfil OctoPrint: '+s.perfil_declarado:'','Firmware físico NÃO confirmado pela Mesa3D'].filter(Boolean).join(' · ');
      const progress=el('opPrintProgress');progress.hidden=typeof s.progresso_reportado!=='number';if(!progress.hidden)progress.value=s.progresso_reportado;
      el('opPrintState').textContent=[s.estado_job,typeof s.progresso_reportado==='number'?s.progresso_reportado.toFixed(1)+'% reportado':''].filter(Boolean).join(' · ');
      el('opTemperatures').textContent=Object.entries(s.temperaturas||{}).map(([k,v])=>k+' '+(v.actual??'?')+' / '+(v.target??'?')+' °C').join(' · ')||'—';
    }catch(e){if(!closed)el('opHostState').textContent='Estado desconhecido: não foi possível consultar o host local.';}
    finally{busy=false;if(!closed)el('opRefresh').disabled=false;}
  };
  el('opRefresh').onclick=refresh;refresh();if(!preview)timer=setInterval(refresh,5000);
}
