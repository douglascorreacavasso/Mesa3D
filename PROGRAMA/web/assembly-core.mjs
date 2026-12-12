// Metadata only. Matrices are column-major, millimetres, like Three.js Matrix4.
const finite=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(Number.isFinite);
const id=x=>typeof x==='string'&&/^[A-Za-z0-9_-]{1,80}$/.test(x);
export function validAssembly(a){
 if(a==null)return null;
 if(!a||a.version!==1||!id(a.group)||!id(a.part)||!finite(a.matrix,16)||!Array.isArray(a.links)||a.links.length>128)throw Error('Metadados de montagem inválidos.');
 if(Math.abs(a.matrix[3])+Math.abs(a.matrix[7])+Math.abs(a.matrix[11])+Math.abs(a.matrix[15]-1)>1e-8)throw Error('Matriz de montagem inválida.');
 const m=a.matrix, det=m[0]*(m[5]*m[10]-m[6]*m[9])-m[4]*(m[1]*m[10]-m[2]*m[9])+m[8]*(m[1]*m[6]-m[2]*m[5]);if(!Number.isFinite(det)||Math.abs(det)<1e-10)throw Error('Matriz de montagem singular.');
 const seen=new Set();
 for(const l of a.links){if(!l||!id(l.id)||seen.has(l.id)||!['male','female'].includes(l.side)||!finite(l.anchor,3)||!Number.isFinite(l.radius)||l.radius<=0||!['round','square','hex','taper','snap_release','snap_retained','dovetail_slide','t_slot_slide','thread','bayonet','snap_oneway'].includes(l.type))throw Error('Conexão de montagem inválida.');seen.add(l.id);}
 return JSON.parse(JSON.stringify(a));
}
export function classifyLink(anchorZ,radius,cutZ){
 if(![anchorZ,radius,cutZ].every(Number.isFinite)||radius<=0)throw Error('Zona de conexão inválida.');
 if(Math.abs(anchorZ-cutZ)<=radius+0.05)throw Error('O corte invade a zona protegida de um encaixe anterior. Mova o plano.');
 return anchorZ<cutZ?'low':'high';
}
export function assemblyReport(parts){
 const groups=new Map();
 for(const p of parts){const a=validAssembly(p.assembly);if(!a)continue;if(!groups.has(a.group))groups.set(a.group,{id:a.group,parts:[],links:new Map()});
  const g=groups.get(a.group);g.parts.push({id:a.part,name:String(p.name),copies:p.copies||1});
  for(const l of a.links){if(!g.links.has(l.id))g.links.set(l.id,[]);g.links.get(l.id).push({part:a.part,side:l.side,type:l.type});}
 }
 return [...groups.values()].map(g=>({id:g.id,parts:g.parts,links:[...g.links].map(([id,ends])=>({id,ends,complete:ends.length===2&&ends[0].part!==ends[1].part&&ends[0].side!==ends[1].side&&ends[0].type===ends[1].type}))}));
}

// Join two independent groups in the reference frame of A. No scene mutations.
export function planGroupJoin(parts,aId,bId,refA,refB,newGroup,newLinks){
 if(aId===bId||!id(aId)||!id(bId)||!id(newGroup))throw Error('Selecione partes distintas.');
 const multiply=(a,b)=>Array.from({length:16},(_,i)=>{const row=i%4,col=i>>2;return [0,1,2,3].reduce((s,k)=>s+a[k*4+row]*b[col*4+k],0);});
 const rigid=m=>{
  if(!finite(m,16)||Math.abs(m[3])+Math.abs(m[7])+Math.abs(m[11])+Math.abs(m[15]-1)>1e-8)throw Error('Referencial inválido.');
  const cols=[0,4,8].map(i=>m.slice(i,i+3)),dot=(a,b)=>a.reduce((s,v,j)=>s+v*b[j],0);
  if(cols.some((a,i)=>cols.some((b,j)=>Math.abs(dot(a,b)-(i===j?1:0))>1e-5))||dot(cols[0],[cols[1][1]*cols[2][2]-cols[1][2]*cols[2][1],cols[1][2]*cols[2][0]-cols[1][0]*cols[2][2],cols[1][0]*cols[2][1]-cols[1][1]*cols[2][0]])<.99999)throw Error('A união exige referenciais rígidos, sem escala ou espelhamento.');
  return m;
 };
 const inverse=m=>{rigid(m);const a=[m[0],m[4],m[8],0,m[1],m[5],m[9],0,m[2],m[6],m[10],0,0,0,0,1];for(let i=0;i<3;i++)a[12+i]=-(a[i]*m[12]+a[4+i]*m[13]+a[8+i]*m[14]);return a;};
 rigid(refA);rigid(refB);
 const rows=parts.map(p=>({id:p.id,assembly:validAssembly(p.assembly),eligible:p.eligible!==false}));
 if(rows.some(p=>!id(p.id))||new Set(rows.map(p=>p.id)).size!==rows.length)throw Error('Identificadores de objetos inválidos.');
 const A=rows.find(p=>p.id===aId),B=rows.find(p=>p.id===bId);
 if(!A||!B)throw Error('Peça ausente.');
 if(A.assembly&&B.assembly&&A.assembly.group===B.assembly.group)throw Error('As peças já pertencem ao mesmo grupo; fechamento de ciclos não suportado.');
 const members=p=>p.assembly?rows.filter(q=>q.assembly?.group===p.assembly.group):[p];
 const left=members(A),right=members(B),all=[...left,...right],group=A.assembly?.group??B.assembly?.group??newGroup;
 if(!A.assembly&&!B.assembly&&rows.some(p=>p.assembly?.group===group))throw Error('Identificador de grupo em uso.');
 if(all.some(p=>!p.eligible))throw Error('Todos os membros dos grupos precisam estar sem cópias e com escala 100%.');
 const partId=p=>p.assembly?.part??p.id;
 if(new Set(all.map(partId)).size!==all.length)throw Error('Identificadores de partes em conflito.');
 const ids=ps=>new Set(ps.flatMap(p=>p.assembly?.links.map(l=>l.id)??[])),la=ids(left),lb=ids(right);
 if([...la].some(x=>lb.has(x)))throw Error('Identificadores de conexões em conflito entre grupos.');
 if(!Array.isArray(newLinks)||newLinks.length!==2||!newLinks.every(Array.isArray)||!newLinks[0].length||newLinks[0].length!==newLinks[1].length)throw Error('Novos vínculos inválidos.');
 const added=new Set(newLinks[0].map(l=>l.id));
 if(added.size!==newLinks[0].length||[...added].some(x=>la.has(x)||lb.has(x))||newLinks[0].some(l=>l.side!=='male'||!newLinks[1].some(q=>q.id===l.id&&q.side==='female'&&q.type===l.type)))throw Error('Novos pares incompatíveis ou identificadores em uso.');
 const root=A.assembly?multiply(rigid(A.assembly.matrix),inverse(refA)):B.assembly?multiply(rigid(B.assembly.matrix),inverse(refB)):null;
 const targetA=root?multiply(root,refA):refA,targetB=root?multiply(root,refB):refB;
 const transform=(p,target)=>p.assembly?multiply(target,inverse(p.assembly.matrix)):null;
 const ta=transform(A,targetA),tb=transform(B,targetB);
 const plans=[];
 for(const [side,ps,selected,target,t] of [[0,left,A,targetA,ta],[1,right,B,targetB,tb]])for(const p of ps){
  const links=[...(p.assembly?.links??[]),...(p===selected?newLinks[side]:[])];
  const matrix=p===selected?target:multiply(t,rigid(p.assembly.matrix));
  plans.push({id:p.id,assembly:validAssembly({version:1,group,part:partId(p),matrix,links})});
 }
 return plans;
}
// Reject a new face crossing any prior protected zone, in the current part frame.
export function protectJoinFace(links,toWorld,planePoint,normal){
 for(const l of links){const p=toWorld(l.anchor),d=p.reduce((s,v,i)=>s+(v-planePoint[i])*normal[i],0);classifyLink(d,l.radius,0);}
}
