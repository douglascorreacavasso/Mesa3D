// main segue o fluxo flex do cabeçalho; não duplique o deslocamento em JS.
const painel=document.querySelector('#btPainel');
function setPanelClosed(fechado){document.body.classList.toggle('painel-fechado',fechado);painel.setAttribute('aria-expanded',String(!fechado));painel.textContent=fechado?'→':'←';painel.title=fechado?'Expandir painel':'Recolher painel';painel.setAttribute('aria-label',painel.title);window.dispatchEvent(new Event('resize'));}
let panelStored=false;try{panelStored=localStorage.getItem('mesaPanelClosed')==='1';}catch(_){}
setPanelClosed(panelStored);
painel.onclick=()=>{const fechado=!document.body.classList.contains('painel-fechado');setPanelClosed(fechado);try{localStorage.setItem('mesaPanelClosed',fechado?'1':'0');}catch(_){}};

document.querySelector('#btDiagnostico').onclick=async()=>{
 const modal=document.querySelector('#modal'); modal.querySelector('h3').textContent='Diagnosticar conexão com a impressora (sem abrir portas)';
 const c=modal.querySelector('.modal-corpo'); c.replaceChildren(); modal.hidden=false;
 const state=document.createElement('p'); state.setAttribute('role','status'); state.setAttribute('aria-live','polite');
 const progress=document.createElement('progress'); progress.setAttribute('aria-label','Progresso do diagnóstico da conexão'); progress.max=2;progress.value=0;
 const summary=document.createElement('div'); c.append(state,progress,summary);
 const mounted=()=>!modal.hidden&&c.contains(progress);
 const step=(done,label)=>{if(mounted()){progress.value=done;state.textContent=label+' ('+Math.round(done/progress.max*100)+'% das etapas)';}};
 const line=(label,value)=>{if(mounted()){const p=document.createElement('p');p.textContent=label+': '+value; summary.append(p);}};
 try{
  step(0,'1/2 · Conferindo resposta do servidor e informações do ambiente…');
  const {requestInventory,summarizeInventory}=await import('./printer-discovery.mjs');
  const d=await requestInventory('/api/estado'); if(!mounted())return;
  line('Servidor','Respondeu');
  line('Versão',String(d.versao||'não informada'));
  line('Motor SCAN3D',d.scan3d?'Presença declarada pelo servidor (não prova todas as dependências)':'Não localizado pelo servidor');
  if(window.MESA_PREVIEW){
   progress.max=1;line('Inventário físico','Indisponível na demonstração');step(1,'Concluído · demonstração');
   return;
  }
  step(1,'2/2 · Consultando inventário COM pelo sistema, sem abrir portas…');
  const inventory=summarizeInventory(await requestInventory('/api/impressoras'));if(!mounted())return;
  line('Portas disponíveis',inventory.ports.length?inventory.ports.map(p=>p.port).join(', '):'Nenhuma porta COM disponível');
  line('Conexão',inventory.connected||'Não estabelecida');
  line('Limite','Não foram abertos dispositivos, verificado firmware nem enviado comando.');
  step(2,'Concluído · 2/2 verificações');
 }catch(error){
  if(mounted()){
   state.textContent='Diagnóstico interrompido: '+String(error?.message||error)+'. Verificações seguintes não realizadas.';
   line('Limite','Nenhum comando enviado à impressora.');
  }
 }
};
