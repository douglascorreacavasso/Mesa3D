import test from 'node:test';
import assert from 'node:assert/strict';
import {measureDistance,measureAngle,measureCircle,snapPoint,snapIncrement,alignBounds,distributeBounds,reviewPlacement} from './precision-tools-core.mjs';
const close=(a,b,t=1e-9)=>assert.ok(Math.abs(a-b)<=t,[a,b,t].join(' vs '));
const vector=(a,b)=>a.forEach((n,i)=>close(n,b[i]));
const fixture=[{id:'a',min:[1,2,0],max:[3,5,3]},{id:'b',min:[5,7,0],max:[8,9,3]},{id:'c',min:[13,12,0],max:[15,14,3]}];
const mesh={vertices:[[0,0,0],[4,0,0],[0,4,0]],edges:[[0,1],[1,2],[2,0]],faces:[[0,1,2]]};
test('signed measurement in explicit millimetres',()=>{
 const r=measureDistance([1,2,3],[4,-2,3]);assert.equal(r.unit,'mm');assert.deepEqual(r.delta,[3,-4,0]);assert.equal(r.distance,5);
});
test('angles 0 / 90 / 180 in world plane; zero vectors refused',()=>{
 close(measureAngle([1,0,0],[0,0,0],[0,2,0]).degrees,90);
 close(measureAngle([1,0,0],[0,0,0],[-1,0,0]).degrees,180);
 close(measureAngle([1,0,0],[0,0,0],[2,0,0]).degrees,0);
 assert.throws(()=>measureAngle([0,0,0],[0,0,0],[2,0,0]));
});
test('circle exact radius, diameter, centre and planar residual',()=>{
 const r=measureCircle([[7,2,0],[5,4,0],[3,2,0],[5,0,0]]);
 vector(r.center,[5,2,0]);close(r.diameter,4);close(r.radius,2);assert.equal(r.consistent,true);close(r.radialResidual,0);
});
test('circle arbitrary world plane',()=>{
 const r=measureCircle([[7,4,3],[7,2,5],[7,0,3],[7,2,1]]);
 vector(r.center,[7,2,3]);close(r.diameter,4);assert.equal(r.consistent,true);close(Math.abs(r.normal[0]),1);
});
test('circle diagnostics reject non-circular fourth point and non-planar samples',()=>{
 const radial=measureCircle([[1,0,0],[0,1,0],[-1,0,0],[0,-1.4,0]],.01);
 assert.equal(radial.consistent,false);close(radial.radialResidual,.4);
 const plane=measureCircle([[1,0,0],[0,1,0],[-1,0,0],[0,-1,.05]],.01);
 assert.equal(plane.consistent,false);close(plane.planarResidual,.05);
});
test('circle rejects coincident and collinear samples',()=>{
 assert.throws(()=>measureCircle([[1,0,0],[1,0,0],[3,0,0]]));
 assert.throws(()=>measureCircle([[1,0,0],[2,0,0],[3,0,0]]));
 assert.throws(()=>measureCircle([[1,0,0],[2,0,0]]));
});
test('vertex snap and radius rejection',()=>{
 const r=snapPoint({...mesh,query:[.03,.04,0],mode:'vertex',threshold:.06});
 assert.equal(r.selected,true);assert.deepEqual(r.point,[0,0,0]);close(r.distance,.05);
 assert.equal(snapPoint({...mesh,query:[.03,.04,0],mode:'vertex',threshold:.04}).selected,false);
});
test('edge projection, endpoint clamping and midpoint',()=>{
 const r=snapPoint({...mesh,query:[2,.1,0],mode:'edge',threshold:.11});vector(r.point,[2,0,0]);
 vector(snapPoint({...mesh,query:[4.05,0,0],mode:'edge',threshold:.1}).point,[4,0,0]);
 vector(snapPoint({...mesh,query:[2,.2,0],mode:'midpoint',threshold:.21}).point,[2,0,0]);
});
test('face projected point and nearest boundary outside triangle',()=>{
 vector(snapPoint({...mesh,query:[1,1,.1],mode:'face',threshold:.2}).point,[1,1,0]);
 vector(snapPoint({...mesh,query:[2.1,2.1,.1],mode:'face',threshold:.3}).point,[2,2,0]);
});
test('degenerate face skipped, invalid topology rejected',()=>{
 const vertices=[[0,0,0],[1,0,0],[2,0,0]];
 assert.equal(snapPoint({query:[1,0,0],vertices,faces:[[0,1,2]],mode:'face'}).selected,false);
 assert.throws(()=>snapPoint({...mesh,query:[0,0,0],edges:[[0,4]],mode:'edge'}));
 assert.throws(()=>snapPoint({...mesh,query:[0,0,NaN],mode:'vertex'}));
 assert.throws(()=>snapPoint({...mesh,query:[0,0,0],threshold:-1,mode:'vertex'}));
});
test('snap ties stable and exact source immutability',()=>{
 const vertices=[[-1,0,0],[1,0,0]],saved=JSON.stringify(vertices);
 const r=snapPoint({vertices,query:[0,0,0],mode:'vertex',threshold:1});
 assert.equal(r.index,0);assert.equal(JSON.stringify(vertices),saved);
});
test('increment snap 0.1 / 0.01mm and symmetric ties',()=>{
 close(snapIncrement(1.24,.1),1.2);close(snapIncrement(1.245,.01),1.25);
 close(snapIncrement(-1.245,.01),-1.25);close(snapIncrement(10.18,.1,10),10.2);
 assert.throws(()=>snapIncrement(1,0));
});
test('align bounds to chosen fixed anchor min / centre / max',()=>{
 const saved=JSON.stringify(fixture);
 for(const [which,dx] of [['min',4],['center',4.5],['max',5]]){
  const r=alignBounds(fixture,{axis:'x',which,anchorId:'b'});
  vector(r.translations.find(x=>x.id==='a').delta,[dx,0,0]);
  vector(r.translations.find(x=>x.id==='b').delta,[0,0,0]);
 }
 assert.equal(JSON.stringify(fixture),saved);
});
test('align rejects ambiguous anchor, ids and axes',()=>{
 assert.throws(()=>alignBounds(fixture,{axis:'z',which:'min',anchorId:'missing'}));
 assert.throws(()=>alignBounds([...fixture,fixture[0]],{axis:'x',which:'min',anchorId:'a'}));
 assert.throws(()=>alignBounds(fixture,{axis:'xy',which:'min',anchorId:'a'}));
});
test('equal clearances with fixed outer span, different sizes',()=>{
 const r=distributeBounds(fixture,{axis:'x'});close(r.gap,3.5);
 const moved=reviewPlacement(fixture,r.translations,[20,20,20]).boxes;
 close(moved[0].min[0],1);close(moved[2].max[0],15);
 close(moved[1].min[0]-moved[0].max[0],3.5);close(moved[2].min[0]-moved[1].max[0],3.5);
});
test('explicit equal gap anchors first and checks bed separately',()=>{
 const r=distributeBounds(fixture,{axis:'x',gap:10});
 assert.equal(r.anchorId,'a');assert.deepEqual(r.translations[0].delta,[0,0,0]);
 const check=reviewPlacement(fixture,r.translations,[20,20,20]);assert.ok(check.outside.includes('c'));assert.equal(check.canReview,false);
});
test('insufficient outer span and fewer than 3 rejects',()=>{
 const boxes=[{id:'a',min:[0,0,0],max:[4,4,4]},{id:'b',min:[1,1,0],max:[5,5,4]},{id:'c',min:[2,2,0],max:[6,6,4]}];
 assert.throws(()=>distributeBounds(boxes,{axis:'x'}));assert.throws(()=>distributeBounds(fixture.slice(0,2),{axis:'x'}));
});
test('AABB overlap screening versus separated or touching boxes, no physical claim',()=>{
 const xs=[{id:'a',min:[0,0,0],max:[2,2,2]},{id:'b',min:[2,0,0],max:[4,2,2]}];
 assert.equal(reviewPlacement(xs,[],[10,10,10]).canReview,true);
 const near=reviewPlacement(xs,[],[10,10,10],{clearance:.1});assert.deepEqual(near.possibleInterference,[['a','b']]);assert.equal(near.notPhysicalCertification,true);
 const overlap=reviewPlacement(xs,[{id:'b',delta:[-.1,0,0]}],[10,10,10]);assert.deepEqual(overlap.possibleInterference,[['a','b']]);
});
test('world-only validation, foreign or duplicate transforms rejected',()=>{
 assert.throws(()=>reviewPlacement(fixture,[{id:'unknown',delta:[0,0,0]}],[20,20,20]));
 assert.throws(()=>reviewPlacement(fixture,[{id:'a',delta:[0,0,0]},{id:'a',delta:[1,0,0]}],[20,20,20]));
 assert.throws(()=>reviewPlacement(fixture,[],[20,0,20]));
 assert.throws(()=>measureDistance([0,0,0],[Infinity,0,0]));
});
