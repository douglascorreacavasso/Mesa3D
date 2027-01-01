// Mesa3D: dimensionamento verificável em mm. Não imprime, não fatia, não altera firmware.
import {parseDecimal} from './manip-core.mjs';

const AXES=['x','y','z'];
const MIN_SCALE=1e-8, MIN_FACTOR=1e-6, MAX_FACTOR=1e6, MAX_EDIT=1e6;
const MAX_STL_TRIANGLES=1_000_000;
const vec=(a,positive=false)=>Array.isArray(a)&&a.length===3&&a.every(v=>typeof v==='number'&&Number.isFinite(v)&&(positive?v>0:v>=0));
const validScale=a=>Array.isArray(a)&&a.length===3&&a.every(x=>typeof x==='number'&&Number.isFinite(x)&&Math.abs(x)>MIN_SCALE);
const finitePose=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(Number.isFinite);
const near=(a,b,abs=1e-6,rel=1e-7)=>Number.isFinite(a)&&Number.isFinite(b)&&Math.abs(a-b)<=Math.max(abs,Math.abs(b)*rel);
const arrayNear=(a,b,abs,rel)=>Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.every((v,i)=>near(v,b[i],abs,rel));
const assert=(ok,msg)=>{if(!ok)throw Error(msg);};

export function scaleByFactor(scales,axis,factor,locked=true){
  assert(validScale(scales),'Escala de origem inválida.');
  assert(locked===true||locked===false,'Modo de escala inválido.');
  const i=AXES.indexOf(axis);
  assert(i>=0||axis==='todos','Eixo de escala inválido.');
  assert(Number.isFinite(factor)&&factor>=MIN_FACTOR&&factor<=MAX_FACTOR,'Fator fora da faixa segura de edição.');
  const s=scales.map((x,j)=>(locked||axis==='todos'||i===j)?x*factor:x);
  assert(validScale(s),'A escala resultante é inválida; peça preservada.');
  return s;
}

export function readDimensionState(mesh,THREE,boxFor){
  assert(mesh&&mesh.geometry&&typeof mesh.geometry.computeBoundingBox==='function','Selecione uma peça com geometria.');
  mesh.updateMatrixWorld(true);
  mesh.geometry.computeBoundingBox();
  const g=mesh.geometry.boundingBox;
  assert(g&&!g.isEmpty(),'Peça sem dimensão mensurável.');
  const raw=g.getSize(new THREE.Vector3()).toArray(), scale=mesh.scale.toArray();
  const world=boxFor(mesh).getSize(new THREE.Vector3()).toArray();
  const local=raw.map((x,i)=>x*Math.abs(scale[i]));
  const position=mesh.position.toArray(), quaternion=mesh.quaternion.toArray();
  assert(vec(local)&&vec(world)&&validScale(scale)&&finitePose(position,3)&&finitePose(quaternion,4),'Dimensões ou transformação inválidas.');
  return {scale,localMm:local,worldMm:world,position,quaternion};
}

function validState(s){
  return !!s&&validScale(s.scale)&&vec(s.localMm)&&vec(s.worldMm)&&finitePose(s.position,3)&&finitePose(s.quaternion,4);
}

/** Numeric fields: t size (world/bed if locked, local if free); e factor of scale (%). */
export function planDimensionEdit(state,key,input,locked=true){
  assert(validState(state),'Geometria ou transformação de origem inválida.');
  assert(typeof key==='string'&&/^[et][xyz]$/.test(key),'Campo dimensional inválido.');
  assert(typeof locked==='boolean','Modo de escala inválido.');
  const value=parseDecimal(input);
  assert(value!==null&&Number.isFinite(value)&&value>0&&value<=MAX_EDIT,'Informe medida positiva válida (mm ou %).');
  const axis=key[1], i=AXES.indexOf(axis);
  const basis=key[0]==='e'?'percent':locked?'world_mm':'local_mm';
  const current=basis==='percent'?100*Math.abs(state.scale[i]):basis==='world_mm'?state.worldMm[i]:state.localMm[i];
  assert(Number.isFinite(current)&&current>MIN_SCALE,'Dimensão de origem nula ou inválida.');
  const factor=value/current;
  const nextScale=scaleByFactor(state.scale,axis,factor,locked);
  const expectedLocal=state.localMm.map((x,j)=>locked||i===j?x*factor:x);
  const expectedWorld=locked?state.worldMm.map(x=>x*factor):null;
  assert(vec(expectedLocal)&&expectedLocal.every(x=>x<=MAX_EDIT),'Dimensão resultante excede faixa de edição.');
  if(expectedWorld) assert(vec(expectedWorld)&&expectedWorld.every(x=>x<=MAX_EDIT),'Dimensão na mesa excede faixa de edição.');
  return {key,axis,value,basis,locked,factor,nextScale,expectedLocalMm:expectedLocal,expectedWorldMm:expectedWorld,
          before:{scale:[...state.scale],localMm:[...state.localMm],worldMm:[...state.worldMm],position:[...state.position],quaternion:[...state.quaternion]}};
}

/** Native transaction: test actual bounding dimensions before a single undo snapshot.
 * Preview mutates only the selected mesh's transform synchronously and restores it
 * before guardar. Source geometry, other objects, and device are not modified.
 */
export function applyDimensionPlan(mesh,plan,{readState,settle,saveUndo}){
  assert(typeof readState==='function'&&typeof settle==='function'&&typeof saveUndo==='function','Adaptador dimensional ausente.');
  assert(plan&&plan.before&&validScale(plan.nextScale),'Plano inválido.');
  const prior=readState(mesh), same=Object.keys(plan.before).every(k=>arrayNear(prior[k],plan.before[k],1e-9,1e-9));
  assert(same,'A seleção ou transformação mudou; confira novamente a medida.');
  if(plan.factor===1)return {changed:false,state:prior};
  const s0=mesh.scale.clone(),p0=mesh.position.clone();
  let after,scaled,positioned;
  try{
    mesh.scale.fromArray(plan.nextScale);
    settle(mesh);
    after=readState(mesh);
    assert(validState(after),'A dimensão efetiva ficou inválida.');
    assert(arrayNear(after.localMm,plan.expectedLocalMm),'Dimensão local divergente; peça preservada.');
    if(plan.expectedWorldMm) assert(arrayNear(after.worldMm,plan.expectedWorldMm),'A dimensão efetiva na mesa divergiu; peça preservada.');
    const i=AXES.indexOf(plan.axis),actual=plan.basis==='world_mm'?after.worldMm[i]:plan.basis==='local_mm'?after.localMm[i]:100*Math.abs(after.scale[i]);
    assert(near(actual,plan.value),'A medida de destino não foi confirmada; peça preservada.');
    assert(after.worldMm.every(v=>v<=MAX_EDIT),'Dimensão na mesa excede faixa de edição.');
    scaled=mesh.scale.clone();positioned=mesh.position.clone();
  }finally{
    mesh.scale.copy(s0);mesh.position.copy(p0);mesh.updateMatrixWorld(true);
  }
  saveUndo();
  mesh.scale.copy(scaled);mesh.position.copy(positioned);mesh.updateMatrixWorld(true);
  return {changed:true,state:after};
}

/** Read coordinates from serialized binary STL (not metadata or the preview). */
export function binaryStlBounds(buffer){
  assert(buffer instanceof ArrayBuffer&&buffer.byteLength>=84,'STL binário inválido.');
  const dv=new DataView(buffer),n=dv.getUint32(80,true);
  assert(n>0&&n<=MAX_STL_TRIANGLES&&buffer.byteLength===84+50*n,'Contagem ou tamanho STL inválido.');
  const min=[Infinity,Infinity,Infinity],max=[-Infinity,-Infinity,-Infinity];
  for(let i=0;i<n;i++){
    const base=84+50*i+12;
    for(let v=0;v<3;v++)for(let axis=0;axis<3;axis++){
      const x=dv.getFloat32(base+12*v+4*axis,true);
      assert(Number.isFinite(x),'STL contém coordenada inválida.');
      min[axis]=Math.min(min[axis],x);max[axis]=Math.max(max[axis],x);
    }
  }
  const sizeMm=max.map((v,i)=>v-min[i]);
  assert(vec(sizeMm,true),'STL sem volume tridimensional mensurável.');
  return {min,max,sizeMm,triangles:n};
}

/** Export only the selected object, through the existing native world-triangle and STL encoders.
 * Binary STL has no embedded unit. Mesa3D interprets these coordinate units as mm.
 */
export function verifiedDimensionStl(mesh,{readState,trianglesWorld,stlBinary}){
  const expected=readState(mesh).worldMm;
  assert(vec(expected,true),'Antes de exportar, a peça precisa de dimensões XYZ positivas na mesa.');
  const count=mesh?.geometry?.index?.count;
  assert(Number.isInteger(count)&&count>0&&count%3===0&&count/3<=MAX_STL_TRIANGLES,'Malha sem índices ou acima de 1 milhão de triângulos; não exportada por esta verificação.');
  const triangles=trianglesWorld(mesh);
  assert(triangles instanceof Float32Array&&triangles.length===count*3,'Triângulos transformados inválidos.');
  const buffer=stlBinary(triangles), measured=binaryStlBounds(buffer);
  assert(measured.triangles===count/3,'STL perdeu triângulos.');
  const toleranceMm=expected.map(x=>Math.max(0.001,x*1e-6));
  assert(measured.sizeMm.every((x,i)=>Math.abs(x-expected[i])<=toleranceMm[i]),'O STL serializado divergiu das dimensões da mesa; exportação bloqueada.');
  return {buffer,expectedMm:[...expected],actualMm:measured.sizeMm,triangles:measured.triangles,toleranceMm,unitAssumption:'mm'};
}
