/* In-app tool pages. Keep the main workbench alive; never navigate the parent. */
const PAGES=new Map([
  ['manual.html','Manual'],['gerencia.html','Motores'],['conhecimento.html','Conhecimento'],
  ['ferramentas-gcode.html','Ferramentas de G-code'],['central.html','Central universal'],
  ['/distribuicao/','Instalação']
]);
export function mountInternalPages(doc=document){
  let dialog=null,frame=null,heading=null,previous=null;
  const close=()=>dialog?.open&&dialog.close();
  function build(){
    if(dialog)return;
    dialog=doc.createElement('dialog');dialog.id='mesaInternalDialog';dialog.setAttribute('aria-labelledby','mesaInternalTitle');
    dialog.innerHTML='<div class="mesa-page-head"><h2 id="mesaInternalTitle"></h2><button type="button" class="bt-topo" id="mesaInternalBack">← Voltar à Mesa</button><button type="button" class="bt-topo" id="mesaInternalClose" aria-label="Fechar página interna">×</button></div><iframe id="mesaInternalFrame" title="Página interna Mesa3D"></iframe>';
    doc.body.append(dialog);
    heading=dialog.querySelector('#mesaInternalTitle');frame=dialog.querySelector('iframe');
    dialog.querySelector('#mesaInternalBack').onclick=close;dialog.querySelector('#mesaInternalClose').onclick=close;
    dialog.addEventListener('close',()=>{
      frame.src='about:blank';
      previous?.focus?.();previous=null;
    });
    frame.addEventListener('load',()=>{
      if(!dialog.open)return;
      try{
        const inner=frame.contentDocument;
        if(!inner||inner.location.origin!==doc.location.origin)return;
        inner.addEventListener('click',e=>{
          const link=e.target.closest?.('a[data-mesa-return]');
          if(link){e.preventDefault();e.stopPropagation();close();}
        },true);
        inner.addEventListener('keydown',e=>{if(e.key==='Escape'){e.preventDefault();close();}});
      }catch(_){/* The explicit close button always stays outside the frame. */}
    });
  }
  function open(path){
    if(!PAGES.has(path))return false;
    const target=new URL(path,doc.baseURI);
    if(target.origin!==doc.location.origin)return false;
    build();previous=doc.activeElement;
    heading.textContent=PAGES.get(path);
    frame.title=PAGES.get(path)+' · Mesa 3D';
    frame.src=target.href;
    if(!dialog.open)dialog.showModal();
    dialog.querySelector('#mesaInternalBack').focus();
    return true;
  }
  doc.addEventListener('click',e=>{
    const control=e.target.closest?.('[data-mesa-page]');
    if(!control||e.button>0||e.ctrlKey||e.metaKey||e.shiftKey||e.altKey)return;
    const path=control.dataset.mesaPage;
    if(path==='/distribuicao/'&&window.MESA_PREVIEW)return;
    if(open(path)){e.preventDefault();e.stopPropagation();}
  },true);
  return {open,close};
}
