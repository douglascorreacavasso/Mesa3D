// Read-only visual alignment plan. Landmarks are actual outer-perimeter endpoints, not fabricated box corners.
export function recoveryLandmarks(data,layer=0){
 const e=data?.ext;
 if(!e||!Number.isInteger(layer)||layer<0||!data.zs?.length||layer>=data.zs.length)throw Error('Camada inválida.');
 const p=[];
 for(let i=0;i<e.cam.length;i++)if(e.cam[i]===layer&&e.tipo[i]===1){
  for(const v of [[e.x0[i],e.y0[i]],[e.x1[i],e.y1[i]]]){if(!v.every(Number.isFinite))throw Error('Contorno inválido.');p.push(v);}
 }
 if(p.length<4)throw Error('Perímetro externo identificado insuficiente. Selecione referências manualmente no modelo; não use a caixa de purga.');
 const points=[],dirs=[[1,1],[-1,1],[-1,-1],[1,-1]];
 for(const d of dirs){let best=p[0];for(const v of p)if(v[0]*d[0]+v[1]*d[1]>best[0]*d[0]+best[1]*d[1])best=v;if(!points.some(q=>q[0]===best[0]&&q[1]===best[1]))points.push(best.slice());}
 if(points.length<3||!points.slice(2).some(v=>Math.abs((points[1][0]-points[0][0])*(v[1]-points[0][1])-(points[1][1]-points[0][1])*(v[0]-points[0][0]))>1e-8))throw Error('Referências não suficientes para orientar a peça.');
 return {camada:layer+1,z:data.zs[layer],pontos:points.map((xy,i)=>({id:String.fromCharCode(65+i),xy})),aviso:'Referências de perímetro nominal; podem pertencer a múltiplas peças. Confirme orientação, base e altura fisicamente. Não são comandos de movimento.'};
}

// Separate closed external-perimeter loops without guessing which is the physical part.
export function recoveryContours(data,layer=0){
 const e=data?.ext;
 if(!e||!Number.isInteger(layer)||layer<0||layer>=data.zs?.length||!Number.isFinite(data.zs[layer])||!e.cam||!['x0','y0','x1','y1','tipo'].every(k=>e[k]?.length===e.cam.length))throw Error('Camada ou geometria inválida.');
 const vertices=new Map(),edges=new Set(),links=new Map(),key=p=>JSON.stringify(p);let count=0;
 for(let i=0;i<e.cam.length;i++)if(e.cam[i]===layer&&e.tipo[i]===1){
  const a=[e.x0[i],e.y0[i]],b=[e.x1[i],e.y1[i]];
  if(![...a,...b].every(Number.isFinite)||++count>100000)throw Error('Contorno inválido ou acima de 100 mil segmentos.');
  const x=key(a),y=key(b);if(x===y)continue;const edge=JSON.stringify([x,y].sort());
  if(edges.has(edge))throw Error('Perímetro duplicado ou ambíguo.');
  edges.add(edge);vertices.set(x,a);vertices.set(y,b);
  for(const [u,v] of [[x,y],[y,x]]){if(!links.has(u))links.set(u,[]);links.get(u).push(v);}
 }
 if(!edges.size||[...links.values()].some(v=>v.length!==2))throw Error('Perímetro externo ausente, aberto ou ramificado.');
 const visited=new Set(),contours=[];
 for(const start of vertices.keys()){
  if(visited.has(start))continue;
  const points=[];let prev=null,cur=start;
  do{if(visited.has(cur))throw Error('Contorno inconsistente.');visited.add(cur);points.push(vertices.get(cur));const next=links.get(cur).find(v=>v!==prev);prev=cur;cur=next;}while(cur!==start);
  const area=Math.abs(points.reduce((s,p,i)=>{const q=points[(i+1)%points.length];return s+p[0]*q[1]-p[1]*q[0];},0))/2;
  if(points.length<3||area<1e-8)throw Error('Contorno sem área útil.');
  contours.push({id:contours.length+1,points,area});if(contours.length>128)throw Error('Muitos contornos; escolha uma camada mais simples.');
 }
 return contours;
}
function noncollinear(p){const [a,b]=p;return p.slice(2).some(c=>Math.abs((b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]))>1e-8);}
export function contourLandmarks(contour,indices=null){
 const p=contour?.points;if(!Array.isArray(p)||p.length<3||p.some(v=>!Array.isArray(v)||v.length!==2||!v.every(Number.isFinite)))throw Error('Contorno inválido.');
 let chosen=indices;
 if(chosen===null){chosen=[];for(const d of [[1,1],[-1,1],[-1,-1],[1,-1]]){let best=0;for(let i=1;i<p.length;i++)if(p[i][0]*d[0]+p[i][1]*d[1]>p[best][0]*d[0]+p[best][1]*d[1])best=i;if(!chosen.includes(best))chosen.push(best);}}
 if(!Array.isArray(chosen)||chosen.length<3||chosen.length>4||new Set(chosen).size!==chosen.length||chosen.some(i=>!Number.isInteger(i)||i<0||i>=p.length)||!noncollinear(chosen.map(i=>p[i])))throw Error('Marque 3 ou 4 pontos distintos e não colineares.');
 return chosen.map((i,j)=>({id:String.fromCharCode(65+j),index:i,xy:p[i].slice()}));
}
// Rigid least-squares alignment. No scaling, reflection or coordinate-origin changes.
export function assessRecoveryAlignment(nominal,measured,{tolerance=.25}={}){
 if(!Array.isArray(nominal)||!Array.isArray(measured)||nominal.length!==measured.length||nominal.length<3||nominal.length>4||![...nominal,...measured].every(p=>Array.isArray(p)&&p.length===2&&p.every(Number.isFinite))||!noncollinear(nominal)||!noncollinear(measured)||!Number.isFinite(tolerance)||tolerance<.01||tolerance>1)throw Error('Medições ou tolerância inválidas.');
 const center=p=>[0,1].map(i=>p.reduce((s,v)=>s+v[i],0)/p.length),a=center(nominal),b=center(measured);let dot=0,cross=0;
 for(let i=0;i<nominal.length;i++){const x=nominal[i][0]-a[0],y=nominal[i][1]-a[1],u=measured[i][0]-b[0],v=measured[i][1]-b[1];dot+=x*u+y*v;cross+=x*v-y*u;}
 const displacement=nominal.map(([x,y],i)=>Math.hypot(x-measured[i][0],y-measured[i][1]));
 if(Math.hypot(dot,cross)<1e-10)return {rotacao_graus:null,translacao_mm:null,residuo_max_mm:null,desvio_max_mm:Math.max(...displacement),pontos:displacement.map((v,i)=>({id:String.fromCharCode(65+i),residual:null,desvio_nominal:v})),tolerancia_mm:tolerance,geometria_compativel:false,alinhamento_nominal:false,orientacao_indeterminada:true};
 const angle=Math.atan2(cross,dot),co=Math.cos(angle),si=Math.sin(angle),tx=b[0]-co*a[0]+si*a[1],ty=b[1]-si*a[0]-co*a[1];
 const distances=nominal.map(([x,y],i)=>({id:String.fromCharCode(65+i),residual:Math.hypot(co*x-si*y+tx-measured[i][0],si*x+co*y+ty-measured[i][1]),desvio_nominal:displacement[i]}));
 const maxResidual=Math.max(...distances.map(d=>d.residual)),maxDisplacement=Math.max(...displacement);
 return {rotacao_graus:angle*180/Math.PI,translacao_mm:[tx,ty],residuo_max_mm:maxResidual,desvio_max_mm:maxDisplacement,pontos:distances,tolerancia_mm:tolerance,geometria_compativel:maxResidual<=tolerance,alinhamento_nominal:maxResidual<=tolerance&&maxDisplacement<=tolerance,orientacao_indeterminada:false};
}
export function recoveryHeight(zs,height,confirmedLayer,mesaZ,{tolerance=.1,clearance=5}={}){
 if(!Array.isArray(zs)||!zs.length||zs.some((z,i)=>!Number.isFinite(z)||z<=0||i&&z<=zs[i-1])||!Number.isFinite(height)||height<=0||!Number.isFinite(mesaZ)||mesaZ<=0||!Number.isInteger(confirmedLayer)||confirmedLayer<1||confirmedLayer>zs.length||!Number.isFinite(tolerance)||tolerance<.01||tolerance>.5||!Number.isFinite(clearance)||clearance<5)throw Error('Altura, camada ou mesa inválida.');
 const z=zs[confirmedLayer-1],next=zs[confirmedLayer]??null,above=height+clearance,delta=height-z;
 return {camada_confirmada_operador:confirmedLayer,z_nominal:z,altura_medida:height,delta_mm:delta,proxima_camada_z:next,altura_referencia_livre:above,altura_compativel:Math.abs(delta)<=tolerance,espaco_z_disponivel:above<=mesaZ&&z<=mesaZ&&(next===null||next<=mesaZ),ha_camada_seguinte:next!==null};
}

// Read-only reconstruction for a deliberately narrow linear, single-tool Marlin subset.
// Never emit executable recovery G-code. All positions are commanded, not measured.
export function reconstructRecovery(text,confirmedZ,mesa,{onMove}={}){
 if(typeof text!=='string'||!text.trim()||text.length>20000000||!Number.isFinite(confirmedZ)||confirmedZ<=0||!Array.isArray(mesa)||mesa.length!==3||mesa.some(v=>!Number.isFinite(v)||v<=0))throw Error('Arquivo, camada ou volume inválido.');
 const allowed={G0:'XYZEF',G1:'XYZEF',G21:'',G28:'',G90:'',G91:'',G92:'E',M82:'',M83:'',M104:'S',M109:'SR',M140:'S',M190:'SR',M106:'S',M107:'',M400:'',M105:'',M84:'',M220:'S',M221:'S',M204:'SPTR',G4:'PS',M73:'PR'};
 let s={xyz:[null,null,null],e:null,relativeXYZ:false,relativeE:null,feed:null,nozzle:null,bed:null,fan:null,speedFactor:null,flowFactor:null,acceleration:{},homed:false,motorsDisabled:false};
 const clone=()=>({...s,xyz:s.xyz.slice(),acceleration:{...s.acceleration}});
 let previousZ=null,last=null,next=null,depositCount=0,commands=0,confirmedCount=0,lo=[Infinity,Infinity,Infinity],hi=[-Infinity,-Infinity,-Infinity],retractDebt=0;
 const err=(line,msg)=>{throw Error('Linha '+line+': '+msg);};
 const inBounds=p=>p.every((v,i)=>v!==null&&Number.isFinite(v)&&v>=-1e-7&&v<=mesa[i]+1e-7);
 const lines=text.split(/\r?\n/);
 for(let i=0;i<lines.length;i++){
  const raw=lines[i].split(';',1)[0].trim().toUpperCase();if(!raw)continue;
  if(++commands>1000000)throw Error('Limite de um milhão de comandos.');
  const m=/^([GM]\d+)(?=\s|$|[A-Z])(.*)$/.exec(raw);if(!m||!Object.hasOwn(allowed,m[1]))err(i+1,'Comando não reconstruído: '+raw.slice(0,60));
  const cmd=m[1],a={},tail=m[2].trim();
  const token=/^([A-Z])\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))/;
  let rest=tail;
  while(rest){const t=token.exec(rest);if(!t||!allowed[cmd].includes(t[1])||Object.hasOwn(a,t[1]))err(i+1,'Parâmetro inválido ou não suportado.');const v=Number(t[2]);if(!Number.isFinite(v))err(i+1,'Valor não finito.');a[t[1]]=v;rest=rest.slice(t[0].length).trim();}
  const before=clone();
  if(cmd==='G28'){if(depositCount&&!next)err(i+1,'Homing após deposição e antes do limite escolhido.');s.xyz=[0,0,0];s.homed=true;s.motorsDisabled=false;}
  else if(cmd==='G90'||cmd==='G91'){s.relativeXYZ=cmd==='G91';s.relativeE=null;}
  else if(cmd==='M82'||cmd==='M83')s.relativeE=cmd==='M83';
  else if(cmd==='G92'){if(!Object.hasOwn(a,'E'))err(i+1,'G92 sem E.');s.e=a.E;}
  else if(cmd==='M104'||cmd==='M109'||cmd==='M140'||cmd==='M190'){
   if(Object.keys(a).length!==1)err(i+1,'Alvo térmico ambíguo.');const v=a.S??a.R,isNozzle=cmd==='M104'||cmd==='M109';if(!Number.isFinite(v)||v<0||v>(isNozzle?250:100))err(i+1,'Alvo térmico fora do subconjunto de análise.');
   if(isNozzle)s.nozzle=v;else s.bed=v;
  }else if(cmd==='M106'||cmd==='M107'){const v=cmd==='M107'?0:a.S??255;if(v<0||v>255)err(i+1,'Ventilação inválida.');s.fan=v;}
  else if(cmd==='M220'||cmd==='M221'){if(!Number.isFinite(a.S)||a.S<=0||a.S>300)err(i+1,'Fator inválido.');if(cmd==='M220')s.speedFactor=a.S;else s.flowFactor=a.S;}
  else if(cmd==='M204'){if(!Object.keys(a).length||Object.values(a).some(v=>v<=0))err(i+1,'Aceleração inválida.');Object.assign(s.acceleration,a);}
  else if(cmd==='M84'){s.motorsDisabled=true;s.homed=false;}
  else if(cmd==='G0'||cmd==='G1'){
   if(!Object.keys(a).length)err(i+1,'Movimento vazio.');
   if(Object.hasOwn(a,'F')){if(a.F<=0)err(i+1,'Velocidade inválida.');s.feed=a.F;}
   for(const [j,k] of [...'XYZ'].entries())if(Object.hasOwn(a,k)){
    if(!s.homed||s.motorsDisabled||s.relativeXYZ&&s.xyz[j]===null)err(i+1,'Referencial de movimento não estabelecido.');
    s.xyz[j]=s.relativeXYZ?s.xyz[j]+a[k]:a[k];
   }
   if(!inBounds(s.xyz))err(i+1,'Coordenada desconhecida ou fora da mesa.');
   let de=0;
   if(Object.hasOwn(a,'E')){
    if(s.e===null)err(i+1,'Origem de extrusão desconhecida; requer G92 E.');
    const relative=s.relativeE??s.relativeXYZ,e=relative?s.e+a.E:a.E;de=e-s.e;s.e=e;
   }
   const xy=Math.hypot(s.xyz[0]-before.xyz[0],s.xyz[1]-before.xyz[1]),dz=Math.abs(s.xyz[2]-before.xyz[2]),debtBefore=retractDebt;
   if(de<0)retractDebt+=-de;else if(de>0)retractDebt=Math.max(0,retractDebt-de);
   const depositing=de>1e-8&&xy>1e-7;
   if(depositing){
    if(!s.homed||s.motorsDisabled||!inBounds(before.xyz)||dz>1e-6||s.xyz[2]<=0||debtBefore>1e-7)err(i+1,'Deposição não planar, retração não compensada ou referencial indefinido.');
    const z=s.xyz[2];if(previousZ!==null&&z<previousZ-1e-6)err(i+1,'Deposição fora de ordem de camadas (ex.: impressão sequencial).');
    previousZ=z;depositCount++;
    if(z<=confirmedZ+1e-6){
     for(const p of [before.xyz,s.xyz])for(let j=0;j<3;j++){lo[j]=Math.min(lo[j],p[j]);hi[j]=Math.max(hi[j],p[j]);}
     confirmedCount++;if(Math.abs(z-confirmedZ)<=1e-6)last={linha:i+1,comando:commands,estado:clone()};
    }else if(!next){next={linha:i+1,comando:commands,estado_antes:before,estado_depois:clone(),z,retracao_pendente_mm:debtBefore};}
   }
   if(onMove)onMove({line:i+1,from:before.xyz.slice(),to:s.xyz.slice(),eBefore:before.e,eAfter:s.e,feed:s.feed,de,depositing});
  }
 }
 if(!last||!next||!confirmedCount)throw Error('Limite de camada não encontrado ou sem deposição seguinte.');
 if(next.estado_antes.feed===null||next.estado_antes.nozzle===null||next.estado_antes.bed===null)throw Error('Estado modal térmico ou de velocidade incompleto.');
 return {ultima_deposicao_confirmada_nominal:last,primeira_deposicao_seguinte:next,depositos_ate_camada:confirmedCount,depositos_total:depositCount,comandos_total:commands,limites_depositados:{min:lo,max:hi},retomada_autorizada:false,aviso:'Estado do arquivo original, não posição física. Comandos entre as duas deposições não devem ser reaplicados automaticamente.'};
}
// Conservative virtual envelope. The simulated tip never descends toward the part.
export function previewRecoveryApproach(reconstruction,{start,mesa,height,headRadius,headBelow=0,margin=5}){
 const box=reconstruction?.limites_depositados,target=reconstruction?.primeira_deposicao_seguinte?.estado_antes?.xyz;
 if(!box||!Array.isArray(target)||![start,mesa,target,box.min,box.max].every(p=>Array.isArray(p)&&p.length===3&&p.every(Number.isFinite))||mesa.some(v=>v<=0)||!Number.isFinite(height)||height<=0||!Number.isFinite(headRadius)||headRadius<=0||headRadius>100||!Number.isFinite(headBelow)||headBelow<0||headBelow>100||!Number.isFinite(margin)||margin<5||margin>100)throw Error('Parâmetros de simulação inválidos.');
 const top=Math.max(height,box.max[2]),safeZ=Math.max(start[2],top+headBelow+margin),within=p=>p.every((v,i)=>v>=0&&v<=mesa[i]);
 const footprint={min:[box.min[0]-headRadius-margin,box.min[1]-headRadius-margin],max:[box.max[0]+headRadius+margin,box.max[1]+headRadius+margin]};
 const inside=p=>p[0]>=footprint.min[0]&&p[0]<=footprint.max[0]&&p[1]>=footprint.min[1]&&p[1]<=footprint.max[1];
 const reasons=[];
 if(!within(start)||!within(target))reasons.push('Referência inicial ou destino nominal fora da mesa.');
 if(safeZ>mesa[2])reasons.push('Sem margem vertical para a envoltória declarada.');
 if(start[2]<top+headBelow+margin&&inside(start))reasons.push('Elevação inicial intersecta a envoltória conservadora; posição inicial não avaliada como livre.');
 const points=[start.slice(),[start[0],start[1],safeZ],[target[0],target[1],safeZ]];
 if(points.some(p=>!within(p)))reasons.push('Trajeto nominal excede o volume.');
 return {pontos_simulados:points,altura_segura_nominal:safeZ,envoltoria_xy:footprint,topo_considerado:top,alertas:reasons,triagem_nominal_sem_alertas:reasons.length===0,descida_simulada:false,retomada_autorizada:false,aviso:'Caixa conservadora de todas as deposições anteriores; não inclui suportes físicos externos, cabos, grampos ou geometria real da máquina. Não é trajetória executável.'};
}

// Virtual-only swept AABB checks. Boxes are measured relative to the nozzle tip.
function recoveryBox(min,max,label){
 if(![min,max].every(p=>Array.isArray(p)&&p.length===3&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<=10000))||min.some((v,i)=>v>max[i]))throw Error('Caixa inválida: '+label);
 return {min:min.slice(),max:max.slice()};
}
function sweptEntry(a,b,box){
 let enter=0,exit=1;
 for(let i=0;i<3;i++){
  const d=b[i]-a[i];
  if(Math.abs(d)<1e-12){if(a[i]<box.min[i]||a[i]>box.max[i])return null;continue;}
  const t0=(box.min[i]-a[i])/d,t1=(box.max[i]-a[i])/d;
  enter=Math.max(enter,Math.min(t0,t1));exit=Math.min(exit,Math.max(t0,t1));
  if(enter>exit)return null;
 }
 return enter;
}
export function previewRecoveryEnvelope(reconstruction,{start,mesa,height,head,obstacles=[],margin=5,step=2}){
 const box=reconstruction?.limites_depositados,target=reconstruction?.primeira_deposicao_seguinte?.estado_antes?.xyz;
 if(!box||!Array.isArray(target)||![start,mesa,target].every(p=>Array.isArray(p)&&p.length===3&&p.every(v=>Number.isFinite(v)&&Math.abs(v)<=10000))||mesa.some(v=>v<=0||v>2000)||!Number.isFinite(height)||height<=0||height>2000||!Number.isFinite(margin)||margin<5||margin>100||!Number.isFinite(step)||step<.1||step>2||!Array.isArray(obstacles)||obstacles.length>32)throw Error('Parâmetros da envoltória inválidos.');
 const deposited=recoveryBox(box.min,box.max,'deposições'),h=recoveryBox(head?.min,head?.max,'cabeçote');
 if(h.min.some(v=>v>0||v< -100)||h.max.some(v=>v<0||v>100)||h.min.some((v,i)=>v===h.max[i]))throw Error('Envoltória deve incluir a ponta e ter dimensões não nulas, até 100 mm por direção.');
 if(deposited.min.some((v,i)=>v<0||deposited.max[i]>mesa[i]))throw Error('Deposições nominais fora do volume.');
 const objects=[{id:'peça e deposições anteriores',min:[deposited.min[0],deposited.min[1],0],max:[deposited.max[0],deposited.max[1],Math.max(height,deposited.max[2])]}];
 for(const [i,o] of obstacles.entries()){
  const b=recoveryBox(o?.min,o?.max,'obstáculo '+(i+1));
  if(b.min.some((v,j)=>v===b.max[j])||b.min[2]<0)throw Error('Obstáculo deve ter volume positivo e Z não negativo.');
  objects.push({id:'obstáculo '+(i+1),...b});
 }
 // Minkowski expansion with a uniform margin around each obstacle.
 const expanded=objects.map(o=>({id:o.id,min:o.min.map((v,i)=>v-h.max[i]-margin),max:o.max.map((v,i)=>v-h.min[i]+margin)}));
 const safeZ=Math.max(start[2],...expanded.map(o=>o.max[2]+.01));
 const points=[start.slice(),[start[0],start[1],safeZ],[target[0],target[1],safeZ]];
 const within=p=>p.every((v,i)=>v>=0&&v<=mesa[i]);
 const alerts=[],hits=[];
 if(!within(start)||!within(target))alerts.push('Referência inicial ou destino fora do volume nominal.');
 if(points.some(p=>!within(p)))alerts.push('Sem margem suficiente no volume nominal da ponta.');
 for(let i=0;i<points.length-1;i++)for(const o of expanded){const t=sweptEntry(points[i],points[i+1],o);if(t!==null)hits.push({trecho:i+1,obstaculo:o.id,progresso:t,xyz:points[i].map((v,j)=>v+(points[i+1][j]-v)*t)});}
 if(hits.length)alerts.push('Interseção contínua com a envoltória expandida.');
 const lengths=points.slice(1).map((p,i)=>Math.hypot(...p.map((v,j)=>v-points[i][j])));
 const increments=lengths.map(v=>Math.ceil(v/step)),total=increments.reduce((s,v)=>s+v,0);
 return {pontos_simulados:points,altura_segura_nominal:safeZ,envoltoria_xy:{min:expanded[0].min.slice(0,2),max:expanded[0].max.slice(0,2)},cabecote:h,obstaculos:objects,envoltorias_expandidas:expanded,interferencias:hits,alertas:alerts,incrementos_por_trecho:increments,incrementos_total:total,passo_max_mm:step,triagem_nominal_sem_alertas:alerts.length===0,descida_simulada:false,retomada_autorizada:false,aviso:'Triagem contínua de caixas declaradas e ponta dentro do volume nominal. Não modela a cinemática, o volume mecânico integral, cabos ou obstáculos não cadastrados. Nenhum comando executável.'};
}
export function recoveryVirtualPose(sim,index){
 const points=sim?.pontos_simulados,counts=sim?.incrementos_por_trecho;
 if(!sim?.triagem_nominal_sem_alertas||!Array.isArray(points)||!Array.isArray(counts)||points.length!==counts.length+1||!Number.isInteger(index)||index<0||index>sim.incrementos_total||counts.some(n=>!Number.isInteger(n)||n<0)||counts.reduce((s,n)=>s+n,0)!==sim.incrementos_total)throw Error('Passo virtual indisponível.');
 if(index===0)return {indice:0,xyz:points[0].slice(),final:sim.incrementos_total===0};
 let left=index;
 for(let i=0;i<counts.length;i++){if(counts[i]&&left<=counts[i]){const t=left/counts[i];return {indice:index,xyz:points[i].map((v,j)=>v+(points[i+1][j]-v)*t),final:index===sim.incrementos_total};}left-=counts[i];}
 throw Error('Passo virtual inconsistente.');
}
export function recoveryIdentity(digest,recorded=null){
 if(typeof digest!=='string'||!/^[0-9a-f]{64}$/.test(digest)||recorded!==null&&(typeof recorded!=='string'||!/^[0-9a-f]{64}$/.test(recorded)))throw Error('SHA-256 inválido.');
 return {sha256:digest,sha256_diario:recorded,correspondencia_diario:recorded===null?'sem-registro':digest===recorded?'correspondente':'divergente',identidade_fisica_confirmada:false};
}
export async function recoveryDigest(text){
 if(typeof text!=='string'||!text.length||text.length>20000000)throw Error('Arquivo inválido para SHA-256.');
 if(!globalThis.crypto?.subtle||typeof TextEncoder==='undefined')throw Error('SHA-256 indisponível neste ambiente. Use o servidor local ou navegador seguro.');
 const buffer=await globalThis.crypto.subtle.digest('SHA-256',new TextEncoder().encode(text));
 return Array.from(new Uint8Array(buffer),v=>v.toString(16).padStart(2,'0')).join('');
}


// Independent read-only suffix replay. No executable recovery commands.
export function compareRecoveryContinuation(text,confirmedZ,mesa,{maxMoves=100000,interruptAfter=null}={}){
 if(!Number.isInteger(maxMoves)||maxMoves<1||maxMoves>100000||interruptAfter!==null&&(!Number.isInteger(interruptAfter)||interruptAfter<0||interruptAfter>maxMoves))throw Error('Limite da comparação inválido.');
 const suffix=[],layers=new Map();let found=false,previous=0;
 const state=reconstructRecovery(text,confirmedZ,mesa,{onMove:m=>{
  if(m.depositing){const z=m.to[2],key=z.toFixed(6);let row=layers.get(key);if(!row){if(layers.size>=20000)throw Error('Limite de camadas da comparação.');row={z,depositos_anteriores:0,depositos_restantes:0,comprimento_restante_mm:0};layers.set(key,row);}
   if(z<=confirmedZ+1e-6){row.depositos_anteriores++;previous++;}else{row.depositos_restantes++;row.comprimento_restante_mm+=Math.hypot(...m.to.map((v,i)=>v-m.from[i]));found=true;}
  }
  if(found){if(suffix.length>=maxMoves)throw Error('Limite de movimentos da continuação virtual; arquivo não avaliado integralmente.');suffix.push(m);}
 }});
 const boundary=state.primeira_deposicao_seguinte,initial=boundary.estado_antes;
 let xyz=initial.xyz.slice(),e=initial.e,relative=initial.relativeXYZ,relativeE=initial.relativeE,feed=initial.feed,homed=initial.homed&&!initial.motorsDisabled;
 let matched=0,depositMatched=0,firstIssue=null,paused=null,lowMoves=0,travel=0,material=0;
 const alerts=[],near=(a,b)=>a===b||Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=1e-7,same=(a,b)=>a.every((v,i)=>near(v,b[i]));
 const snapshot=()=>({xyz:xyz.slice(),e,relativeXYZ:relative,relativeE,feed});
 const fail=(line,reason)=>{if(!firstIssue)firstIssue={linha:line,motivo:reason};};
 const lines=text.split(/\r?\n/);
 if(interruptAfter!==null&&interruptAfter>suffix.length)throw Error('Interrupção além do número de movimentos restantes.');
 for(let i=boundary.linha-1;i<lines.length;i++){
  if(interruptAfter!==null&&matched===interruptAfter){paused={apos_movimentos:matched,proxima_linha:i+1,estado_nominal:snapshot(),posicao_fisica_confirmada:false};break;}
  const raw=lines[i].split(';',1)[0].trim().toUpperCase();if(!raw)continue;
  const m=/^([GM]\d+)(.*)$/.exec(raw);if(!m){fail(i+1,'sintaxe não reconhecida');break;}
  const cmd=m[1],args={};let tail=m[2].trim();
  while(tail){const token=/^([A-Z])\s*([+-]?(?:\d+(?:\.\d*)?|\.\d+))/.exec(tail);if(!token){fail(i+1,'parâmetro não reconhecido');break;}args[token[1]]=Number(token[2]);tail=tail.slice(token[0].length).trim();}
  if(firstIssue)break;
  if(cmd==='G28'){fail(i+1,'homing na parte restante: não reproduzido');break;}
  if(cmd==='M84'){homed=false;continue;}
  if(cmd==='G90'||cmd==='G91'){relative=cmd==='G91';relativeE=null;continue;}
  if(cmd==='M82'||cmd==='M83'){relativeE=cmd==='M83';continue;}
  if(cmd==='G92'){e=args.E;continue;}
  if(cmd!=='G0'&&cmd!=='G1')continue;
  const ref=suffix[matched],before=xyz.slice(),beforeE=e;
  if(!ref||ref.line!==i+1||!same(before,ref.from)||!near(beforeE,ref.eBefore)){fail(i+1,'estado anterior divergente');break;}
  if(Object.hasOwn(args,'F'))feed=args.F;
  for(let k=0;k<3;k++){const axis='XYZ'[k];if(Object.hasOwn(args,axis))xyz[k]=relative?xyz[k]+args[axis]:args[axis];}
  if(Object.hasOwn(args,'E'))e=(relativeE??relative)?e+args.E:args.E;
  if(!homed||!same(xyz,ref.to)||!near(e,ref.eAfter)||!near(feed,ref.feed)){fail(i+1,'posição, extrusão, velocidade ou referencial divergente');break;}
  const delta=e===null||beforeE===null?0:e-beforeE,dist=Math.hypot(...xyz.map((v,k)=>v-before[k]));
  const deposition=delta>1e-8&&Math.hypot(xyz[0]-before[0],xyz[1]-before[1])>1e-7;
  if(deposition!==ref.depositing||!near(delta,ref.de)){fail(i+1,'classificação ou extrusão divergente');break;}
  if(deposition&&xyz[2]<=confirmedZ+1e-6){fail(i+1,'deposição repetida em camada declarada concluída');break;}
  if(dist>1e-7&&Math.min(before[2],xyz[2])<=confirmedZ+1e-6)lowMoves++;
  if(deposition){depositMatched++;material+=delta;}else travel+=dist;
  matched++;
 }
 if(!paused&&!firstIssue&&interruptAfter!==null&&matched===interruptAfter)paused={apos_movimentos:matched,proxima_linha:null,estado_nominal:snapshot(),posicao_fisica_confirmada:false};
 if(firstIssue)alerts.push(firstIssue.motivo);
 if(lowMoves)alerts.push(lowMoves+' movimento(s) nominal(is) com Z até a altura da camada concluída; requer análise de interferência.');
 if(!paused&&matched!==suffix.length&&!firstIssue){fail(lines.length,'trajetória incompleta');alerts.push(firstIssue.motivo);}
 const complete=!paused&&!firstIssue&&matched===suffix.length;
 return {camada_z:confirmedZ,linha_inicio:boundary.linha,depositos_ja_declarados:previous,movimentos_restantes:suffix.length,movimentos_comparados:matched,depositos_comparados:depositMatched,extrusao_nominal_depositos_mm:material,deslocamentos_sem_deposicao_mm:travel,camadas:[...layers.values()],movimentos_z_baixo:lowMoves,primeira_divergencia:firstIssue,interrupcao_virtual:paused,comparacao_completa:complete,trajetoria_nominal_correspondente:complete,alertas:alerts,retomada_autorizada:false,aviso:'Reexecução matemática independente de XYZ/E e velocidade do mesmo arquivo, iniciada em estado hipotético. Não reproduz firmware, aquecimento, fluxo físico, colisões, movimentos de aproximação ou comandos de retomada. Não certifica impressão.'};
}
