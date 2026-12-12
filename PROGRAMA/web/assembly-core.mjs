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
