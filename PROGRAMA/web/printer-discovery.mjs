import {hostSummary} from './octoprint-local.mjs';
// Passive discovery state machine. Explicit UI actions lead to a second, separate connection review.
export function summarizeInventory(data) {
  if (!data || !Array.isArray(data.portas_sistema)) throw Error('Inventário de portas inválido.');
  const ports = [...new Map(data.portas_sistema
    .filter(p => p && /^COM[1-9]\d*$/i.test(String(p.porta || '')))
    .map(p => [p.porta.toUpperCase(), {
      port: p.porta.toUpperCase(),
      name: String(p.nome || p.descricao || p.fabricante || 'porta serial').slice(0,180),
      probable: p.provavel === 'impressora',
    }])).values()];
  const connected = data.conectado && typeof data.conectado.porta === 'string' ? data.conectado.porta : '';
  const x=data.conectado||{};
  const identity={modelo:String(x.modelo||'').slice(0,180),m115_ack:x.m115_ack===true,firmware_conflito:x.firmware_conflito,firmware_origem:String(x.firmware_origem||'')};
  return {ports,connected,identity,octoprint:data.octoprint||null,state:connected?'connected':ports.length?'candidate':'none'};
}

export async function requestInventory(path, fetcher=fetch) {
  const controller = new AbortController();
  const timeout = setTimeout(()=>controller.abort(), path.endsWith('/pnp') ? 25000 : 12000);
  try {
    const response = await fetcher(path,{signal:controller.signal});
    const data = await response.json();
    if (!response.ok || data?.erro) throw Error(data?.erro || response.statusText || 'Servidor indisponível.');
    return data;
  } catch(error) {
    if(error?.name==='AbortError') throw Error('O inventário excedeu o prazo de resposta.');
    throw error;
  } finally {clearTimeout(timeout);}
}

export async function scanPassive(request, progress) {
  progress(0, 2, '1/2 · Consultando portas no sistema, sem abrir COM…');
  const data = await request('/api/impressoras');
  progress(1, 2, '2/2 · Classificando evidências de dispositivos…');
  const result = summarizeInventory(data);
  progress(2, 2, 'Concluído · 2/2 etapas');
  return result;
}

export async function scanDeep(request, progress) {
  progress(0, 3, '1/3 · Consultando dispositivos PnP presentes no Windows…');
  const pnp = await request('/api/deteccao/pnp');
  if (!pnp || !Array.isArray(pnp.dispositivos)) throw Error('Inventário PnP inválido.');
  progress(1, 3, '2/3 · Reconsultando portas COM disponíveis…');
  const data = await request('/api/impressoras');
  progress(2, 3, '3/3 · Relacionando evidências de dispositivos e portas…');
  const inventory = summarizeInventory(data);
  progress(3, 3, 'Concluído · 3/3 etapas');
  return {...inventory, deep: pnp};
}

export function mountDetection({root, request, openPanel, openOcto=()=>{}, preview=false, interval=5000, doc=document, onInventory=()=>{}}) {
  if (!root) return null;
  const el = id => root.querySelector('#'+id);
  const scan = el('mdDetectScan'), text = el('mdDetectState'), phase = el('mdDetectPhase'),
    progress = el('mdDetectProgress'), actions = el('mdDetectActions'),
    port = el('mdDetectPort'), review = el('mdDetectReview'), decline = el('mdDetectDecline'),
    deep = el('mdDetectDeep'), detail = el('mdDetectDetail'),
    popover = el('mdDetectPopover'), dismiss = el('mdDetectDismiss'), badge = el('mdDetectBadge'), octo=el('mdDetectOcto');
  let busy=false, previous='', result=null, muted=false;
  function openDetails(open) {
    if(!popover) return;
    popover.hidden=!open;
    scan.setAttribute('aria-expanded', String(open));
  }
  function showBadge(label) {
    if(badge){badge.textContent=label;badge.hidden=!label;}
    scan.title=text.textContent;
  }
  function paintProgress(done,total,label) {
    phase.textContent=label+' ('+Math.round(done/total*100)+'% das etapas)'; progress.max=total; progress.value=done;
    progress.hidden=false;
  }
  function signature(r) {return JSON.stringify([r.connected,r.ports,r.identity,r.octoprint]);}
  function render(r, explicit=false) {
    const sig=signature(r), changed=sig!==previous;
    if(changed || explicit) muted=false;
    previous=sig; result=r;onInventory(r);
    root.dataset.state=r.state;
    const old=port.value; port.replaceChildren();
    for(const p of r.ports) {
      const opt=doc.createElement('option'); opt.value=p.port; opt.textContent=p.port+' · '+p.name+(p.probable?' (possível impressora)':'');
      port.append(opt);
    }
    if(r.ports.some(p=>p.port===old))port.value=old;
    const candidate=r.state==='candidate', empty=r.state==='none';
    port.hidden=!candidate || muted; review.hidden=!candidate || muted;
    decline.hidden=(!candidate&&!empty)||muted;
    deep.hidden=!empty || muted;
    decline.textContent=candidate?'Não, depois':'Não, não está ligada';
    actions.hidden=muted||r.state==='connected';
    scan.classList.toggle('md-detect-attention',r.state!=='connected' && !muted);
    if(r.state==='connected') {
      text.textContent=r.connected==='VIRTUAL'?'Simulação virtual ativa; não é impressora física.':'Conexão ativa: '+r.connected+'.';
      showBadge(r.connected);
      detail.textContent='Abra o painel de impressora para consultar o estado.';
      review.hidden=false; review.textContent='Abrir painel de impressora'; actions.hidden=false;
    } else if(candidate) {
      text.textContent=r.ports.length+' porta(s) COM detectada(s). Possível impressora; firmware ainda não confirmado.';
      showBadge(String(r.ports.length)+' COM');
      detail.textContent=muted?'Conexão adiada. Você pode detectar novamente.':'É a sua impressora? Selecione a porta e revise a conexão.';
      review.textContent='Sim, revisar conexão';
    } else {
      text.textContent='Nenhuma porta COM disponível no momento.';
      showBadge('0 COM');
      detail.textContent=muted?'Busca adiada. Nenhuma porta foi aberta.':'A impressora está ligada e conectada ao USB?';
    }
    if(octo)octo.hidden=!r.octoprint?.servico_local;
    if(r.octoprint?.servico_local){detail.textContent+=' '+hostSummary(r.octoprint);if(candidate)review.textContent='Revisar USB direto / OctoPrint';}
    if(r.deep && !muted){
      const d=r.deep;
      if(!d.suportado)detail.textContent=d.aviso||'Inventário PnP profundo indisponível.';
      else if(!r.ports.length){
        const listed=d.dispositivos.slice(0,4).map(x=>String(x.nome||'Dispositivo')+' ['+String(x.status||'?')+']').join('; ');
        detail.textContent=d.dispositivos.length?'PnP encontrou '+d.dispositivos.length+' dispositivo(s)/ponte(s) candidata(s), sem COM disponível: '+listed+'. Não confirme identidade; confira driver/cabo no Windows.':'PnP não encontrou pontes/portas candidatas. Confira energia, cabo USB de dados e driver no Windows.';
      }
    }
  }
  async function run({silent=false,deepScan=false}={}) {
    if(busy || preview) return;
    busy=true; scan.disabled=true; deep.disabled=true; review.disabled=true;
    // A poll must not erase deep-scan results or repeatedly ask the same operator.
    try{
      if(silent){
        const next=summarizeInventory(await request('/api/impressoras'));
        if(signature(next)!==previous){render(next);phase.textContent='Inventário passivo atualizado.';progress.hidden=true;}
      }else{
        root.dataset.state='scanning'; scan.classList.remove('md-detect-attention');
        text.textContent=deepScan?'Busca profunda passiva em andamento…':'Detectando possíveis impressoras…';
        showBadge('⋯');
        detail.textContent='Nenhuma porta serial será aberta durante a busca.';
        actions.hidden=true;
        const next=await (deepScan?scanDeep:scanPassive)(request,paintProgress);
        render(next,true);
      }
    }catch(error){
      if(!silent || root.dataset.state!=='error'){
        root.dataset.state='error'; text.textContent='Não foi possível concluir a detecção.';
        showBadge('Erro');
        phase.textContent='Falhou: '+String(error?.message||error); progress.hidden=true;
        detail.textContent='O resultado é desconhecido. Clique em Detectar impressora para tentar novamente.';
        actions.hidden=true; scan.classList.add('md-detect-attention'); previous=''; result=null;onInventory(null);
      }
    }finally{busy=false; scan.disabled=false; deep.disabled=false; review.disabled=false;}
  }
  scan.addEventListener('click',()=>{openDetails(true);return run();});
  dismiss?.addEventListener('click',()=>{openDetails(false);scan.focus?.();});
  octo?.addEventListener('click',()=>{openDetails(false);openOcto();});
  popover?.addEventListener('keydown',e=>{if(e.key==='Escape'){openDetails(false);scan.focus?.();}});
  deep.addEventListener('click',()=>run({deepScan:true}));
  review.addEventListener('click',()=>{
    if(busy || !result) return;
    const target=result.connected||port.value;
    if(target){openDetails(false);openPanel(target);} // Selection/review only. No POST or COM open here.
  });
  decline.addEventListener('click',()=>{if(result&&!busy){muted=true;render(result);openDetails(false);}});
  if(preview){
    root.dataset.state='preview'; text.textContent='Demonstração: detecção física indisponível.';showBadge('Demo');
    actions.hidden=true; detail.textContent='Use o programa instalado no Windows.'; scan.disabled=true;
    return {dispose(){}};
  }
  run();
  const timer=setInterval(()=>{run({silent:true});},interval);
  return {dispose(){clearInterval(timer);}, scan:run};
}
