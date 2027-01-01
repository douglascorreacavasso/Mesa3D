import test from 'node:test';
import assert from 'node:assert/strict';
import * as T from 'three';
import {captureCage,handleDescriptor,planCage,previewCage,restoreCage,prepareCageCommit,applyCageCommit,cageGroup,resizeCageHandles,disposeCage} from './scale-cage.mjs';
const near=(a,b,t=1e-5)=>assert.ok(Math.abs(a-b)<=t*Math.max(1,Math.abs(a),Math.abs(b)),a+' != '+b);
const vec=(a,b)=>a.toArray().forEach((v,i)=>near(v,b.toArray()[i]));
function mesh(rot=[0,0,0]){
 const m=new T.Mesh(new T.BoxGeometry(20,10,4));m.position.set(50,60,10);m.rotation.set(...rot);m.userData.obj={geo:m.geometry,inst:[m]};m.updateMatrixWorld(true);return m;
}
const bytes=g=>Buffer.from(g.attributes.position.array.buffer).toString('hex')+Buffer.from(g.index.array.buffer).toString('hex');
function edgesClosed(g){
 const p=g.attributes.position,ix=g.index.array,edges=new Map(),key=i=>[p.getX(i),p.getY(i),p.getZ(i)].map(x=>Math.round(x*1e5)).join(',');
 for(let i=0;i<ix.length;i+=3)for(const [a,b] of [[0,1],[1,2],[2,0]]){const k=[key(ix[i+a]),key(ix[i+b])].sort().join('|');edges.set(k,(edges.get(k)||0)+1);}
 return [...edges.values()].every(n=>n===2);
}
for(const mode of ['local','world'])for(const axis of ['x','y','z'])for(const side of [-1,1])test(mode+' '+axis+' '+side+' anchored face',()=>{
 const m=mesh([0,0,Math.PI/2]),C=captureCage(m,T,mode),original=bytes(m.geometry),P=planCage(C,axis,side,3,false);
 const point=P.anchor.clone().applyMatrix4(C.world0.clone().invert()).applyMatrix4(P.matrix);
 vec(point,P.anchor);for(const a of ['x','y','z'])near(P.size[a],C.size[a]+(a===axis?3:0));
 const H=handleDescriptor(C,axis,side),target=H.point.clone().applyMatrix4(C.world0.clone().invert()).applyMatrix4(P.matrix);
 vec(target,H.point.clone().addScaledVector(H.direction,3));
 previewCage(C,P);vec(new T.Box3().setFromObject(m,true).getSize(new T.Vector3()),mode==='world'?P.size:new T.Vector3(P.size.y,P.size.x,P.size.z));
 restoreCage(C);const R=prepareCageCommit(C,P,{allowBake:true});applyCageCommit(C,R);
 vec(captureCage(m,T,mode).size,P.size);assert.equal(bytes(C.geometry),original);assert.equal(edgesClosed(m.geometry),true);
});
test('all axes uniform from opposite face center',()=>{const m=mesh([0.2,0.3,0.4]),C=captureCage(m,T,'local'),P=planCage(C,'x',1,10,true);vec(P.size,C.size.clone().multiplyScalar(1.5));vec(P.anchor.clone().applyMatrix4(C.world0.clone().invert()).applyMatrix4(P.matrix),P.anchor);});
test('rotate 37 degrees, world anisotropic bake preserves original and exact extent',()=>{
 const m=mesh([0.2,0.4,0.65]),C=captureCage(m,T,'world'),orig=bytes(C.geometry),P=planCage(C,'y',-1,5,false);
 assert.throws(()=>prepareCageCommit(C,P,{allowBake:false}),/cópias/);
 const R=prepareCageCommit(C,P,{allowBake:true});assert.equal(R.baked,true);assert.notEqual(R.geometry,C.geometry);
 applyCageCommit(C,R);vec(captureCage(m,T,'world').size,P.size);assert.equal(bytes(C.geometry),orig);assert.deepEqual([...R.geometry.index.array],[...C.geometry.index.array]);assert.equal(edgesClosed(R.geometry),true);
});
test('no gesture, zero/negative dimensions, infinite rejected; cancel restores',()=>{
 const m=mesh(),C=captureCage(m,T),P=planCage(C,'x',1,0);assert.equal(P.changed,false);
 for(const d of [-20,-21,Infinity,NaN,100001])assert.throws(()=>planCage(C,'x',1,d));
 previewCage(C,planCage(C,'x',1,5));restoreCage(C);vec(m.position,C.position0);vec(m.scale,C.scale0);assert.equal(m.matrixAutoUpdate,true);assert.equal(m.geometry,C.geometry);
});
test('assembly is held; sibling unchanged',()=>{
 const m=mesh(),other=mesh();const before=other.matrixWorld.clone();m.userData.obj.assembly={group:'fixture'};
 assert.throws(()=>captureCage(m,T),/Montagem/);delete m.userData.obj.assembly;
 const C=captureCage(m,T),P=planCage(C,'z',-1,2);applyCageCommit(C,prepareCageCommit(C,P));
 assert.deepEqual(other.matrixWorld.elements,before.elements);
});
test('six visible handles, independent screen scaling, cage lines',()=>{
 const m=mesh(),C=captureCage(m,T),g=cageGroup(C),cam=new T.PerspectiveCamera(40,1,.1,1000);cam.position.set(10,20,100);resizeCageHandles(g,cam,720);const a=g.children.filter(h=>h.userData.alca);assert.equal(a.length,6);assert.equal(g.children.length,7);assert.equal(new Set(a.map(h=>h.userData.alca.eixo+h.userData.alca.side)).size,6);
 const s=a[0].scale.x;cam.position.z=300;resizeCageHandles(g,cam,720);assert.ok(a[0].scale.x>s);disposeCage(g);
});
