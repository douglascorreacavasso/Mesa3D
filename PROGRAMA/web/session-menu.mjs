// Explicit local session controls; no automatic restore or physical state.
const ROUTES={
 manual:['restoreSession','/api/sessao'],
 manualPrevious:['previousSession','/api/sessao/anterior'],
 automatic:['autoRecover','/api/autosave'],
 automaticPrevious:['autoPrevious','/api/autosave/anterior']
};
const keys=Object.keys(ROUTES);
const validMeta=(m,auto)=>m?.available===true&&Number.isFinite(m.saved)&&m.saved>0&&Number.isInteger(m.objects)&&m.objects>=0&&m.objects<=128&&(!auto||Number.isInteger(m.revision)&&m.revision>0);
const stamp=m=>new Date(m.saved*1000).toLocaleString('pt-BR');
export function mountSessionMenu({api,encode,restore,notice,ask=message=>window.confirm(message),intervalMs=30000}){
 const $=id=>document.getElementById(id), menu=$('sessionMenu'),root=$('sessionControl'),toggle=$('sessionMenuToggle'),save=$('saveSession');
 let metadata={},active=false,busy=false,revision=0,last=null,refreshGeneration=0,label='desativado';
 function render(){
  root.dataset.auto=String(active);
  $('sessionAutoStatus').textContent='Automático '+label;
  $('sessionAutoLabel').textContent=(active?'Desativar':'Ativar')+' salvamento automático';
  save.title=active?'Salvar agora · automático ativo':'Salvar a bancada agora · automático desativado';
  for(const id of ['saveSession','sessionSaveNow','autoSession'])$(id).disabled=busy;
  for(const key of keys){
   const m=metadata[key],valid=validMeta(m,key.startsWith('automatic'));
   $(ROUTES[key][0]).disabled=busy||!valid;
   menu.querySelector('[data-status="'+key+'"]').textContent=valid?'Salvo '+stamp(m)+' · '+m.objects+' objeto(s)'+(m.revision?' · revisão '+m.revision:''):m?.error?'Arquivo não validado; recuperação indisponível.':m?'Nenhum ponto salvo.':'Consultando pontos salvos…';
  }
 }
 async function refresh(){
  const gen=++refreshGeneration;
  try{
   const m=await api('/api/sessao/status');
   if(gen===refreshGeneration){metadata=Object.fromEntries(keys.map(k=>[k,m?.[k]||{error:true}]));$('sessionMenuStatus').textContent='Recuperar substitui a bancada atual somente após confirmação.';render();}
   return gen===refreshGeneration?metadata:null;
  }catch(e){if(gen===refreshGeneration){metadata=Object.fromEntries(keys.map(k=>[k,{error:true}]));$('sessionMenuStatus').textContent='Não foi possível verificar os pontos salvos.';render();}return null;}
 }
 function position(){
  if(menu.hidden)return;
  const r=root.getBoundingClientRect();menu.style.left=Math.max(8,Math.min(r.left,innerWidth-menu.offsetWidth-8))+'px';
  const below=innerHeight-r.bottom-8,above=r.top-8;
  menu.style.maxHeight=Math.max(80,Math.max(below,above))+'px';
  menu.style.top=(below>=menu.offsetHeight||below>=above?Math.min(r.bottom+4,innerHeight-menu.offsetHeight-8):Math.max(8,r.top-menu.offsetHeight-4))+'px';
 }
 function close(focus=false){menu.hidden=true;toggle.setAttribute('aria-expanded','false');if(focus)toggle.focus();}
 function open(){metadata={};render();menu.hidden=false;toggle.setAttribute('aria-expanded','true');position();void refresh().then(position);}
 toggle.disabled=false;toggle.onclick=()=>menu.hidden?open():close(true);
 document.addEventListener('pointerdown',e=>{if(!menu.hidden&&!menu.contains(e.target)&&!root.contains(e.target))close();});
 document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!menu.hidden){e.preventDefault();close(true);}});
 window.addEventListener('resize',position);window.addEventListener('scroll',position,true);
 function pause(status='desativado'){active=false;label=status;render();}
 async function tick(){
  if(!active||busy||document.hidden)return;
  busy=true;render();
  try{
   const d=encode(),k=JSON.stringify(d.objetos);
   if(k===last)return;
   const r=await api('/api/autosave',{...d,revision});
   if(!r.ok){pause('em conflito');notice('Outro aplicativo salvou o checkpoint. O automático foi desativado; recupere ou ative novamente.',true);return;}
   revision=r.revision;last=k;label='ativo · salvo';
  }catch(e){pause('desativado por erro');notice('Salvamento automático: '+e.message,true);}
  finally{busy=false;render();if(!menu.hidden)void refresh();}
 }
 async function manual(){
  if(busy)return;busy=true;render();
  try{const r=await api('/api/sessao',encode());if(!r?.ok)throw Error('O salvamento não foi confirmado.');notice('Sessão salva no computador.');}
  catch(e){notice(e.message,true);}finally{busy=false;render();if(!menu.hidden)void refresh();}
 }
 save.onclick=manual;$('sessionSaveNow').onclick=manual;
 $('autoSession').onclick=async()=>{
  if(busy)return;
  if(active){pause();return;}
  busy=true;render();
  try{
   const m=(await refresh())?.automatic;
   if(!m||m.error)throw Error('Não foi possível verificar o checkpoint automático; nada foi sobrescrito.');
   if(m.available&&!validMeta(m,true))throw Error('Checkpoint automático inválido; nada foi sobrescrito.');
   if(m.available&&!ask('Existe um salvamento automático. Ativar a partir da bancada atual poderá substituir esse ponto. Continuar?'))return;
   revision=m.available?m.revision:0;last=null;active=true;label='ativo';
  }catch(e){notice(e.message,true);pause();}
  finally{busy=false;render();}
  if(active)await tick();
 };
 for(const key of keys){const [id,path]=ROUTES[key];$(id).onclick=async()=>{
  if(busy||!validMeta(metadata[key],key.startsWith('automatic')))return;
  busy=true;const priorActive=active;pause();render();
  try{
   const m=(await refresh())?.[key];
   if(!validMeta(m,key.startsWith('automatic')))throw Error('Nenhum ponto salvo válido.');
   const result=await restore(path);
   if(result===false&&priorActive){active=true;label='ativo';}
   if(result!==false){close();notice('Bancada recuperada. Salvamento automático permanece desativado.');}
  }catch(e){notice(e.message,true);}finally{busy=false;render();if(!menu.hidden)void refresh();}
 };}
 const timer=setInterval(tick,intervalMs);render();
 return {refresh,tick,dispose:()=>{clearInterval(timer);close();}};
}
