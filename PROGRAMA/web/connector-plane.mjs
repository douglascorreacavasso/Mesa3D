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
 const dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),groups=new Map();
 for(let i=0;i<low.length;i+=9){
  const a=Array.from(low.slice(i,i+3)),b=Array.from(low.slice(i+3,i+6)),c=Array.from(low.slice(i+6,i+9)),u=b.map((v,j)=>v-a[j]),v=c.map((v,j)=>v-a[j]);
  const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]],length=Math.hypot(...n);
  if(length<1e-8)continue;
  const unit=n.map(x=>x/length),key=unit.map(x=>Math.round(x*10000)).join(',');
  const g=groups.get(key)||{sum:[0,0,0],area:0};g.area+=length/2;g.sum=g.sum.map((v,j)=>v+n[j]);groups.set(key,g);
 }
 const origin=Array.from(low.slice(0,3)),results=[];
 for(const g of [...groups.values()].sort((a,b)=>b.area-a.area).slice(0,limit)){
  const length=Math.hypot(...g.sum),n=g.sum.map(v=>v/length),tilt=Math.acos(Math.max(-1,Math.min(1,n[2])))*180/Math.PI,azimuth=Math.atan2(n[1],n[0])*180/Math.PI;
  const frame=connectorFrame(origin,tilt,azimuth);
  try{
   const a=frame.localMesh(low),b=frame.localMesh(high),r=match(a,b);
   results.push({tilt,azimuth,normal:frame.n,area:r.area,holes:r.holes,shift:frame.vectorToWorld(r.shift)});
  }catch(e){/* incompatible extreme face */}
 }
 return results.sort((a,b)=>b.area-a.area||Math.hypot(...a.shift)-Math.hypot(...b.shift));
}
