const topo=document.querySelector('#topo');
new ResizeObserver(()=>{document.querySelector('main').style.top=topo.offsetHeight+'px';}).observe(topo);
const painel=document.querySelector('#btPainel');
painel.onclick=()=>{const fechado=document.body.classList.toggle('painel-fechado');painel.setAttribute('aria-expanded',String(!fechado));window.dispatchEvent(new Event('resize'));};
document.querySelector('#btDiagnostico').onclick=async()=>{
 const modal=document.querySelector('#modal'); modal.querySelector('h3').textContent='Diagnóstico do ambiente'; const c=modal.querySelector('.modal-corpo');c.textContent='Verificando…';modal.hidden=false;
 try{const r=await fetch('/api/estado');if(!r.ok)throw Error('Servidor indisponível');const d=await r.json();c.textContent='';for(const [k,v] of Object.entries({'Versão':d.versao,'Motor SCAN3D':d.scan3d?'Arquivo localizado (não garante dependências)':'Não localizado — fatiamento bloqueado','Saída':d.saida,'Simulações':d.simulacao,'GEP':d.gep})){const p=document.createElement('p');p.textContent=k+': '+v;c.append(p)}}catch(e){c.textContent=e.message}
};
