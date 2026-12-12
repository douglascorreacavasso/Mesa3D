// Kinematic preview only: no collision, elasticity or print validation.
export function connectorMotion(result,progress){
 if(!Number.isFinite(progress)||progress<0||progress>1)throw Error('Progresso inválido.');
 const {type,center,depth,gap,slide,thread,bayonet}=result;
 if(!Array.isArray(center)||center.length!==3||!center.every(Number.isFinite)||!Number.isFinite(depth)||depth<=0||!Number.isFinite(gap)||gap<=0)throw Error('Dados de trajetória inválidos.');
 const t=progress,extra=Math.max(5,4*gap),travel=depth+extra;
 let offset=[0,0,-travel*(1-t)],angle=0,phase='Inserção axial',mode='axial',warning='Trajetória nominal; colisões não verificadas.';
 if(['dovetail_slide','t_slot_slide'].includes(type)){
  if(!slide||!['x','y'].includes(slide.axis)||!Number.isFinite(slide.length)||slide.length<=0)throw Error('Dados do trilho inválidos.');
  offset=[0,0,0];offset[slide.axis==='x'?0:1]=-(slide.length+extra)*(1-t);phase='Deslizamento lateral';mode='slide';
 }else if(type==='thread'){
  if(!thread||!Number.isFinite(thread.pitch)||thread.pitch<=0)throw Error('Passo inválido.');
  const d=travel*(1-t);angle=-2*Math.PI*Math.min(d,depth)/thread.pitch;phase=d>depth?'Aproximação':'Avanço helicoidal';mode='thread';
  warning='Rosca experimental: avanço nominal por volta; não certifica contato nem torque.';
 }else if(type==='bayonet'){
  if(!bayonet||bayonet.turnDegrees!==90)throw Error('Dados da baioneta inválidos.');
  const insertion=Math.min(1,t/.7);offset=[0,0,-travel*(1-insertion)];angle=Math.PI/2*(1-Math.max(0,(t-.7)/.3));phase=t<.7?'Inserção com linguetas alinhadas':'Giro de retenção';mode='bayonet';
 }else if(['snap_release','snap_retained','snap_oneway'].includes(type)){
  mode='snap';phase='Inserção com interferência';warning='Movimento rígido ilustrativo; a deformação necessária ao clique não é simulada.';
 }else if(!['round','square','hex','taper','mixed'].includes(type))throw Error('Modelo sem trajetória definida.');
 if(t===1){offset=[0,0,0];angle=0;phase='Posição final de referência';}
 // Canonicalize signed zero at exact phase boundaries.
 offset=offset.map(v=>v===0?0:v);
 // Rotate around connector center, not around origin of the model.
 const co=Math.cos(angle),si=Math.sin(angle);
 const translation=[center[0]-co*center[0]+si*center[1]+offset[0],center[1]-si*center[0]-co*center[1]+offset[1],offset[2]];
 return {mode,phase,warning,offset,angle,translation,progress:t};
}

// Transform the reference assembly into the actual moving-part pose.
// The female-moving pose is the inverse of the male-relative rigid transform.
export function assemblyMotionPose(t,side,progress){
 if(!t||!Array.isArray(t.pivot)||t.pivot.length!==3||!t.pivot.every(Number.isFinite)||!Array.isArray(t.axes)||t.axes.length!==3||t.axes.some(a=>!Array.isArray(a)||a.length!==3||!a.every(Number.isFinite))||!['male','female'].includes(side))throw Error('Referencial de movimento inválido.');
 const p=connectorMotion({...t,center:[0,0,0]},progress);
 const angle=side==='male'?p.angle:-p.angle,co=Math.cos(angle),si=Math.sin(angle);
 const [x,y,z]=p.offset,d=side==='male'?p.offset:[-co*x+si*y,-si*x-co*y,-z];
 const dot3=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0),world=v=>[0,1,2].map(i=>v.reduce((s,n,j)=>s+n*t.axes[j][i],0));
 const rotate=v=>{const [a,b,c]=t.axes.map(ax=>dot3(v,ax));return world([co*a-si*b,si*a+co*b,c]);};
 const cols=[[1,0,0],[0,1,0],[0,0,1]].map(rotate),rp=rotate(t.pivot),wd=world(d),offset=t.pivot.map((v,i)=>v-rp[i]+wd[i]);
 const matrix=progress===1?[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1]:[...cols[0],0,...cols[1],0,...cols[2],0,...offset,1];
 return {matrix,phase:p.phase,warning:p.warning,mode:p.mode,progress};
}
