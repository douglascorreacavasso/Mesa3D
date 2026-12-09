export function fitFactor(size, bed, margin=2){
 if(!Array.isArray(size)||!Array.isArray(bed)||size.length!==3||bed.length!==3||!Number.isFinite(margin)||margin<0||size.some(x=>!Number.isFinite(x)||x<0)||bed.some(x=>!Number.isFinite(x)||x<=2*margin))throw Error('Dimensões inválidas');
 const limits=size.map((x,i)=>x>0?(bed[i]-(i===2?margin:2*margin))/x:Infinity);
 const f=Math.min(1,...limits);if(!(f>0))throw Error('Peça não cabe');return f;
}
export function nextIndex(n,current){return n>0?(current+1+n)%n:-1;}
export function zoomDistance(current,factor){if(!Number.isFinite(current)||current<=0||!Number.isFinite(factor)||factor<=0)throw Error('Zoom inválido');return Math.max(2,Math.min(3500,current*factor));}
// mm internally; cm entered by user. Preserve relative positions around common anchor.
export function referenceFactor(currentMm,targetCm){
 const n=typeof targetCm==='string'?Number(targetCm.trim().replace(',','.')):targetCm;
 if(!Number.isFinite(currentMm)||currentMm<=1e-8||!Number.isFinite(n)||n<=0)throw Error('Medida inválida: informe centímetros positivos.');
 const f=n*10/currentMm;if(!Number.isFinite(f)||f<1e-6||f>1e6)throw Error('Fator fora da faixa segura de edição.');return f;
}
export function scaleAssembly(items,anchor,f){
 if(!Array.isArray(items)||!items.length||!Array.isArray(anchor)||anchor.length!==3||!anchor.every(Number.isFinite)||!Number.isFinite(f)||f<=0)throw Error('Conjunto inválido');
 return items.map(t=>{if(!Array.isArray(t.p)||!Array.isArray(t.s)||t.p.length!==3||t.s.length!==3||![...t.p,...t.s].every(Number.isFinite))throw Error('Transformação inválida');const p=t.p.map((x,i)=>anchor[i]+(x-anchor[i])*f),s=t.s.map(x=>x*f);if(![...p,...s].every(Number.isFinite))throw Error('Transformação excede limites');return {p,s};});
}
