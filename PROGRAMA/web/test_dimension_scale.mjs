import assert from 'node:assert/strict';
import test from 'node:test';
import * as THREE from 'three';
import * as MA from './malha.js';
import {readDimensionState,planDimensionEdit,applyDimensionPlan,scaleByFactor,binaryStlBounds,verifiedDimensionStl} from './dimension-scale.mjs';
const close=(a,b,tol=1e-6)=>assert.ok(Math.abs(a-b)<=tol,`${a} != ${b}`);
const vecClose=(a,b,tol=1e-6)=>a.forEach((x,i)=>close(x,b[i],tol));
const boxFor=m=>new THREE.Box3().setFromObject(m,true);
const state=m=>readDimensionState(m,THREE,boxFor);
const settle=m=>{m.updateMatrixWorld(true);m.position.z-=boxFor(m).min.z;m.updateMatrixWorld(true);};
function make(dims=[14,8.6,6],rotation=[0,0,0],scale=[1,1,1]){
 const g=new THREE.BoxGeometry(...dims),m=new THREE.Mesh(g);
 m.position.set(120,100,0);m.rotation.set(...rotation);m.scale.fromArray(scale);settle(m);
 return m;
}
function edit(m,key,v,locked=true,snap=[]){
 const plan=planDimensionEdit(state(m),key,v,locked);
 return applyDimensionPlan(m,plan,{readState:state,settle,saveUndo:()=>snap.push(state(m))});
}
function exportModel(m){
 return verifiedDimensionStl(m,{readState:state,trianglesWorld:MA.triangulosNoMundo,stlBinary:MA.stlBinario});
}

test('unrotated fixture 14 x 8.6 x 6 -> 7 x 4.3 x 3 mm',()=>{
 const m=make(),before=state(m),snap=[],bytes=[...m.geometry.attributes.position.array];
 const r=edit(m,'tz','3',true,snap);
 vecClose(r.state.worldMm,[7,4.3,3],1e-6);vecClose(m.scale.toArray(),[.5,.5,.5]);
 assert.deepEqual(snap,[before]);assert.deepEqual([...m.geometry.attributes.position.array],bytes);
});

test('90-degree rotated fixture: local Z differs, world height reaches 3 mm',()=>{
 const m=make([14,6,8.6],[Math.PI/2,0,0]),before=state(m);
 close(before.localMm[2],8.6,1e-6);close(before.worldMm[2],6,1e-6);
 // Existing PR44 local-axis edit would compute target / local Z instead:
 close(before.worldMm[2]*(3/before.localMm[2]),2.093023,1e-5);
 const r=edit(m,'tz','3');vecClose(r.state.worldMm,[7,4.3,3],1e-6);
 close(r.state.localMm[2],4.3,1e-6);
 const stl=exportModel(m);vecClose(stl.actualMm,[7,4.3,3],.0001);assert.equal(stl.triangles,12);
 assert.equal(stl.unitAssumption,'mm');
 const geo=MA.lerSTL(stl.buffer);geo.computeBoundingBox();
 vecClose(geo.boundingBox.getSize(new THREE.Vector3()).toArray(),[7,4.3,3],.0001);
});

test('oblique orientation retains current world ratios',()=>{
 const m=make([14,8.6,6],[.7,.3,.2]),before=state(m),f=3/before.worldMm[2];
 edit(m,'tz','3,0');
 vecClose(state(m).worldMm,before.worldMm.map(x=>x*f),1e-6);
 close(state(m).worldMm[2],3);vecClose(state(m).quaternion,before.quaternion);
 close(exportModel(m).actualMm[2],3,.001);
});

test('lock preserves existing anisotropy rather than overwriting proportions',()=>{
 const m=make([12,8,6],[.2,.3,.4],[1.4,.9,1.1]),b=state(m),factor=3/b.worldMm[2];
 edit(m,'tz',3,true);vecClose(state(m).scale,b.scale.map(x=>x*factor));
 vecClose(state(m).worldMm,b.worldMm.map(x=>x*factor));
});

test('explicit free mode changes only requested local axis',()=>{
 const m=make([14,6,8.6],[Math.PI/2,0,0]),b=state(m);
 const r=edit(m,'tz','3',false);
 vecClose(r.state.localMm,[b.localMm[0],b.localMm[1],3]);
 close(r.state.worldMm[2],b.worldMm[2],1e-6);
 close(r.state.scale[0],1);close(r.state.scale[1],1);
});

test('percentage field locked and free; gizmo scale vectors',()=>{
 const s=[2,3,4];
 assert.deepEqual(scaleByFactor(s,'z',.5,true),[1,1.5,2]);
 assert.deepEqual(scaleByFactor(s,'z',.5,false),[2,3,2]);
 assert.deepEqual(scaleByFactor(s,'todos',.5,false),[1,1.5,2]);
 const m=make();edit(m,'ey','50',true);vecClose(state(m).scale,[.5,.5,.5]);
 edit(m,'ex','75',false);vecClose(state(m).scale,[.75,.5,.5]);
});

test('zero, NaN, infinity, empty, malformed and unsupported target rejected atomically',()=>{
 const m=make(),b=state(m),snap=[];
 for(const value of ['0','-3','NaN','Infinity','','1.2.3','1e3','1000001','0.000000001']){
   assert.throws(()=>edit(m,'tz',value,true,snap));assert.deepEqual(state(m),b);assert.equal(snap.length,0);
 }
 assert.throws(()=>scaleByFactor([1,1,1],'z',Infinity));assert.throws(()=>scaleByFactor([1,1,1],'z',0));
});

test('invalid and zero reference dimension rejected',()=>{
 const m=make(),b=state(m);
 assert.throws(()=>planDimensionEdit({...b,worldMm:[14,8.6,0]},'tz',3,true));
 assert.throws(()=>planDimensionEdit({...b,scale:[1,0,1]},'tz',3,true));
 assert.throws(()=>planDimensionEdit(b,'tx',3,'locked'));
});

test('invalid stale plan cannot edit newly transformed piece',()=>{
 const m=make(),snap=[],p=planDimensionEdit(state(m),'tz',3,true);
 m.position.x+=1;m.updateMatrixWorld(true);
 const b=state(m);
 assert.throws(()=>applyDimensionPlan(m,p,{readState:state,settle,saveUndo:()=>snap.push(1)}));
 assert.deepEqual(state(m),b);assert.equal(snap.length,0);
});

test('failed post-transform validation rolls back before undo',()=>{
 const m=make(),b=state(m),snap=[],p=planDimensionEdit(b,'tz',3,true);
 assert.throws(()=>applyDimensionPlan(m,p,{readState:state,settle:x=>{settle(x);x.scale.z*=.8;},saveUndo:()=>snap.push(1)}));
 assert.deepEqual(state(m),b);assert.equal(snap.length,0);
 assert.throws(()=>applyDimensionPlan(m,p,{readState:state,settle:x=>{x.position.z+=10;throw Error('simulated failure')},saveUndo:()=>snap.push(1)}));
 assert.deepEqual(state(m),b);assert.equal(snap.length,0);
});

test('one undo uses pre-edit transform and no-op does not create history',()=>{
 const m=make([14,8.6,6]),snap=[],before=state(m);
 edit(m,'tz',3,true,snap);assert.equal(snap.length,1);assert.deepEqual(snap[0],before);
 m.scale.fromArray(snap[0].scale);m.position.fromArray(snap[0].position);m.quaternion.fromArray(snap[0].quaternion);m.updateMatrixWorld(true);
 assert.deepEqual(state(m),before);
 const r=edit(m,'tz',before.worldMm[2],true,snap);
 assert.equal(r.changed,false);assert.equal(snap.length,1);
});

test('source geometry and shared instance are untouched',()=>{
 const m=make(),other=new THREE.Mesh(m.geometry),before=state(other),vertices=[...m.geometry.attributes.position.array],indices=[...m.geometry.index.array];
 edit(m,'tz',3);
 assert.deepEqual([...m.geometry.attributes.position.array],vertices);
 assert.deepEqual([...m.geometry.index.array],indices);
 assert.deepEqual(state(other),before);
});

test('mirrored original stays mirrored with positive factor and STL verified',()=>{
 const m=make([14,8.6,6],[0,0,0],[-1,1,1]);edit(m,'tz','3',true);
 vecClose(state(m).scale,[-.5,.5,.5]);vecClose(exportModel(m).actualMm,[7,4.3,3],.001);
});

test('binary STL checks bad triangle count and NaN',()=>{
 const m=make(),r=exportModel(m);
 const bad1=r.buffer.slice(0);new DataView(bad1).setUint32(80,13,true);
 assert.throws(()=>binaryStlBounds(bad1));
 const bad2=r.buffer.slice(0);new DataView(bad2).setFloat32(96,NaN,true);
 assert.throws(()=>binaryStlBounds(bad2));
 assert.throws(()=>verifiedDimensionStl(m,{readState:state,trianglesWorld:MA.triangulosNoMundo,stlBinary:t=>{
   const b=MA.stlBinario(t),v=new DataView(b);v.setFloat32(96,500,true);return b;
 }}));
});

test('world coordinates too large to preserve float32 dimensions refused',()=>{
 const m=make([14,8.6,6]);edit(m,'tz',3);
 m.position.x=1e9;m.updateMatrixWorld(true);
 assert.throws(()=>exportModel(m));
});

test('1,000 deterministic distinct scale/orientation fixtures preserve world ratios and export height',()=>{
 let x=123456789;const rnd=()=>{x=(1664525*x+1013904223)>>>0;return x/4294967296;};
 for(let i=0;i<1000;i++){
  const m=make([5+rnd()*100,4+rnd()*80,2+rnd()*60],[rnd(),rnd(),rnd()]),before=state(m),z=1+rnd()*27;
  const r=edit(m,'tz',z),f=z/before.worldMm[2];vecClose(r.state.worldMm,before.worldMm.map(d=>d*f),1e-6);
  close(exportModel(m).actualMm[2],z,.001);
 }
});
