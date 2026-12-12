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
 if(items.length<=8)return {b,items};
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
export function screenAssemblyPath(result,{samples=41,tolerance=1e-4,budget=600000}={}){
 if(!Number.isInteger(samples)||samples<2||samples>201||!Number.isFinite(tolerance)||tolerance<1e-7||tolerance>.01||!Number.isInteger(budget)||budget<1||budget>2000000)throw Error('Configuração de triagem inválida.');
 const moving=mesh(result.baixo),fixed=tree(mesh(result.cima).map(tri)),frames=[];
 const progress=[...new Set([...Array.from({length:samples},(_,i)=>i/(samples-1)),...(result.type==='bayonet'?[.7]:[])])].sort((a,b)=>a-b);
 let checks=0;
 for(const t of progress){
  const pose=connectorMotion(result,t),co=Math.cos(pose.angle),si=Math.sin(pose.angle),d=pose.translation;
  let hit=0;
  function visit(a,node){
   if(++checks>budget)return -1;
   if(!overlap(a.b,node.b,tolerance))return 0;
   if(node.items){for(const b of node.items){if(++checks>budget)return -1;if(!overlap(a.b,b.b,tolerance))continue;hit=Math.max(hit,relation(a,b,tolerance));if(hit===2)return 2;}return 0;}
   const l=visit(a,node.left);return l===-1||l===2?l:visit(a,node.right);
  }
  let exhausted=false;
  for(const p of moving){
   const a=tri(p.map(([x,y,z])=>[co*x-si*y+d[0],si*x+co*y+d[1],z+d[2]]));
   const v=visit(a,fixed);if(v<0){exhausted=true;break;}if(v===2)break;
  }
  if(exhausted)break;
  frames.push({progress:t,status:hit===2?'crossing':hit===1?'contact':'no-surface-hit'});
 }
 return {frames,requested:progress.length,checks:Math.min(checks,budget),complete:frames.length===progress.length,firstCrossing:frames.find(f=>f.status==='crossing')?.progress??null,contacts:frames.filter(f=>f.status==='contact').length,clear:frames.filter(f=>f.status==='no-surface-hit').length};
}
