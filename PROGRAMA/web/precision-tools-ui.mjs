/** Native panel helpers; no filesystem, slicer, profile or hardware access. */
import {measureDistance,measureAngle,measureCircle,snapPoint,snapIncrement,alignBounds,distributeBounds,reviewPlacement} from './precision-tools-core.mjs';
const fmt=n=>Number(n).toFixed(3).replace('.',',');
export const precisionMeasureMarkup=()=>'<h5>Precisão e atração</h5>'+
 '<p>Escolha a medição e clique nos pontos visíveis da malha. Não move nem redimensiona peças.</p>'+
 '<label>Medir <select id="pzMeasure"><option value="distance">Distância XYZ (mm)</option><option value="angle">Ângulo (°)</option><option value="circle">Círculo / diâmetro (mm)</option></select></label>'+
 '<label>Atração <select id="pzSnap"><option value="off">Livre</option><option value="vertex">Vértice</option><option value="midpoint">Meio da aresta</option><option value="edge">Aresta</option><option value="face">Face</option></select></label>'+
 '<label>Raio de atração (mm) <input id="pzRadius" type="number" min="0.001" max="10" step="0.001" value="0.5"></label>'+
 '<label>Tolerância do círculo (mm) <input id="pzTolerance" type="number" min="0.001" max="1" step="0.001" value="0.05"></label>'+
 '<p class="nota">Atração restrita à face atingida. Para validar um círculo, clique em pelo menos 4 pontos. 3 pontos apenas definem o círculo.</p>'+
 '<button id="pzClear" class="bt-pequeno">Limpar pontos</button><p id="pzCount" role="status">0 pontos</p><div id="pzResult" role="status" aria-live="polite"></div>';
export function mountPrecisionMeasure(root,{stamp,projectHit,draw,clear}){
 const get=k=>root.querySelector('#'+k);
 let points=[],disposed=false;
 const info=(msg,bad=false)=>{const n=get('pzResult');if(n){n.textContent=msg;n.dataset.error=String(bad);}};
 function showCount(){get('pzCount').textContent=points.length+' ponto(s)';}
 function syncControls(){get('pzRadius').disabled=get('pzSnap').value==='off';get('pzTolerance').disabled=get('pzMeasure').value!=='circle';}
 function reset(notice=''){points=[];clear();showCount();info(notice);}
 function fresh(){return points.every(s=>stamp(s.target)===s.stamp);}
 function click(hit){
  if(disposed)return;
  try{
   if(points.length&&!fresh())reset('Cena alterada; pontos anteriores descartados.');
   if(!hit){info('Nenhuma face atingida. Clique na superfície da peça.',true);return;}
   const q=projectHit(hit);if(!q||q.stamp==null){info('Geometria não disponível.',true);return;}
   const mode=get('pzMeasure').value, attraction=get('pzSnap').value, max=mode==='distance'?2:mode==='angle'?3:32;
   let p=q.query, detail='';
   if(attraction!=='off'){
    const input=get('pzRadius');if(!input.checkValidity()||input.value==='')throw Error('Raio inválido.');
    const r=snapPoint({...q,mode:attraction,threshold:Number(input.value)});
    if(!r.selected){info('Sem alvo dentro do raio. Aproxime o cursor ou ajuste o raio.',true);return;}
    p=r.point;detail=' Alvo a '+fmt(r.distance)+' mm do clique.';
   }
   if(points.length>=max)reset();
   if(points.some(s=>measureDistance(s.point,p).distance<1e-6)){info('Ponto repetido. Escolha outro ponto.',true);return;}
   points.push({point:[...p],target:q.target,stamp:q.stamp});
   const a=points.map(s=>s.point);
   draw(a,mode);showCount();
   if(mode==='distance'&&a.length===2){
    const r=measureDistance(...a);info(fmt(r.distance)+' mm · ΔX '+fmt(r.delta[0])+' · ΔY '+fmt(r.delta[1])+' · ΔZ '+fmt(r.delta[2])+' mm.'+detail);
   }else if(mode==='angle'&&a.length===3){
    const r=measureAngle(...a);info(fmt(r.degrees)+' ° · vértice no segundo ponto.'+detail);
   }else if(mode==='circle'&&a.length>=3){
    const input=get('pzTolerance');if(!input.checkValidity()||input.value==='')throw Error('Tolerância inválida.');
    const r=measureCircle(a,Number(input.value));
    const note=a.length===3?' · 3 pontos definem o círculo; acrescente outro para verificar.':r.consistent?' · amostras coerentes.':' · amostras incoerentes; não validar como círculo.';
    info('Ø '+fmt(r.diameter)+' mm · raio '+fmt(r.radius)+' mm · resíduo plano '+fmt(r.planarResidual)+' mm · radial '+fmt(r.radialResidual)+' mm'+note+detail,!r.consistent);
   }else info('Clique no próximo ponto.'+detail);
  }catch(e){info(e.message,true);}
 }
 get('pzClear').onclick=()=>reset('Pontos limpos.');
 get('pzMeasure').onchange=()=>{syncControls();reset('Modo de medida alterado.');};
 get('pzSnap').onchange=()=>{syncControls();reset('Modo de atração alterado.');};
 get('pzRadius').onchange=()=>reset('Raio alterado.');
 get('pzTolerance').onchange=()=>reset('Tolerância alterada.');
 syncControls();reset();
 return {click,clear:()=>reset('Pontos limpos.'),invalidate:()=>{if(points.length&&!fresh())reset('Cena alterada; pontos anteriores descartados.');},
         dispose:()=>{disposed=true;points=[];clear();}};
}
export const precisionPlacementMarkup=()=>'<p>Somente objetos selecionados serão movimentados. O resultado é uma prévia de caixas; não é teste físico ou de interseção de malha.</p>'+
 '<label>Operação <select id="ppMode"><option value="align">Alinhar</option><option value="distribute">Distribuir</option><option value="grid">Posição por passo</option></select></label>'+
 '<label>Eixo <select id="ppAxis"><option value="x">X</option><option value="y">Y</option><option value="z">Z</option></select></label>'+
 '<label>Referência <select id="ppWhich"><option value="min">Mínimo</option><option value="center">Centro</option><option value="max">Máximo</option></select></label>'+
 '<label>Âncora <select id="ppAnchor"></select></label>'+
 '<label>Folga de distribuição (mm; vazio preserva extensão) <input id="ppGap" type="number" min="0" step="0.01"></label>'+
 '<label>Passo (mm) <input id="ppStep" type="number" min="0.001" max="1000" step="0.001" value="0.1"></label>'+
 '<label>Folga de revisão (mm) <input id="ppClearance" type="number" min="0" max="100" step="0.01" value="0"></label>'+
 '<p id="ppResult" role="status" aria-live="polite"></p><div id="ppMoves"></div>'+
 '<button id="ppPreview" class="bt-pequeno">Recalcular prévia</button> <button id="ppApply" class="principal" disabled>Aplicar deslocamentos</button>';
export function mountPrecisionPlacement(root,{collect,draw,clear,apply}){
 const get=k=>root.querySelector('#'+k);
 const start=collect();let plan=null;
 const selected=start.selected;
 for(const item of selected){const o=document.createElement('option');o.value=item.id;o.textContent=item.label||item.id;get('ppAnchor').append(o);}
 function output(msg,bad=false){get('ppResult').textContent=msg;get('ppResult').dataset.error=String(bad);}
 function invalidate(){plan=null;get('ppApply').disabled=true;get('ppMoves').replaceChildren();clear();}
 function preview(){
  invalidate();
  const selectedMode=get('ppMode').value;get('ppWhich').disabled=get('ppAnchor').disabled=selectedMode==='distribute';get('ppGap').disabled=selectedMode!=='distribute';get('ppStep').disabled=selectedMode!=='grid';
  try{
   const now=collect();if(now.stamp!==start.stamp)throw Error('A seleção ou cena mudou. Feche e reabra para atualizar a prévia.');
   if(!selected.length)throw Error('Selecione peças primeiro.');
   const axis=get('ppAxis').value,which=get('ppWhich').value,anchorId=get('ppAnchor').value,mode=get('ppMode').value;
   const gapInput=get('ppGap'),stepInput=get('ppStep'),clearance=get('ppClearance');
   if(!clearance.checkValidity()||clearance.value==='')throw Error('Folga de revisão inválida.');
   let r;
   if(mode==='align')r=alignBounds(selected,{axis,which,anchorId});
   else if(mode==='distribute'){
    if(!gapInput.checkValidity())throw Error('Folga inválida.');
    r=distributeBounds(selected,{axis,gap:gapInput.value===''?null:Number(gapInput.value)});
   }else{
    if(!stepInput.checkValidity()||stepInput.value==='')throw Error('Passo inválido.');
    const i=['x','y','z'].indexOf(axis),a=selected.find(x=>x.id===anchorId);
    if(!a||i<0)throw Error('Selecione uma âncora válida.');
    // Translate every selected rigid unit together, preserving relative spacing.
    const v=which==='min'?a.min[i]:which==='max'?a.max[i]:(a.min[i]+a.max[i])/2;
    const d=snapIncrement(v,Number(stepInput.value))-v;
    r={operation:'grid',translations:selected.map(x=>({id:x.id,delta:[0,1,2].map(j=>i===j?d:0)}))};
   }
   const q=reviewPlacement(now.boxes,r.translations,now.bed,{clearance:Number(clearance.value)});
   const moved=new Set(r.translations.filter(t=>t.delta.some(x=>Math.abs(x)>1e-9)).map(t=>t.id));
   const targetIds=new Set(selected.map(x=>x.id));
   // Existing unrelated overlaps/outside are still native fatiamento blockers,
   // but they are not a reason to falsely assert these transforms cause a clash.
   const outside=q.outside.filter(x=>targetIds.has(x));
   const collisions=q.possibleInterference.filter(([a,b])=>moved.has(a)||moved.has(b));
   for(const t of r.translations){const n=document.createElement('p');const box=selected.find(x=>x.id===t.id);n.textContent=(box.label||box.id)+' · ΔX '+fmt(t.delta[0])+' · ΔY '+fmt(t.delta[1])+' · ΔZ '+fmt(t.delta[2])+' mm';get('ppMoves').append(n);}
   draw(q.boxes.filter(x=>targetIds.has(x.id)),new Set(outside.concat(collisions.flat())));
   if(outside.length||collisions.length){output('Revisão bloqueada: '+outside.length+' fora da mesa; '+collisions.length+' possíveis interferências entre caixas.',true);return;}
   if(!moved.size){output('Nenhum deslocamento necessário.');return;}
   plan={stamp:now.stamp,translations:r.translations};
   output('Prévia pronta · '+moved.size+' unidade(s) movimentada(s). '+(mode==='distribute'?'Folga '+fmt(r.gap)+' mm; primeira unidade no eixo fixa. ':'')+'Sem certificação física.');get('ppApply').disabled=false;
  }catch(e){output(e.message,true);}
 }
 get('ppPreview').onclick=preview;
 for(const k of ['ppMode','ppAxis','ppWhich','ppAnchor','ppGap','ppStep','ppClearance']){get(k).onchange=preview;if(get(k).tagName==='INPUT')get(k).oninput=preview;}
 get('ppApply').onclick=()=>{
  try{
   if(!plan||get('ppApply').disabled)return;
   if(collect().stamp!==plan.stamp)throw Error('Cena alterada; operação cancelada.');
   const chosen=plan;invalidate();apply(chosen.translations,chosen.stamp);
  }catch(e){invalidate();output(e.message,true);}
 };
 if(selected.length===1)get('ppMode').value='grid';preview();
 return {dispose:()=>{invalidate();}};
}
