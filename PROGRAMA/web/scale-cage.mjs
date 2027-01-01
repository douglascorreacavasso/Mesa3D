// Native Mesa3D Scale Cage: geometry-independent anchored affine preview.
// mm units; no hardware, no slicing, no automatic reposition/repair.
const AXES=['x','y','z'], MIN=0.001, MAX=100000;
const insist=(ok,msg)=>{if(!ok)throw new Error(msg);};
const finite=v=>v.every(Number.isFinite);
const near=(a,b,tol=1e-7)=>Math.abs(a-b)<=tol*Math.max(1,Math.abs(a),Math.abs(b));
export function captureCage(mesh,T,mode='local'){
  insist(mesh?.geometry?.attributes?.position&&['local','world'].includes(mode),'Geometria ou eixo inválido.');
  insist(!mesh.userData.obj?.assembly,'Montagem vinculada: use as ferramentas de montagem; gaiola não altera encaixes.');
  insist(mesh.matrixAutoUpdate===true&&finite(mesh.scale.toArray())&&mesh.scale.toArray().every(x=>Math.abs(x)>1e-8),'Transformação inválida.');
  mesh.updateMatrixWorld(true);
  const parent=mesh.parent?.matrixWorld||new T.Matrix4();
  insist(parent.elements.every((x,i)=>near(x,new T.Matrix4().elements[i])),'Grupo transformado: selecione peça independente.');
  const rotation=mode==='local'?mesh.quaternion.clone():new T.Quaternion();
  const q=rotation;
  const frameToWorld=new T.Matrix4().makeRotationFromQuaternion(q);
  const worldToFrame=frameToWorld.clone().invert();
  const p=mesh.geometry.attributes.position, box=new T.Box3(), v=new T.Vector3();
  insist(p.count>0,'Malha vazia.');
  const map=worldToFrame.clone().multiply(mesh.matrixWorld);
  for(let i=0;i<p.count;i++){v.fromBufferAttribute(p,i).applyMatrix4(map);insist(finite(v.toArray()),'Coordenada inválida.');box.expandByPoint(v);}
  const size=box.getSize(new T.Vector3());
  insist(finite(size.toArray())&&size.toArray().every(x=>x>=MIN&&x<=MAX),'Peça sem dimensões tridimensionais válidas.');
  return {mesh,mode,T,frameToWorld,worldToFrame,box,size,world0:mesh.matrixWorld.clone(),position0:mesh.position.clone(),q0:mesh.quaternion.clone(),scale0:mesh.scale.clone(),geometry:mesh.geometry};
}
export function handleDescriptor(C,axis,side){
  insist(AXES.includes(axis)&&[1,-1].includes(side),'Alça inválida.');
  const p=C.box.getCenter(new C.T.Vector3());p[axis]=side>0?C.box.max[axis]:C.box.min[axis];
  const dir=new C.T.Vector3(...AXES.map(k=>k===axis?side:0)).applyMatrix4(C.frameToWorld).normalize();
  return {point:p.applyMatrix4(C.frameToWorld),direction:dir};
}
export function planCage(C,axis,side,delta,uniform=false){
  insist(AXES.includes(axis)&&[1,-1].includes(side)&&Number.isFinite(delta)&&typeof uniform==='boolean','Arraste inválido.');
  const D=C.size[axis],next=D+delta;
  insist(next>=MIN&&next<=MAX,'Dimensão fora do limite positivo.');
  const f=next/D, factors=new C.T.Vector3(1,1,1);
  if(uniform)factors.setScalar(f);else factors[axis]=f;
  const size=C.size.clone().multiply(factors);
  insist(finite(size.toArray())&&size.toArray().every(x=>x>=MIN&&x<=MAX),'Tamanho resultante inválido.');
  const anchor=C.box.getCenter(new C.T.Vector3());anchor[axis]=side>0?C.box.min[axis]:C.box.max[axis];
  const shift=(v)=>v.clone().sub(anchor).multiply(factors).add(anchor);
  const frameAffine=new C.T.Matrix4().makeTranslation(...anchor.toArray()).multiply(new C.T.Matrix4().makeScale(...factors.toArray())).multiply(new C.T.Matrix4().makeTranslation(...anchor.clone().negate().toArray()));
  const A=C.frameToWorld.clone().multiply(frameAffine).multiply(C.worldToFrame);
  return {matrix:A.clone().multiply(C.world0),targetBox:new C.T.Box3(shift(C.box.min),shift(C.box.max)),size,factors,delta:next-D,anchor:anchor.clone().applyMatrix4(C.frameToWorld),axis,side,uniform,changed:!near(f,1,1e-10)};
}
export function restoreCage(C){
  const m=C.mesh;m.matrixAutoUpdate=true;m.position.copy(C.position0);m.quaternion.copy(C.q0);m.scale.copy(C.scale0);m.geometry=C.geometry;m.updateMatrixWorld(true);
}
export function previewCage(C,P){
  const m=C.mesh;
  insist(m.geometry===C.geometry,'Geometria alterada durante o gesto.');
  m.matrixAutoUpdate=false;m.matrix.copy(P.matrix);m.matrixWorldNeedsUpdate=true;m.updateMatrixWorld(true);
}
export function prepareCageCommit(C,P,{allowBake=false}={}){
  insist(C.mesh.geometry===C.geometry,'Geometria alterada durante o gesto.');
  const pos=new C.T.Vector3(),q=new C.T.Quaternion(),scale=new C.T.Vector3();
  P.matrix.decompose(pos,q,scale);
  const recomposed=new C.T.Matrix4().compose(pos,q,scale);
  const exact=recomposed.elements.every((x,i)=>near(x,P.matrix.elements[i],1e-6));
  if(exact&&finite(pos.toArray())&&finite(q.toArray())&&finite(scale.toArray())&&scale.toArray().every(x=>Math.abs(x)>1e-8))
    return {pos,q,scale,geometry:C.geometry,baked:false};
  insist(allowBake,'Eixos da mesa nesta peça rotacionada exigem geometria própria. Separe as cópias vinculadas primeiro.');
  const m=C.mesh;
  insist(!m.userData.obj?.assembly&&!C.geometry.morphAttributes?.position?.length,'Malha vinculada ou deformável: transformação recusada.');
  // Affine transform into a new geometry buffer; indices/topology unchanged.
  // Old geometry remains immutable for undo and shared objects.
  const local=C.world0.clone().invert().multiply(P.matrix);
  const geometry=C.geometry.clone();
  try{
    geometry.applyMatrix4(local);geometry.computeBoundingBox();geometry.computeBoundingSphere();
    const p=geometry.attributes.position;
    for(let i=0;i<p.count;i++)insist(finite([p.getX(i),p.getY(i),p.getZ(i)]),'Geometria resultante inválida.');
    return {pos:C.position0.clone(),q:C.q0.clone(),scale:C.scale0.clone(),geometry,baked:true};
  }catch(e){geometry.dispose();throw e;}
}
export function applyCageCommit(C,R){
  const m=C.mesh;m.matrixAutoUpdate=true;m.position.copy(R.pos);m.quaternion.copy(R.q);m.scale.copy(R.scale);m.geometry=R.geometry;m.updateMatrixWorld(true);
}
/** Visual group: bounding lines and six face-center handles. Pixels scaled independently. */
export function cageGroup(C,box=C.box){
  const T=C.T,g=new T.Group(),center=box.getCenter(new T.Vector3()),size=box.getSize(new T.Vector3());
  g.userData.cage=true;
  const outline=new T.BoxGeometry(...size.toArray());const edges=new T.EdgesGeometry(outline);outline.dispose();
  const line=new T.LineSegments(edges,new T.LineBasicMaterial({color:0xf4d55b,transparent:true,opacity:.9,depthTest:false,depthWrite:false}));
  line.position.copy(center);line.renderOrder=11;g.add(line);
  const colors={x:0xff6969,y:0x86df78,z:0x77adff};
  for(const axis of AXES)for(const side of [-1,1]){
    const h=new T.Mesh(new T.BoxGeometry(1,1,1),new T.MeshBasicMaterial({color:colors[axis],depthTest:false,depthWrite:false,transparent:true,opacity:side===1?1:.8}));
    h.position.copy(center);h.position[axis]=side>0?box.max[axis]:box.min[axis];h.userData.alca={tipo:'cage',eixo:axis,side};h.renderOrder=12;g.add(h);
  }
  g.quaternion.setFromRotationMatrix(C.frameToWorld);g.updateMatrixWorld(true);
  return g;
}
export function resizeCageHandles(g,camera,viewportHeight){
  if(!g?.userData.cage||!(viewportHeight>0))return;
  g.updateMatrixWorld(true);camera.updateMatrixWorld(true);
  for(const h of g.children)if(h.userData.alca){
    const world=h.getWorldPosition(h.position.clone()),dist=world.clone().sub(camera.position).length();
    const perPixel=2*Math.tan(camera.fov*Math.PI/360)*dist/viewportHeight;
    h.scale.setScalar(Math.max(.035,Math.min(100,perPixel*18))); // ~18 px visible targets
  }
}
export function disposeCage(g){
  if(!g?.userData.cage)return;
  g.traverse(x=>{x.geometry?.dispose();x.material?.dispose();});
}
