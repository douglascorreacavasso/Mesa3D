// Local orthonormal frame for an inclined mating plane. Angles are degrees.
export function connectorFrame(origin,tilt=0,azimuth=0){
 if(!Array.isArray(origin)||origin.length!==3||!origin.every(Number.isFinite)||![tilt,azimuth].every(Number.isFinite)||tilt<0||tilt>180||azimuth<-360||azimuth>360)throw Error('Plano de encaixe inválido.');
 const o=origin.slice(),a=tilt*Math.PI/180,b=azimuth*Math.PI/180;
 const clean=x=>Math.abs(x)<1e-15?0:x,ct=clean(Math.cos(a)),st=clean(Math.sin(a)),ca=clean(Math.cos(b)),sa=clean(Math.sin(b));
 const u=[ct*ca,ct*sa,-st],v=[-sa,ca,0],n=[st*ca,st*sa,ct];
 const dot=(a,b)=>a.reduce((sum,x,i)=>sum+x*b[i],0);
 const toLocal=p=>{const d=p.map((x,i)=>x-o[i]);return [dot(d,u),dot(d,v),dot(d,n)];};
 const vectorToWorld=p=>[0,1,2].map(i=>p[0]*u[i]+p[1]*v[i]+p[2]*n[i]);
 const toWorld=p=>vectorToWorld(p).map((x,i)=>x+o[i]);
 const transform=(buf,fn)=>{if(!buf.length||buf.length%9)throw Error('Malha inválida.');const out=new Float64Array(buf.length);for(let i=0;i<buf.length;i+=3){const p=Array.from(buf.slice(i,i+3));if(!p.every(Number.isFinite))throw Error('Coordenada inválida.');out.set(fn(p),i);}return out;};
 const localMesh=buf=>transform(buf,toLocal),worldMesh=buf=>new Float32Array(transform(buf,toWorld));
 const worldResult=r=>({...r,baixo:worldMesh(r.baixo),cima:worldMesh(r.cima),center:toWorld(r.center),...(r.connectors?{connectors:r.connectors.map(c=>({...c,center:toWorld(c.center)}))}:{}),...(r.shift?{shift:vectorToWorld(r.shift)}:{})});
 return {origin:o,u,v,n,toLocal,toWorld,vectorToWorld,localMesh,worldMesh,worldResult,signedDistance:p=>toLocal(p)[2]};
}
export function extremePlane(buf,top=true){
 if(!buf.length||buf.length%9)throw Error('Malha inválida.');
 let z=top?-Infinity:Infinity;for(let i=2;i<buf.length;i+=3){if(!Number.isFinite(buf[i]))throw Error('Coordenada inválida.');z=top?Math.max(z,buf[i]):Math.min(z,buf[i]);}return z;
}

// Suggest opposing planar extreme faces; never rotate either input or apply a joint.
export function suggestConnectorFaces(low,high,match,{limit=12}={}){
 if(typeof match!=='function'||!Number.isInteger(limit)||limit<1||limit>24)throw Error('Configuração de reconhecimento inválida.');
 for(const buf of [low,high])if(!buf.length||buf.length%9||buf.length>180000||!buf.every(Number.isFinite))throw Error('Reconhecimento automático: malha inválida ou acima de 20 mil triângulos.');
 // Area agreement is a ranking heuristic; exact contours remain mandatory.
 const bucket=n=>n.map(x=>Math.round(x*10000));
 function normalGroups(buf){
  const groups=new Map();
  for(let i=0;i<buf.length;i+=9){
   const a=Array.from(buf.slice(i,i+3)),b=Array.from(buf.slice(i+3,i+6)),c=Array.from(buf.slice(i+6,i+9)),u=b.map((v,j)=>v-a[j]),v=c.map((v,j)=>v-a[j]);
   const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],length=Math.hypot(...n);
   if(length<1e-8)continue;
   const unit=n.map(x=>x/length),key=bucket(unit).join(',');
   const g=groups.get(key)||{sum:[0,0,0],area:0};g.area+=length/2;g.sum=g.sum.map((v,j)=>v+n[j]);groups.set(key,g);
  }
  return groups;
 }
 const groups=normalGroups(low),opposite=normalGroups(high);
 const ranked=[...groups.values()].map(g=>{
  const length=Math.hypot(...g.sum),n=g.sum.map(v=>v/length),k=bucket(n.map(v=>-v));
  let bestArea=0,bestRatio=0;
  // Also inspect adjacent buckets to avoid a rounding-boundary discontinuity.
  for(let x=-1;x<=1;x++)for(let y=-1;y<=1;y++)for(let z=-1;z<=1;z++){
   const h=opposite.get([k[0]+x,k[1]+y,k[2]+z].join(','));if(!h)continue;
   const hl=Math.hypot(...h.sum),dot=n.reduce((s,v,j)=>s-v*h.sum[j]/hl,0);
   if(dot<1-1e-8)continue;
   const ratio=Math.min(g.area,h.area)/Math.max(g.area,h.area);
   if(ratio>bestRatio){bestRatio=ratio;bestArea=Math.min(g.area,h.area);}
  }
  return {...g,agreement:bestRatio>=.98?2:bestRatio>0?1:0,sharedArea:bestArea};
 }).sort((a,b)=>b.agreement-a.agreement||b.sharedArea-a.sharedArea||b.area-a.area);
 const origin=Array.from(low.slice(0,3)),results=[];
 for(const g of ranked.slice(0,limit)){
  const length=Math.hypot(...g.sum),n=g.sum.map(v=>v/length),tilt=Math.acos(Math.max(-1,Math.min(1,n[2])))*180/Math.PI,azimuth=Math.atan2(n[1],n[0])*180/Math.PI;
  const frame=connectorFrame(origin,tilt,azimuth);
  try{
   const a=frame.localMesh(low),b=frame.localMesh(high),r=match(a,b);
   results.push({tilt,azimuth,normal:frame.n,area:r.area,holes:r.holes,shift:frame.vectorToWorld(r.shift)});
  }catch(e){/* incompatible extreme face */}
 }
 return results.sort((a,b)=>b.area-a.area||Math.hypot(...a.shift)-Math.hypot(...b.shift));
}
