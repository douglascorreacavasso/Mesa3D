/** Geometry-only candidate for Mesa3D. No scene state, file I/O, slicer or hardware.
 * Inputs are explicit millimetres in one declared world coordinate system.
 * Results are previews. Caller must verify scene stamp and use native undo/redo.
 */
const EPS=1e-9;
const AX={x:0,y:1,z:2};
const p3=(v)=>Array.isArray(v)&&v.length===3&&v.every(x=>typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)<=1e7);
function vec(v,name='ponto'){if(!p3(v))throw Error(name+' inválido');return v;}
function num(v,min,max,name){if(typeof v!=='number'||!Number.isFinite(v)||v<min||v>max)throw Error(name+' inválido');return v;}
const sub=(a,b)=>a.map((x,i)=>x-b[i]);
const add=(a,b)=>a.map((x,i)=>x+b[i]);
const mul=(a,s)=>a.map(x=>x*s);
const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const norm=a=>Math.hypot(...a);
const distance=(a,b)=>norm(sub(a,b));
const unit=a=>{const n=norm(a);if(n<=EPS)throw Error('Vetor degenerado');return mul(a,1/n);};
const axisIndex=axis=>{if(typeof axis!=='string'||!Object.hasOwn(AX,axis))throw Error('Eixo inválido');return AX[axis];};
const id=(v)=>typeof v==='string'&&v.length>=1&&v.length<=100&&/^[A-Za-z0-9_.:-]+$/.test(v);
export function measureDistance(a,b){
 vec(a);vec(b);const delta=sub(b,a);return {unit:'mm',delta,distance:norm(delta)};
}
export function measureAngle(a,vertex,b){
 vec(a);vec(vertex);vec(b);const u=unit(sub(a,vertex)),v=unit(sub(b,vertex));
 // atan2 is numerically stable near 0° / 180°.
 return {unit:'deg',degrees:Math.atan2(norm(cross(u,v)),dot(u,v))*180/Math.PI,vertex:[...vertex]};
}
export function measureCircle(points,tolerance=.01){
 if(!Array.isArray(points)||points.length<3||points.length>256)throw Error('Escolha 3–256 pontos explícitos.');
 num(tolerance,.000001,1,'Tolerância');
 points.forEach(p=>vec(p));
 const [a,b,c]=points,ab=sub(b,a),ac=sub(c,a),n=cross(ab,ac),n2=dot(n,n),span=Math.max(norm(ab),norm(ac),distance(b,c));
 if(span<=EPS||norm(ab)<=EPS||norm(ac)<=EPS||n2<=(1e-10*span*span)**2)throw Error('Pontos coincidentes ou quase colineares.');
 const normal=unit(n);
 // Exact circumcenter of first three non-collinear samples.
 const offset=mul(add(mul(cross(ac,n),dot(ab,ab)),mul(cross(n,ab),dot(ac,ac))),1/(2*n2));
 const center=add(a,offset),radius=norm(offset);
 if(!p3(center)||!Number.isFinite(radius)||radius<=EPS||radius>1e7)throw Error('Círculo degenerado.');
 let planar=0,radial=0;
 for(const p of points){
  const rel=sub(p,center),height=dot(rel,normal);
  planar=Math.max(planar,Math.abs(height));
  radial=Math.max(radial,Math.abs(norm(sub(rel,mul(normal,height)))-radius));
 }
 return {unit:'mm',center,normal,radius,diameter:radius*2,planarResidual:planar,radialResidual:radial,
         tolerance,consistent:planar<=tolerance&&radial<=tolerance,
         sampleCount:points.length,scope:'selected-points-only'};
}
function closestSegment(query,a,b){
 const d=sub(b,a),dd=dot(d,d);if(dd<=EPS*EPS)return null;
 const f=Math.max(0,Math.min(1,dot(sub(query,a),d)/dd));return add(a,mul(d,f));
}
function closestTriangle(query,a,b,c){
 const ab=sub(b,a),ac=sub(c,a),n=cross(ab,ac);
 const n2=dot(n,n);if(n2<=EPS*EPS)return null;
 const projection=sub(query,mul(n,dot(sub(query,a),n)/n2)),ap=sub(projection,a);
 const aa=dot(ab,ab),bb=dot(ab,ac),cc=dot(ac,ac),den=aa*cc-bb*bb;
 if(den<=EPS*EPS)return null;
 const s=(cc*dot(ap,ab)-bb*dot(ap,ac))/den,t=(aa*dot(ap,ac)-bb*dot(ap,ab))/den;
 if(s>=-EPS&&t>=-EPS&&s+t<=1+EPS)return projection;
 const candidates=[closestSegment(query,a,b),closestSegment(query,b,c),closestSegment(query,c,a)].filter(Boolean);
 return candidates.sort((u,v)=>distance(query,u)-distance(query,v))[0]??null;
}
function indexTuple(t,count,n){
 return Array.isArray(t)&&t.length===n&&t.every(i=>Number.isInteger(i)&&i>=0&&i<count)&&new Set(t).size===n;
}
export function snapPoint({query,vertices,edges=[],faces=[],mode,threshold=.2}={}){
 vec(query);num(threshold,.000001,1000,'Raio de atração');
 if(!['vertex','midpoint','edge','face'].includes(mode))throw Error('Modo de atração inválido');
 if(!Array.isArray(vertices)||vertices.length<1||vertices.length>200000)throw Error('Limite de vértices');
 if(!Array.isArray(edges)||edges.length>300000||!Array.isArray(faces)||faces.length>300000)throw Error('Limite de topologia');
 vertices.forEach(v=>vec(v));
 if(edges.some(t=>!indexTuple(t,vertices.length,2))||faces.some(t=>!indexTuple(t,vertices.length,3)))throw Error('Topologia inválida');
 let best=null;
 const tryPoint=(p,i)=>{
  if(!p)return;const d=distance(query,p);
  // deterministic tie: first entry wins; threshold includes a small numeric slack.
  if(d<=threshold+EPS&&(!best||d<best.distance-EPS))best={mode,index:i,point:[...p],distance:d};
 };
 if(mode==='vertex')vertices.forEach(tryPoint);
 else if(mode==='edge'||mode==='midpoint')edges.forEach(([i,j],k)=>{
  const a=vertices[i],b=vertices[j];
  if(distance(a,b)<=EPS)return;
  tryPoint(mode==='midpoint'?mul(add(a,b),.5):closestSegment(query,a,b),k);
 });
 else faces.forEach(([i,j,k],f)=>tryPoint(closestTriangle(query,vertices[i],vertices[j],vertices[k]),f));
 return {selected:best!==null,...(best||{mode}),unit:'mm',threshold,scope:'nearest-explicit-world-geometry'};
}
export function snapIncrement(value,step,origin=0){
 num(value,-1e7,1e7,'Coordenada');num(step,.000001,10000,'Passo');num(origin,-1e7,1e7,'Origem');
 const d=(value-origin)/step;
 // symmetric nearest step, ties away from the reference origin (not asymmetric Math.round).
 const k=Math.sign(d)*Math.floor(Math.abs(d)+.5+1e-12);
 const v=origin+k*step;if(!Number.isFinite(v)||Math.abs(v)>1e7)throw Error('Resultado inválido');return v;
}
function itemsMap(items){
 if(!Array.isArray(items)||items.length<1||items.length>256)throw Error('Seleção inválida');
 const ids=new Set();
 return items.map(it=>{
  if(!it||!id(it.id)||ids.has(it.id))throw Error('ID inválido/duplicado');ids.add(it.id);
  const min=vec(it.min,'Limite inferior'),max=vec(it.max,'Limite superior');
  if(min.some((x,i)=>x>max[i]))throw Error('Limites invertidos');
  return {id:it.id,min:[...min],max:[...max]};
 });
}
const pointAt=(box,i,which)=>which==='min'?box.min[i]:which==='max'?box.max[i]:(box.min[i]+box.max[i])/2;
const translation=(box,i,d)=>({id:box.id,delta:[0,1,2].map(j=>i===j?d:0)});
export function alignBounds(items,{axis,which,anchorId}={}){
 const xs=itemsMap(items),i=axisIndex(axis);
 if(xs.length<2||!['min','center','max'].includes(which)||!id(anchorId))throw Error('Alinhamento exige seleção e âncora explícita.');
 const anchor=xs.find(a=>a.id===anchorId);if(!anchor)throw Error('Âncora ausente');
 const target=pointAt(anchor,i,which);
 return {operation:'align',axis,which,anchorId,unit:'mm',target,translations:xs.map(a=>translation(a,i,target-pointAt(a,i,which))),scope:'AABB-preview'};
}
export function distributeBounds(items,{axis,gap=null}={}){
 const xs=itemsMap(items),i=axisIndex(axis);
 if(xs.length<3)throw Error('Distribuir exige pelo menos três itens.');
 // Keep sorted order deterministic; tie break by stable input index, not local names.
 const sorted=xs.map((a,k)=>({...a,k})).sort((a,b)=>a.min[i]-b.min[i]||a.k-b.k);
 const first=sorted[0],span=Math.max(...sorted.map(a=>a.max[i]))-first.min[i],lengths=sorted.map(a=>a.max[i]-a.min[i]);
 if(gap!==null)num(gap,0,1e6,'Folga');
 else{gap=(span-lengths.reduce((s,v)=>s+v,0))/(xs.length-1);if(gap<-EPS)throw Error('Espaço insuficiente para folgas iguais sem sobreposição.');gap=Math.max(0,gap);}
 let cursor=first.min[i];const moves=[];
 sorted.forEach((a,k)=>{moves.push(translation(a,i,cursor-a.min[i]));cursor+=lengths[k]+gap;});
 return {operation:'distribute',axis,gap,unit:'mm',anchorId:first.id,translations:moves,scope:'AABB-preview'};
}
export function reviewPlacement(items,translations,bed,{clearance=0,tolerance=.000001}={}){
 const xs=itemsMap(items);vec(bed,'Mesa');
 if(bed.some(x=>x<=0))throw Error('Volume inválido');
 num(clearance,0,1e6,'Folga');num(tolerance,0,.1,'Tolerância');
 if(!Array.isArray(translations)||translations.length>xs.length)throw Error('Transformações inválidas');
 const map=new Map();
 for(const t of translations){if(!t||!id(t.id)||map.has(t.id)||!xs.some(x=>x.id===t.id))throw Error('Transformação sem objeto único');map.set(t.id,vec(t.delta));}
 const next=xs.map(a=>{const d=map.get(a.id)||[0,0,0];return {id:a.id,min:add(a.min,d),max:add(a.max,d)};});
 const outside=next.filter(a=>a.min.some((v,i)=>v<-tolerance||a.max[i]>bed[i]+tolerance)).map(a=>a.id);
 const possibleInterference=[];
 for(let j=0;j<next.length;j++)for(let k=j+1;k<next.length;k++){
  const a=next[j],b=next[k];
  if(a.min.every((x,i)=>x<b.max[i]+clearance-tolerance&&b.min[i]<a.max[i]+clearance-tolerance))possibleInterference.push([a.id,b.id]);
 }
 return {boxes:next,outside,possibleInterference,canReview:outside.length===0&&possibleInterference.length===0,
         scope:'AABB-screening-only',notPhysicalCertification:true};
}
