// Rail hints are deliberately inside the central canvas column, not over any buttons.
export function mountToolRailHints(root=document){
 const hint=root.querySelector('#railHint');if(!hint)return;
 const rails=[root.querySelector('#barraGizmos'),root.querySelector('#barraVista')].filter(Boolean);
 const view=root.querySelector('#vista');
 function layout(){
  if(!view)return;
  const v=view.getBoundingClientRect(),l=rails[0]?.getBoundingClientRect(),r=rails[1]?.getBoundingClientRect(),top=root.querySelector('#barraTopo')?.getBoundingClientRect(),selection=root.querySelector('#selectionToolbar')?.getBoundingClientRect();
  view.style.setProperty('--tool-safe-left',Math.ceil(l?.width?l.right-v.left+8:8)+'px');
  view.style.setProperty('--tool-safe-right',Math.ceil(r?.width?v.right-r.left+8:8)+'px');
  view.style.setProperty('--tool-safe-top',Math.ceil(Math.max(0,top?.height?top.bottom-v.top:0,selection?.height?selection.bottom-v.top:0)+8)+'px');
 }
 const resize=new ResizeObserver(layout);if(view)resize.observe(view);for(const rail of rails)resize.observe(rail);const top=root.querySelector('#barraTopo');if(top)resize.observe(top);const selection=root.querySelector('#selectionToolbar');if(selection)resize.observe(selection);
 root.defaultView?.addEventListener('resize',layout);layout();
 let current=null;
 function clear(){if(current){current.removeAttribute('aria-describedby');current=null;}hint.hidden=true;}
 function show(b){if(!b||!b.dataset.mesaHint)return;clear();current=b;hint.textContent=(b.closest('#barraVista')?'Câmera · ':'Ferramenta · ')+b.dataset.mesaHint;hint.hidden=false;b.setAttribute('aria-describedby',hint.id);}
 for(const rail of rails){
  for(const b of rail.querySelectorAll('button')){
   const caption=b.getAttribute('title')||b.getAttribute('aria-label');
   if(caption){b.dataset.mesaHint=caption;b.removeAttribute('title');if(!b.getAttribute('aria-label'))b.setAttribute('aria-label',caption);}
  }
  rail.addEventListener('pointerover',e=>{const b=e.target.closest?.('button');if(b&&rail.contains(b))show(b);});
  rail.addEventListener('pointerout',e=>{if(current&&current===e.target.closest?.('button')&&!current.contains(e.relatedTarget))clear();});
  rail.addEventListener('focusin',e=>{const b=e.target.closest?.('button');if(b&&rail.contains(b))show(b);});
  rail.addEventListener('focusout',e=>{if(current&&current===e.target.closest?.('button')&&!current.contains(e.relatedTarget))clear();});
  rail.addEventListener('pointerleave',clear);
 }
 root.addEventListener('keydown',e=>{if(e.key==='Escape')clear();});
 return {clear};
}
