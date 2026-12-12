// Sampled rigid surface-intersection screening, not continuous collision detection.
import {connectorMotion} from './connector-motion.mjs';
const sub=(a,b)=>a.map((v,i)=>v-b[i]),dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
const cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const box=ps=>{const lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity];for(const p of ps)for(let i=0;i<3;i++){lo[i]=Math.min(lo[i],p[i]);hi[i]=Math.max(hi[i],p[i]);}return {lo,hi};};
const overlap=(a,b,e)=>a.lo.every((v,i)=>v<=b.hi[i]+e&&b.lo[i]<=a.hi[i]+e);
function mesh(buf){
 if(!buf||!buf.length||buf.length%9||buf.length>180000||!buf.every(Number.isFinite))throw Error('Triagem: malha inválida ou acima de 20 mil triângulos.');
 const out=[];for(let i=0;i<buf.length;i+=9)out.push([0,3,6].map(j=>Array.from(buf.slice(i+j,i+j+3))));return out;
}
function tri(p){const edges=p.map((v,i)=>sub(p[(i+1)%3],v)),normal=cross(edges[0],edges[1]);return {p,edges,normal,b:box(p)};}
function tree(items){
 const b=box(items.flatMap(t=>[t.b.lo,t.b.hi]));
 if(items.length<=4)return {b,items};
 const k=[0,1,2].sort((i,j)=>(b.hi[j]-b.lo[j])-(b.hi[i]-b.lo[i]))[0];
 items.sort((a,b)=>a.b.lo[k]+a.b.hi[k]-b.b.lo[k]-b.b.hi[k]);const m=items.length>>1;
 return {b,left:tree(items.slice(0,m)),right:tree(items.slice(m))};
}
// Triangle separating-axis test, with extra in-plane axes for coplanar triangles.
// Return 0 separated, 1 possible contact, 2 transverse crossing candidate.
function relation(a,b,e){
 const na=Math.hypot(...a.normal),nb=Math.hypot(...b.normal);
 if(na<1e-12||nb<1e-12)return 1;
 const axes=[a.normal,b.normal,...a.edges.flatMap(u=>b.edges.map(v=>cross(u,v))),...a.edges.map(u=>cross(a.normal,u)),...b.edges.map(u=>cross(b.normal,u))];
 const base=a.p[0],A=a.p.map(p=>sub(p,base)),B=b.p.map(p=>sub(p,base));
 for(const ax of axes){const len=Math.hypot(...ax);if(len<1e-12)continue;const n=ax.map(v=>v/len),x=A.map(p=>dot(p,n)),y=B.map(p=>dot(p,n));
  if(Math.max(...x)<Math.min(...y)-e||Math.max(...y)<Math.min(...x)-e)return 0;
 }
 const distances=(p,t,l)=>p.map(v=>dot(sub(v,t.p[0]),t.normal)/l);
 const straddle=d=>Math.min(...d)<-e&&Math.max(...d)>e;
 return straddle(distances(a.p,b,nb))&&straddle(distances(b.p,a,na))?2:1;
}
// Edge-closed consistently oriented soups only; representatives of each connected shell.
function shellPoints(ts){
 const key=p=>p.join(','),edges=new Map(),vertices=new Map(),parent=ts.map((_,i)=>i);
 function root(i){while(parent[i]!==i){parent[i]=parent[parent[i]];i=parent[i];}return i;}
 function join(a,b){a=root(a);b=root(b);if(a!==b)parent[b]=a;}
 for(const [i,t] of ts.entries()){
  const ks=t.map(key);if(new Set(ks).size!==3||Math.hypot(...cross(sub(t[1],t[0]),sub(t[2],t[0])))<1e-12)return null;
  for(const k of ks){if(vertices.has(k))join(i,vertices.get(k));else vertices.set(k,i);}
  for(let j=0;j<3;j++){const a=ks[j],b=ks[(j+1)%3],k=a<b?a+'|'+b:b+'|'+a,entry=edges.get(k)||[0,0];entry[0]++;entry[1]+=a<b?1:-1;edges.set(k,entry);}
 }
 if([...edges.values()].some(([count,dir])=>count!==2||dir!==0))return null;
 const reps=new Map();for(let i=0;i<ts.length;i++)reps.set(root(i),ts[i][0]);return [...reps.values()];
}
const rayDirs=[[1,.371,.619],[-.217,1,.483],[.537,-.291,1]].map(d=>{const n=Math.hypot(...d);return d.map(v=>v/n);});
function inside(p,root,e,tick){
 if(!p.every((v,i)=>v>root.b.lo[i]+e&&v<root.b.hi[i]-e))return false;
 const votes=[];
 for(const dir of rayDirs){
  let hits=0,ambiguous=false;
  function rayBox(b){let lo=0,hi=Infinity;for(let i=0;i<3;i++){let x=(b.lo[i]-e-p[i])/dir[i],y=(b.hi[i]+e-p[i])/dir[i];if(x>y)[x,y]=[y,x];lo=Math.max(lo,x);hi=Math.min(hi,y);if(hi<lo)return false;}return true;}
  function visit(node){
   tick();if(!rayBox(node.b))return;
   if(!node.items){visit(node.left);visit(node.right);return;}
   for(const t of node.items){tick();if(!rayBox(t.b))continue;
    const u=sub(t.p[1],t.p[0]),v=sub(t.p[2],t.p[0]),h=cross(dir,v),det=dot(u,h);
    if(Math.abs(det)<1e-12)continue;
    const q=sub(p,t.p[0]),a=dot(q,h)/det,k=cross(q,u),b=dot(dir,k)/det,d=dot(v,k)/det;
    if(a< -1e-9||b< -1e-9||a+b>1+1e-9||d< -e)continue;
    if(d<=e||Math.min(a,b,1-a-b)<1e-9){ambiguous=true;continue;}hits++;
   }
  }
  visit(root);if(!ambiguous)votes.push(hits%2===1);
 }
 return votes.length>=2&&votes.every(v=>v===votes[0])?votes[0]:null;
}
function transformBox(b,co,si,d){
 const c=b.lo.map((v,i)=>(v+b.hi[i])/2),h=b.lo.map((v,i)=>(b.hi[i]-v)/2);
 const p=[co*c[0]-si*c[1]+d[0],si*c[0]+co*c[1]+d[1],c[2]+d[2]],q=[Math.abs(co)*h[0]+Math.abs(si)*h[1],Math.abs(si)*h[0]+Math.abs(co)*h[1],h[2]];
 return {lo:p.map((v,i)=>v-q[i]),hi:p.map((v,i)=>v+q[i])};
}
export function screenAssemblyPath(result,{samples=41,tolerance=1e-4,budget=600000}={}){
 if(!Number.isInteger(samples)||samples<2||samples>201||!Number.isFinite(tolerance)||tolerance<1e-7||tolerance>.01||!Number.isInteger(budget)||budget<1||budget>2000000)throw Error('Configuração de triagem inválida.');
 const a=mesh(result.baixo),b=mesh(result.cima),moving=tree(a.map(tri)),fixed=tree(b.map(tri)),ap=shellPoints(a),bp=shellPoints(b),frames=[];
 const progress=[...new Set([...Array.from({length:samples},(_,i)=>i/(samples-1)),...(result.type==='bayonet'?[.7]:[])])].sort((a,b)=>a-b);
 let checks=0;const stop={};function tick(){if(checks>=budget)throw stop;checks++;}
 for(const t of progress){
  const pose=connectorMotion(result,t),co=Math.cos(pose.angle),si=Math.sin(pose.angle),d=pose.translation;
  const forward=([x,y,z])=>[co*x-si*y+d[0],si*x+co*y+d[1],z+d[2]];
  const inverse=([x,y,z])=>[co*(x-d[0])+si*(y-d[1]),-si*(x-d[0])+co*(y-d[1]),z-d[2]];
  const bounds=new Map(),transformed=new Map();
  function moved(node){if(!bounds.has(node))bounds.set(node,transformBox(node.b,co,si,d));return bounds.get(node);}
  function movedTri(item){if(!transformed.has(item))transformed.set(item,tri(item.p.map(forward)));return transformed.get(item);}
  let hit=0;
  function visit(x,y){
   tick();if(!overlap(moved(x),y.b,tolerance))return;
   if(x.items&&y.items){
    for(const i of x.items){const p=movedTri(i);if(!overlap(p.b,y.b,tolerance))continue;for(const j of y.items){tick();if(!overlap(p.b,j.b,tolerance))continue;hit=Math.max(hit,relation(p,j,tolerance));if(hit===2)return;}}return;
   }
   const volume=o=>o.hi.reduce((v,n,i)=>v*Math.max(n-o.lo[i],tolerance),1);
   if(!x.items&&(y.items||volume(moved(x))>=volume(y.b))){visit(x.left,y);if(hit!==2)visit(x.right,y);}
   else{visit(x,y.left);if(hit!==2)visit(x,y.right);}
  }
  try{
   visit(moving,fixed);
   let containment=false,unknown=false;
   if(!hit&&overlap(moved(moving),fixed.b,tolerance)){
    if(!ap||!bp)unknown=true;
    else{
     for(const p of ap){const v=inside(forward(p),fixed,tolerance,tick);if(v===true){containment=true;break;}if(v===null)unknown=true;}
     if(!containment)for(const p of bp){const v=inside(inverse(p),moving,tolerance,tick);if(v===true){containment=true;break;}if(v===null)unknown=true;}
    }
   }
   frames.push({progress:t,status:hit===2?'crossing':hit===1?'contact':containment?'containment':unknown?'indeterminate':'no-surface-hit'});
  }catch(e){if(e===stop)break;throw e;}
 }
 return {frames,requested:progress.length,checks,complete:frames.length===progress.length,firstCrossing:frames.find(f=>f.status==='crossing')?.progress??null,firstContainment:frames.find(f=>f.status==='containment')?.progress??null,contained:frames.filter(f=>f.status==='containment').length,indeterminate:frames.filter(f=>f.status==='indeterminate').length,contacts:frames.filter(f=>f.status==='contact').length,clear:frames.filter(f=>f.status==='no-surface-hit').length};
}

// All meshes must already be aligned in the connector's final local plane frame.
// Move the entire left group with the exact same rigid pose; never compare members of one group.
export function screenAssemblyGroups(result,moving,fixed,{samples=41,tolerance=1e-4,budget=2000000}={}){
 if(!Array.isArray(moving)||!Array.isArray(fixed)||!moving.length||!fixed.length||moving.length+fixed.length>32||moving.length*fixed.length>64)throw Error('Triagem de grupos: máximo de 32 peças e 64 pares cruzados.');
 if(!Number.isInteger(samples)||samples<2||samples>201||!Number.isFinite(tolerance)||tolerance<1e-7||tolerance>.01||!Number.isInteger(budget)||budget<1||budget>2000000)throw Error('Configuração de triagem inválida.');
 connectorMotion(result,0);
 const members=[...moving,...fixed],ids=new Set();let total=0;
 for(const p of members){
  if(!p||typeof p.id!=='string'||!p.id.trim()||ids.has(p.id))throw Error('Identificador de peça inválido ou duplicado.');
  ids.add(p.id);
  const b=p.mesh;if(!b||!b.length||b.length%9||b.length>180000||!b.every(Number.isFinite))throw Error('Malha de '+p.id+' inválida ou acima de 20 mil triângulos.');
  total+=b.length/9;
 }
 if(total>200000)throw Error('Triagem de grupos: máximo de 200 mil triângulos no total.');
 const count=moving.length*fixed.length,share=Math.floor(budget/count),pairs=[];
 let checks=0,index=0;
 for(const a of moving)for(const b of fixed){
  const quota=share+(index++<budget%count?1:0);
  if(!quota){pairs.push({moving:a.id,fixed:b.id,skipped:true,complete:false,firstCrossing:null,firstContainment:null});continue;}
  const q=screenAssemblyPath({...result,baixo:a.mesh,cima:b.mesh},{samples,tolerance,budget:quota});
  checks+=q.checks;pairs.push({moving:a.id,fixed:b.id,...q});
 }
 const findings=pairs.flatMap(p=>[['crossing',p.firstCrossing],['containment',p.firstContainment]].filter(([,t])=>t!==null).map(([type,progress])=>({moving:p.moving,fixed:p.fixed,type,progress}))).sort((a,b)=>a.progress-b.progress);
 return {pairs,findings,checks,complete:pairs.every(p=>p.complete),completed:pairs.filter(p=>p.complete).length,requested:count,indeterminate:pairs.some(p=>p.skipped||p.indeterminate>0)};
}
