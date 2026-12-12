// Mesa 3D — experimental planar connector geometry. No printer commands.
function connectorCore(){
 const E=1e-5,key=p=>p.map(x=>Math.round(x*1e4)).join(','),cross=(a,b,c)=>(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]),area=p=>p.reduce((s,a,i)=>s+a[0]*p[(i+1)%p.length][1]-a[1]*p[(i+1)%p.length][0],0)/2,fail=m=>{throw Error(m)};
 function sides(input,z){
  if(input.length%9||input.length>1800000)fail('Malha inválida ou acima de 200 mil faces.');
  const ts=[],edges=new Map(),points=new Map();
  for(let i=0;i<input.length;i+=9){const t=[0,3,6].map(j=>Array.from(input.slice(i+j,i+j+3)));if(t.flat().some(x=>!Number.isFinite(x)))fail('Coordenada inválida.');
   const on=t.map(p=>Math.abs(p[2]-z)<E);if(on.every(Boolean))continue;
   for(let j=0;j<3;j++)if(on[j]&&on[(j+1)%3]){const a=t[j],b=t[(j+1)%3];a[2]=b[2]=z;const u=key(a),v=key(b);if(u===v)continue;points.set(u,a);points.set(v,b);const k=[u,v].sort().join('|');if(edges.has(k))edges.delete(k);else edges.set(k,[u,v]);}
   if(new Set(t.map(key)).size===3)ts.push(t);
  }
  const adj=new Map();for(const [a,b] of edges.values())for(const [u,v] of [[a,b],[b,a]]){if(!adj.has(u))adj.set(u,[]);adj.get(u).push(v);}
  if(adj.size<3||adj.size>4096||[...adj.values()].some(a=>a.length!==2))fail('Contorno de corte não fechado ou complexo; tente outra altura.');
  let first=adj.keys().next().value,prev=null,k=first,loop=[];do{loop.push(points.get(k));const n=adj.get(k).find(x=>x!==prev);prev=k;k=n;if(loop.length>adj.size)fail('Contorno inválido.');}while(k!==first);
  if(loop.length!==adj.size)fail('Corte com furos ou múltiplos contornos não suportado.');
  if(area(loop)<0)loop.reverse();
  if(loop.some((p,i)=>cross(p,loop[(i+1)%loop.length],loop[(i+2)%loop.length])<-E))fail('Esta versão exige seção convexa.');
  return {ts,loop};
 }
 function audit(ts){
  const ed=new Map();let vol=0;
  for(const t of ts){const [a,b,c]=t,u=b.map((x,i)=>x-a[i]),v=c.map((x,i)=>x-a[i]);if(Math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])<1e-8)fail('Triângulo degenerado.');
   vol+=(a[0]*(b[1]*c[2]-b[2]*c[1])+a[1]*(b[2]*c[0]-b[0]*c[2])+a[2]*(b[0]*c[1]-b[1]*c[0]))/6;
   for(let i=0;i<3;i++){const u=key(t[i]),v=key(t[(i+1)%3]);if(u===v)fail('Aresta degenerada.');const k=[u,v].sort().join('|'),r=ed.get(k)||[0,0];r[0]++;r[1]+=u<v?1:-1;ed.set(k,r);}
  }
  if([...ed.values()].some(([n,d])=>n!==2||d!==0)||!(vol>0))fail('Malha resultante não fechada/orientada; nenhuma alteração aplicada.');
  return vol;
 }
 function generate(low,high,z,opts={}){
  const a=sides(low,z),b=sides(high,z),ka=new Set(a.loop.map(key));if(b.loop.length!==ka.size||b.loop.some(p=>!ka.has(key(p))))fail('Faces de corte não correspondem.');
  const c=[0,1].map(j=>a.loop.reduce((s,p)=>s+p[j],0)/a.loop.length);
  const avail=Math.min(...a.loop.map((p,i)=>{const q=a.loop[(i+1)%a.loop.length];return cross(p,q,c)/Math.hypot(q[0]-p[0],q[1]-p[1]);}));
  const gap=+(opts.gap??.25),wall=+(opts.wall??1.6),r=+(opts.radius||Math.min(8,(avail-wall-gap)*.65)),depth=+(opts.depth||Math.min(8,r*1.2));
  if(![gap,wall,r,depth,z].every(Number.isFinite)||gap<.05||gap>1||wall<1||r<1||depth<1||r+gap+wall>=avail)fail('Dimensão ou folga incompatível; reduza o conector ou escolha outro corte.');
  const type=opts.type||'round',snap=type==='snap_release'||type==='snap_retained';
  const n=({round:32,square:4,hex:6,taper:32,snap_release:48,snap_retained:48})[type];if(!n)fail('Modelo não suportado.');
  const femaleR=r+gap/Math.cos(Math.PI/n);if(femaleR+wall>=avail)fail('Parede lateral insuficiente.');
  function guard(side,lo,hi,R){const min=[c[0]-R,c[1]-R,lo],max=[c[0]+R,c[1]+R,hi];for(const t of side.ts)if([0,1,2].every(j=>Math.min(...t.map(p=>p[j]))<=max[j]+E&&Math.max(...t.map(p=>p[j]))>=min[j]-E))fail('Espessura insuficiente ou geometria próxima; reduza tamanho/profundidade.');}
  guard(a,z-wall,z,r+wall);guard(b,z,z+depth+gap+wall,femaleR+wall);
  const ring=(rad,h)=>Array.from({length:n},(_,i)=>{let t=2*Math.PI*i/n;return[c[0]+rad*Math.cos(t),c[1]+rad*Math.sin(t),h]});
  // Annular snap prototypes: intentional insertion interference, clearance when seated.
  // The nominal expansion screen is NOT a material-specific strain limit or simulation.
  const clearance=gap/Math.cos(Math.PI/n);
  let mp=[[0,r],[depth,type==='taper'?r*.8:r]],fp=[[0,femaleR],[depth+gap,type==='taper'?r*.8+clearance:femaleR]],snapInfo=null;
  if(snap){
   const interference=+(opts.interference??.1),axial=Math.min(gap,depth*.05),neck=r-interference-clearance,throat=r-interference;
   if(!Number.isFinite(interference)||interference<.05||interference>.5||depth<5||neck<1.5||interference/throat>.03)fail('Clique: interferência ou dimensões fora do limite geométrico experimental (3% de expansão radial nominal).');
   const shoulder=depth*(type==='snap_retained'?.46:.30),crest=depth*.50,crestEnd=depth*.62,leadEnd=depth*.88;
   mp=[[0,neck],[shoulder,neck],[crest,r],[crestEnd,r],[leadEnd,neck],[depth,neck*.9]];
   fp=[[0,throat],[shoulder-axial,throat],[crest-axial,femaleR],[crestEnd+axial,femaleR],[leadEnd+axial,throat],[depth+gap,throat]];
   snapInfo={interference,neck,throat,axial,nominalExpansion:interference/throat,releaseShoulder:Math.atan2(r-neck,crest-shoulder)*180/Math.PI};
   const interp=(p,h)=>{let i=1;while(i<p.length-1&&p[i][0]<h)i++;const [a,b]=[p[i-1],p[i]];return a[1]+(b[1]-a[1])*(h-a[0])/(b[0]-a[0]);};
   for(const h of [...mp,...fp].map(p=>p[0]).filter(h=>h<=depth))if(interp(fp,h)-interp(mp,h)<clearance-1e-7)fail('Clique: folga interna inconsistente.');
  }
  const maleRings=mp.map(([h,rad])=>ring(rad,z+h)),femaleRings=fp.map(([h,rad])=>ring(rad,z+h));
  function annulus(outer,inner,reverse){
   // Find an oriented triangulation of the annulus via a bounded dynamic program.
   const A=outer,m=A.length,N=inner.length,theta=p=>Math.atan2(p[1]-c[1],p[0]-c[0]),delta=(x,y)=>Math.abs(Math.atan2(Math.sin(x-y),Math.cos(x-y)));
   let start=0;for(let k=1;k<N;k++)if(delta(theta(inner[k]),theta(A[0]))<delta(theta(inner[start]),theta(A[0])))start=k;
   const B=inner.slice(start).concat(inner.slice(0,start)),w=N+1,P=new Uint8Array((m+1)*w);P[0]=3;
   for(let i=0;i<=m;i++)for(let j=0;j<=N;j++){if(!P[i*w+j])continue;const o=A[i%m],h=B[j%N];
    if(i<m&&cross(o,A[(i+1)%m],h)>1e-8&&!P[(i+1)*w+j])P[(i+1)*w+j]=1;
    if(j<N&&cross(o,B[(j+1)%N],h)>1e-8&&!P[i*w+j+1])P[i*w+j+1]=2;
   }
   if(!P[m*w+N])fail('Triangulação do encaixe inviável nesta seção.');
   let i=m,j=N,out=[];while(i||j){const k=P[i*w+j];let t;if(k===1){t=[A[(i-1)%m],A[i%m],B[j%N]];i--;}else if(k===2){t=[A[i%m],B[j%N],B[(j-1)%N]];j--;}else fail('Triangulação incompleta.');out.push(reverse?[t[0],t[2],t[1]]:t);}
   const sum=out.reduce((s,t)=>s+cross(...t)/2*(reverse?-1:1),0);if(Math.abs(sum-(area(outer)-area(inner)))>1e-5*Math.max(1,area(outer)))fail('Área da tampa inconsistente.');return out;
  }
  function loft(p,q,rev){const ts=[];for(let i=0;i<n;i++){const j=(i+1)%n;for(const t of [[p[i],p[j],q[j]],[p[i],q[j],q[i]]])ts.push(rev?[t[0],t[2],t[1]]:t);}return ts;}
  function cap(p,rev){const mid=[...c,p[0][2]];return p.map((v,i)=>rev?[mid,p[(i+1)%n],v]:[mid,v,p[(i+1)%n]]);}
  const shell=(rings,reverse)=>rings.slice(1).flatMap((q,i)=>loft(rings[i],q,reverse));
  const l=[...a.ts,...annulus(a.loop,maleRings[0],false),...shell(maleRings,false),...cap(maleRings.at(-1),false)],h=[...b.ts,...annulus(b.loop,femaleRings[0],true),...shell(femaleRings,true),...cap(femaleRings.at(-1),true)];
  const volumes=[audit(l),audit(h)];
  return {baixo:new Float32Array(l.flat(2)),cima:new Float32Array(h.flat(2)),radius:r,depth,gap,wall,volumes,center:[...c,z],type,snap:snapInfo,maleProfile:mp,femaleProfile:fp};
 }
 return {generate,audit};
}
export const {generate:generateConnectors,audit:auditConnectorMesh}=connectorCore();
