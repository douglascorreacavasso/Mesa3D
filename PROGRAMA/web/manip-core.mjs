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

/** Locale-friendly strict decimal: accepts 12,34 or 12.34, and valid grouped values. */
export function parseDecimal(input){
 const s=String(input??'').trim();
 if(!s)return null;
 let normalized=s;
 if(s.includes(',')&&s.includes('.')){
  const decimal=s.lastIndexOf(',')>s.lastIndexOf('.')?',':'.';
  const group=decimal===','?'.':',';
  const escaped=group==='.'?'\\.':',';
  const dec=decimal==='.'?'\\.':',';
  if(!new RegExp('^[+-]?\\d{1,3}(?:'+escaped+'\\d{3})+'+dec+'\\d+$').test(s))return null;
  normalized=s.split(group).join('').replace(decimal,'.');
 }else{
  if(!/^[+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)$/.test(s))return null;
  normalized=s.replace(',','.');
 }
 const n=Number(normalized);return Number.isFinite(n)?n:null;
}
export function measurementFactor(distance,real){
 if(!Number.isFinite(distance)||distance<=1e-6)throw Error('Os dois pontos devem ser distintos.');
 if(!Number.isFinite(real)||real<=0)throw Error('Informe a medida positiva em milímetros.');
 const f=real/distance;if(!Number.isFinite(f)||f<1e-6||f>1e6)throw Error('Fator de escala fora da faixa segura.');
 return f;
}

// Reference scaling is geometry editing, never printer or material compensation.
export function uniformReferencePlan({size,axis,value,unit='mm',landmarkDelta=null,secondAxis=null,secondValue=null,secondUnit='mm',faithful=false,scales=[]}={}){
 const ids=['x','y','z'],validVector=a=>Array.isArray(a)&&a.length===3&&a.every(Number.isFinite);
 if(!validVector(size)||size.some(n=>n<=1e-6))throw Error('A referência precisa de uma peça 3D com dimensões positivas.');
 if(!['mm','cm'].includes(unit)||!['mm','cm'].includes(secondUnit))throw Error('Unidade inválida.');
 const n=parseDecimal(value);if(n===null||n<=0)throw Error('Informe a medida física positiva.');
 const measured=n*(unit==='cm'?10:1);
 const index=ids.indexOf(axis),landmark=axis==='landmark';
 if(index<0&&!landmark)throw Error('Escolha explicitamente a dimensão de referência ou os dois pontos.');
 const delta=landmark&&validVector(landmarkDelta)?landmarkDelta:null;
 const current=landmark&&delta?Math.hypot(...delta):index>=0?size[index]:NaN;
 const factor=measurementFactor(current,measured);
 const result=size.map(x=>x*factor);
 if(!result.every(x=>Number.isFinite(x)&&x>1e-6))throw Error('Resultado dimensional inválido.');
 const errors=[];const warnings=[];
 if(faithful!==true)errors.push('Confirme que a geometria, a seleção e a orientação representam a mesma peça física. Uma única medida não recupera uma geometria diferente.');
 if(!Array.isArray(scales)||!scales.length||scales.some(s=>!validVector(s)||s.some(x=>x<=0)||Math.max(...s)-Math.min(...s)>1e-6*Math.max(...s)))
  errors.push('Há escala anisotrópica, espelhamento ou transformação inválida na seleção. Restaure a geometria de origem antes da escala por referência.');
 let secondary=null;
 const hasSecond=String(secondValue??'').trim()!==''||!!secondAxis;
 if(hasSecond){
  const j=ids.indexOf(secondAxis),raw=parseDecimal(secondValue);
  if(j<0||raw===null||raw<=0)errors.push('A segunda referência exige eixo diferente e medida positiva.');
  else if(j===index||(landmark&&Math.abs(delta[j])/current>.2))errors.push('A segunda referência deve ser ortogonal à primeira.');
  else {
   const actual=raw*(secondUnit==='cm'?10:1), predicted=result[j], deviation=Math.abs(predicted-actual);
   const tolerance=Math.max(.05,Math.min(.20,actual*.02));
   secondary={axis:secondAxis,actualMm:actual,predictedMm:predicted,deviationMm:deviation,toleranceMm:tolerance,consistent:deviation<=tolerance};
   if(!secondary.consistent)errors.push('As duas medidas não cabem na mesma escala uniforme. Revise a fonte, a orientação e a medição; não deformar automaticamente.');
  }
 } else warnings.push('Só a referência escolhida está determinada. As demais dimensões são previsão do modelo, não medidas físicas confirmadas.');
 warnings.push('Z offset, folga do encaixe e compensação calibrada da impressora são ajustes separados; não fazem parte desta escala.');
 return {canApply:errors.length===0,errors,warnings,factor,currentMm:current,measuredMm:measured,resultMm:result,sourceRatio:size.map(x=>x/Math.max(...size)),secondary};
}
