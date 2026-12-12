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
