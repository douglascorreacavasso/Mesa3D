import test from 'node:test';
import assert from 'node:assert/strict';
import {screenAssemblyPath,screenAssemblyGroups,screenAssemblySequences} from './connector-collision.mjs';
import {generateConnectors} from './connectors-core.mjs';
function cube(x,y,z,w=2,h=2,d=2){
 const p=[[x,y,z],[x+w,y,z],[x+w,y+h,z],[x,y+h,z],[x,y,z+d],[x+w,y,z+d],[x+w,y+h,z+d],[x,y+h,z+d]];
 return new Float64Array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]].flatMap(t=>t.flatMap(i=>p[i])));
}
const path=(a,b,opts={})=>({type:'round',center:[0,0,0],depth:2,gap:.25,baixo:a,cima:b,...opts});
for(const x of [5,10,-10])test('separated '+x,()=>{const r=screenAssemblyPath(path(cube(0,0,0),cube(x,0,0)));assert.ok(r.complete);assert.equal(r.clear,r.requested);assert.equal(r.firstCrossing,null);});
test('final touching faces',()=>{const r=screenAssemblyPath(path(cube(0,0,-2),cube(0,0,0)));assert.equal(r.frames.at(-1).status,'contact');assert.equal(r.firstCrossing,null);});
test('crossing surfaces',()=>{const r=screenAssemblyPath(path(cube(0,0,0),cube(.6,.7,-2)));assert.ok(r.firstCrossing!==null);});
test('coplanar separated triangles with overlapping boxes',()=>{const r=screenAssemblyPath(path([0,0,0,2,0,0,0,2,0],[2,2,0,2,.5,0,.5,2,0]));assert.equal(r.frames.at(-1).status,'indeterminate');});
test('coplanar overlapping triangles',()=>{const r=screenAssemblyPath(path([0,0,0,2,0,0,0,2,0],[.2,.2,0,1,.2,0,.2,1,0]));assert.equal(r.frames.at(-1).status,'contact');});
test('budget is explicitly incomplete',()=>{const r=screenAssemblyPath(path(cube(0,0,0),cube(0,0,0)),{budget:1});assert.equal(r.complete,false);assert.ok(r.frames.length<r.requested);assert.equal(r.checks,1);});
for(const opts of [{samples:1},{samples:202},{tolerance:0},{budget:0}])test('invalid options '+JSON.stringify(opts),()=>assert.throws(()=>screenAssemblyPath(path(cube(0,0,0),cube(0,0,0)),opts)));
test('invalid mesh',()=>assert.throws(()=>screenAssemblyPath(path([],cube(0,0,0)))));
test('bayonet transition sampled',()=>{const r=screenAssemblyPath(path(cube(0,0,0),cube(50,50,50),{type:'bayonet',bayonet:{turnDegrees:90}}),{samples:4});assert.ok(r.frames.some(f=>f.progress===.7));});
for(const type of ['round','square','hex','taper','snap_release','snap_retained','snap_oneway','dovetail_slide','t_slot_slide','thread','bayonet'])test('generated '+type,()=>{
 const result=generateConnectors(cube(-20,-20,-20,40,40,20),cube(-20,-20,0,40,40,20),0,{type,radius:5,depth:8,gap:.15,interference:.08});
 const before=Array.from(result.baixo),r=screenAssemblyPath(result,{samples:5,budget:2000000});
 if(type==='thread'){assert.ok(r.frames.length>0);assert.equal(r.complete,r.frames.length===r.requested);if(!r.complete)assert.equal(r.checks,2000000);}
 else {assert.ok(r.complete);assert.equal(r.frames.length,type==='bayonet'?6:5);}
 assert.deepEqual(Array.from(result.baixo),before);
 assert.ok(r.frames.every(f=>['crossing','contact','no-surface-hit','containment','indeterminate'].includes(f.status)));
 if(['round','square','hex','taper'].includes(type))assert.equal(r.firstCrossing,null);
});

test('contained moving body',()=>{const r=screenAssemblyPath(path(cube(2,2,2),cube(0,0,0,8,8,8)),{samples:2});assert.equal(r.frames.at(-1).status,'containment');assert.ok(r.firstContainment!==null);});
test('contained fixed body',()=>{const r=screenAssemblyPath(path(cube(0,0,0,8,8,8),cube(2,2,2)),{samples:2});assert.equal(r.frames.at(-1).status,'containment');});
test('multiple separate shells, second contained',()=>{const a=new Float64Array([...cube(30,30,30),...cube(2,2,2)]),r=screenAssemblyPath(path(a,cube(0,0,0,8,8,8)),{samples:2});assert.equal(r.frames.at(-1).status,'containment');});
test('hollow shell void not material',()=>{const inner=cube(1,1,1,6,6,6),reversed=[];for(let i=0;i<inner.length;i+=9)reversed.push(...inner.slice(i,i+3),...inner.slice(i+6,i+9),...inner.slice(i+3,i+6));const r=screenAssemblyPath(path(cube(2,2,2),new Float64Array([...cube(0,0,0,8,8,8),...reversed])),{samples:2});assert.equal(r.frames.at(-1).status,'no-surface-hit');});
test('open mesh not eligible for containment',()=>{const r=screenAssemblyPath(path([2,2,2,3,2,2,2,3,2],cube(0,0,0,8,8,8)),{samples:2});assert.equal(r.frames.at(-1).status,'indeterminate');});
test('containment under rotating trajectory',()=>{const r=screenAssemblyPath(path(cube(2,2,2),cube(-10,-10,-10,30,30,30),{type:'bayonet',bayonet:{turnDegrees:90}}),{samples:5});assert.equal(r.contained,r.requested);});

const member=(id,mesh)=>({id,mesh});
test('group five pieces detects non-selected obstruction',()=>{
 const moving=[member('A',cube(0,0,-2)),member('B',cube(10,0,0))],fixed=[member('C',cube(0,0,0)),member('D',cube(10.6,.7,-2)),member('E',cube(50,50,50))];
 const q=screenAssemblyGroups(path(moving[0].mesh,fixed[0].mesh),moving,fixed,{samples:9});
 assert.equal(q.requested,6);assert.ok(q.complete);assert.ok(q.findings.some(p=>p.moving==='B'&&p.fixed==='D'&&p.type==='crossing'));
 assert.ok(q.pairs.every(p=>['A','B'].includes(p.moving)&&['C','D','E'].includes(p.fixed)));
});
test('group does not compare overlapping members on same side',()=>{
 const a=member('A',cube(0,0,0)),b=member('B',cube(.6,.7,0)),c=member('C',cube(50,0,0));
 const q=screenAssemblyGroups(path(a.mesh,c.mesh),[a,b],[c],{samples:5});
 assert.ok(q.complete);assert.equal(q.findings.length,0);assert.equal(q.pairs.length,2);
});
test('group containment of nonselected part',()=>{
 const a=member('A',cube(0,0,0)),b=member('B',cube(22,22,22)),c=member('C',cube(20,20,20,8,8,8));
 const q=screenAssemblyGroups(path(a.mesh,c.mesh),[a,b],[c],{samples:2});
 assert.ok(q.findings.some(p=>p.moving==='B'&&p.type==='containment'&&p.progress===1));
});
test('group rotation applies common pivot to attachments',()=>{
 const a=member('A',cube(0,0,-2)),b=member('B',cube(10,0,0)),c=member('C',cube(0,0,0)),d=member('D',cube(-1.2,10.6,-5));
 const opts=path(a.mesh,c.mesh,{type:'bayonet',bayonet:{turnDegrees:90}});
 const q=screenAssemblyGroups(opts,[a,b],[c,d],{samples:11});
 assert.ok(q.findings.some(p=>p.moving==='B'&&p.fixed==='D'));
 assert.equal(q.pairs[0].frames.length,11);
});
test('group one pair matches previous engine',()=>{
 const a=member('A',cube(0,0,0)),b=member('B',cube(.6,.7,-2)),r=path(a.mesh,b.mesh),opts={samples:9,budget:600000};
 assert.deepEqual(screenAssemblyGroups(r,[a],[b],opts).pairs[0].frames,screenAssemblyPath(r,opts).frames);
});
test('group budget global and skipped explicitly',()=>{
 const a=member('A',cube(0,0,0)),b=member('B',cube(1,0,0)),c=member('C',cube(3,0,0));
 const q=screenAssemblyGroups(path(a.mesh,c.mesh),[a,b],[c],{budget:1});
 assert.equal(q.complete,false);assert.ok(q.checks<=1);assert.ok(q.pairs.some(p=>p.skipped));
});
test('group input buffers unchanged',()=>{
 const a=member('A',cube(0,0,0)),b=member('B',cube(5,0,0)),before=Array.from(a.mesh);
 screenAssemblyGroups(path(a.mesh,b.mesh),[a],[b],{samples:4});assert.deepEqual(Array.from(a.mesh),before);
});
for(const [name,left,right] of [['duplicate',[member('A',cube(0,0,0))],[member('A',cube(2,0,0))]],['empty',[],[member('B',cube(2,0,0))]],['bad mesh',[member('A',[])],[member('B',cube(2,0,0))]],['too many pairs',Array.from({length:9},(_,i)=>member('A'+i,cube(0,0,0))),Array.from({length:8},(_,i)=>member('B'+i,cube(0,0,0)))]])test('group rejects '+name,()=>assert.throws(()=>screenAssemblyGroups(path(cube(0,0,0),cube(0,0,0)),left,right)));

import {makeLinkTrajectory,assemblyReport,planAssemblySequence} from './assembly-core.mjs';
const seqMatrix=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
function seqRows(obstacle=false){
 const a={id:'A',mesh:cube(0,0,0)},b={id:'B',mesh:cube(0,0,-2)},c={id:'C',mesh:cube(.6,.7,obstacle?-5:20)};
 const rows=[a,b,c].map(p=>({...p,name:p.id,copies:1,assembly:{version:1,group:'G',part:p.id,matrix:seqMatrix.slice(),links:[]}}));
 function add(x,y,j,axes=[[1,0,0],[0,1,0],[0,0,1]]){
  const t={type:'round',center:[0,0,0],motionAxes:axes,depth:2,gap:.25,radius:1,wall:1.6};
  for(const [p,side] of [[x,'male'],[y,'female']])rows.find(r=>r.id===p).assembly.links.push({id:j,side,type:'round',anchor:[0,0,0],radius:3,trajectory:makeLinkTrajectory(t,t,j,seqMatrix)});
 }
 add('B','A','J1');add('C','A','J2',[[0,0,-1],[0,1,0],[1,0,0]]);
 return rows;
}
const evaluate=(rows,orders,options={})=>screenAssemblySequences(rows,orders.map(order=>({order})),{samples:15,...options});
test('sequence geometry alternative detects installed obstacle',()=>{
 const q=evaluate(seqRows(true),[['A','C','B'],['A','B','C']]);
 assert.equal(q.reports[0].steps[2].status,'interference');
 assert.ok(q.reports[0].steps[2].pairs.some(p=>p.other==='C'&&p.firstCrossing!==null));
 assert.equal(q.reports[1].steps[1].status,'sampled-clear');
 assert.deepEqual(q.ranking,[1,0]);
});
test('sequence geometry clear male insertion',()=>{const q=evaluate(seqRows(),[['A','B','C']]);assert.equal(q.reports[0].steps[1].status,'sampled-clear');});
test('sequence geometry female movement inverse relative pose',()=>{const q=evaluate(seqRows(),[['B','A','C']]);assert.equal(q.reports[0].steps[1].side,'female');assert.equal(q.reports[0].steps[1].status,'sampled-clear');});
test('sequence geometry legacy is inconclusive',()=>{const rows=seqRows();delete rows[0].assembly.links[0].trajectory;const q=evaluate(rows,[['A','B','C']]);assert.equal(q.reports[0].steps[1].reason,'missing-trajectory');});
test('sequence geometry scale or copies inconclusive',()=>{const rows=seqRows();rows[1].eligible=false;const q=evaluate(rows,[['A','B','C']]);assert.equal(q.reports[0].steps[1].reason,'copies-or-scale');});
test('sequence geometry budget shared',()=>{const q=evaluate(seqRows(),[['A','B','C'],['A','C','B']],{budget:1});assert.ok(q.checks<=1);assert.ok(q.reports[0].steps.slice(1).every(s=>s.status==='inconclusive'));assert.ok(!q.geometricValidated);});
test('sequence geometry multiple different joints rejected',()=>{const rows=seqRows(),l=rows[0].assembly.links[0],m=rows[1].assembly.links[0];for(const [p,x] of [[rows[0],l],[rows[1],m]])p.assembly.links.push({...x,id:'J3',trajectory:{...x.trajectory,joint:'J3'}});const q=evaluate(rows,[['A','B','C']]);assert.equal(q.reports[0].steps[1].reason,'multiple-motions');});
test('sequence geometry multiple pins same joint supported',()=>{const rows=seqRows();for(const p of rows.slice(0,2)){const x=p.assembly.links[0];p.assembly.links.push({...x,id:'J3',trajectory:{...x.trajectory,pinRadius:.8}});}const q=evaluate(rows,[['A','B','C']]);assert.equal(q.reports[0].steps[1].status,'sampled-clear');});
test('sequence geometry planner output compatible',()=>{const rows=seqRows(),p=planAssemblySequence(assemblyReport(rows)[0],{base:'A'}),q=screenAssemblySequences(rows,p.alternatives,{samples:3});assert.equal(q.reports.length,p.alternatives.length);assert.ok(q.checks<=2000000);});
test('sequence geometry no mutation',()=>{const rows=seqRows(),before=JSON.stringify(rows);evaluate(rows,[['A','B','C']]);assert.equal(JSON.stringify(rows),before);});
test('sequence geometry invalid order',()=>assert.throws(()=>evaluate(seqRows(),[['A','A','C']])));

for(const type of ['round','square','hex','taper'])test('sequence actual generated inclined pair '+type,()=>{
 const g=generateConnectors(cube(-20,-20,-20,40,40,20),cube(-20,-20,0,40,40,20),0,{type,radius:3,depth:5,gap:.25});
 const nominal={...g,motionAxes:[[1,0,0],[0,1,0],[0,0,1]]},q=makeLinkTrajectory(nominal,g,'REAL',seqMatrix);
 const c=Math.SQRT1_2,m=[c,0,-c,0,0,1,0,0,c,0,c,0,14,-8,25,1];
 const rows=[['A','male',g.baixo],['B','female',g.cima]].map(([p,side,mesh])=>({name:p,mesh,copies:1,assembly:{version:1,group:'G',part:p,matrix:m.slice(),links:[{id:'REAL',side,type,anchor:g.center.slice(),radius:10,trajectory:q}]}}));
 const result=evaluate(rows,[['A','B'],['B','A']],{samples:5});
 for(const a of result.reports){assert.equal(a.steps[1].status,'sampled-clear');assert.ok(a.steps[1].pairs[0].complete);}
});

import {dispatchCollision,startCollisionTask} from './connector-collision-worker.mjs';
test('worker dispatch path equivalent and progress',()=>{const r=path(cube(0,0,0),cube(5,0,0)),events=[],opts={samples:5};assert.deepEqual(dispatchCollision('path',[r],opts,p=>events.push(p)),screenAssemblyPath(r,opts));assert.equal(events[0].done,0);assert.equal(events.at(-1).done,5);assert.equal(events.at(-1).unit,'positions');});
test('worker group progress counts processed pairs',()=>{const a=member('A',cube(0,0,0)),b=member('B',cube(5,0,0)),c=member('C',cube(10,0,0)),events=[];dispatchCollision('groups',[path(a.mesh,b.mesh),[a],[b,c]],{samples:3},p=>events.push(p));assert.deepEqual(events.map(p=>p.done),[0,1,2]);});
test('worker sequence progress counts processed steps',()=>{const rows=seqRows(),events=[],orders=[{order:['A','B','C']},{order:['A','C','B']}];dispatchCollision('sequences',[rows,orders],{samples:3},p=>events.push(p));assert.deepEqual(events.map(p=>p.done),[0,1,2,3,4,5,6]);assert.equal(events.at(-1).unit,'steps');});
test('worker dispatch rejects unknown task',()=>assert.throws(()=>dispatchCollision('invalid',[])));
test('worker path incomplete reports actual progress',()=>{const events=[],q=dispatchCollision('path',[path(cube(0,0,0),cube(0,0,0))],{budget:1},p=>events.push(p));assert.equal(q.complete,false);assert.equal(events.at(-1).done,q.frames.length);});
function fakeWorker(){return {terminated:0,postMessage(data){this.sent=data;},terminate(){this.terminated++;}};}
test('worker client result and progress preserve input',async()=>{const w=fakeWorker(),events=[],r=path(cube(0,0,0),cube(5,0,0)),task=startCollisionTask('path',[r],{makeWorker:()=>w,onProgress:p=>events.push(p)});assert.equal(w.sent.args[0],r);w.onmessage({data:{type:'progress',progress:{done:1,total:5}}});w.onmessage({data:{type:'result',result:{ok:true}}});assert.deepEqual(await task.promise,{ok:true});assert.equal(events.length,1);assert.equal(w.terminated,1);});
test('worker client cancellation ignores stale events',async()=>{const w=fakeWorker(),task=startCollisionTask('path',[],{makeWorker:()=>w}),late=w.onmessage;task.cancel();late({data:{type:'result',result:{ok:true}}});try{await task.promise;throw Error('expected cancellation');}catch(e){assert.equal(e.name,'AbortError');}assert.equal(w.terminated,1);});
test('worker client errors terminate',async()=>{const w=fakeWorker(),task=startCollisionTask('path',[],{makeWorker:()=>w});w.onmessage({data:{type:'error',message:'invalid mesh'}});try{await task.promise;throw Error('expected error');}catch(e){assert.equal(e.message,'invalid mesh');}assert.equal(w.terminated,1);});
test('worker client startup failure explicit',async()=>{const task=startCollisionTask('path',[],{makeWorker:()=>{throw Error('unsupported');}});try{await task.promise;throw Error('expected failure');}catch(e){assert.ok(e.message.includes('unsupported'));}});

test('cache repeated complete sequences avoids duplicate geometry checks',()=>{
 const rows=seqRows(),order=['A','B','C'],one=evaluate(rows,[order]),two=evaluate(rows,[order,order]);
 assert.equal(two.checks,one.checks);assert.equal(two.cacheHits,3);assert.equal(two.computedPairs,3);
 assert.deepEqual(two.reports.map(r=>r.counts),[one.reports[0].counts,one.reports[0].counts]);
});
test('cache shares male-relative pair across reversed insertion',()=>{
 const rows=seqRows(),q=evaluate(rows,[['A','B','C'],['B','A','C']]);assert.ok(q.cacheHits>=1);assert.ok(q.reports[1].steps[1].pairs[0].reused);
});
test('cache separates different operation frames',()=>{
 const q=evaluate(seqRows(true),[['A','C','B'],['A','B','C']]);assert.ok(q.reports[0].steps[2].pairs.some(p=>p.other==='C'&&p.firstCrossing!==null));assert.equal(q.reports[1].steps[1].status,'sampled-clear');assert.equal(q.computedPairs+q.cacheHits,6);
});
test('cache never reuses incomplete pair',()=>{const q=evaluate(seqRows(),[['A','B','C'],['A','B','C']],{budget:2});assert.equal(q.cacheHits,0);assert.ok(q.checks<=2);});
test('cache isolated between tasks',()=>{const a=evaluate(seqRows(),[['A','B','C']]),b=evaluate(seqRows(true),[['A','B','C']]);assert.equal(a.cacheHits,0);assert.equal(b.cacheHits,0);});
test('frame cache bounded and shared within task',()=>{const q=evaluate(seqRows(),[['A','B','C'],['A','C','B']]);assert.ok(q.frameHits>0);assert.ok(q.frameCacheBytes<=24*1024*1024);});
test('group reallocates unused budget to dense later pair',()=>{
 const a=member('A',cube(0,0,0)),far=member('F',cube(50,0,0)),near=member('N',cube(.6,.7,-2)),r=path(a.mesh,near.mesh);
 const q=screenAssemblyGroups(r,[a],[far,near],{samples:5,budget:200});
 const old=screenAssemblyPath(r,{samples:5,budget:100});
 assert.ok(q.checks<=200);assert.ok(q.pairs[1].frames.length>=old.frames.length);assert.equal(q.pairs[0].frames.length,5);
});
test('cache reports actual operations and global limit',()=>{for(const budget of [1,10,100,1000,2000000]){const q=evaluate(seqRows(true),[['A','B','C'],['A','C','B']],{budget});assert.ok(q.checks<=budget);assert.equal(q.checks,q.reports.flatMap(r=>r.steps).reduce((s,p)=>s+p.checks,0));}});

test('BVH group reuses unchanged mesh for multiple pairs',()=>{const a=member('A',cube(0,0,0)),b=member('B',cube(40,0,0)),c=member('C',cube(50,0,0));const q=screenAssemblyGroups(path(a.mesh,b.mesh),[a],[b,c],{samples:5});assert.equal(q.bvhBuilds,3);assert.equal(q.bvhHits,1);assert.equal(q.bvhCachedTriangles,36);});
test('BVH independent task has no stale mesh cache',()=>{const a=member('A',cube(0,0,0)),b=member('B',cube(40,0,0)),r=path(a.mesh,b.mesh);for(let i=0;i<2;i++){const q=screenAssemblyGroups(r,[a],[b],{samples:5});assert.equal(q.bvhHits,0);assert.equal(q.bvhBuilds,2);}});
test('BVH sequence reuses same frame preparations',()=>{const q=evaluate(seqRows(),[['A','B','C'],['A','C','B']]);assert.ok(q.bvhHits>0);assert.ok(q.bvhCachedTriangles<=60000);});
test('group retry uses remaining quota and retains completed frames',()=>{const a=member('A',cube(0,0,0)),b=member('B',cube(.6,.7,-2)),c=member('C',cube(50,0,0)),r=path(a.mesh,b.mesh);let improved=false;for(const budget of [20,30,50,80,100,150,200,250,500,1000]){const q=screenAssemblyGroups(r,[a],[b,c],{samples:9,budget}),initial=screenAssemblyPath(r,{samples:9,budget:Math.ceil(budget/2)});assert.ok(q.checks<=budget);assert.deepEqual(q.pairs[0].frames.slice(0,initial.frames.length),initial.frames);assert.equal(q.checks,q.pairs.reduce((s,p)=>s+(p.checks??0),0));if(q.resumedPositions>0)improved=true;}assert.ok(improved);});
test('group retry result consistent with full run for completed prefix',()=>{const a=member('A',cube(0,0,0)),b=member('B',cube(.6,.7,-2)),c=member('C',cube(50,0,0)),r=path(a.mesh,b.mesh),full=screenAssemblyPath(r,{samples:9});for(const budget of [20,100,250,500,1000]){const q=screenAssemblyGroups(r,[a],[b,c],{samples:9,budget});assert.ok(q.checks<=budget);assert.deepEqual(q.pairs[0].frames??[],full.frames.slice(0,q.pairs[0].frames?.length??0));}});
test('sequence retry never treats partial result as completed cache hit',()=>{const rows=seqRows(true),order=['A','B','C'];let found=false;for(const budget of [30,60,120,240,480]){const q=evaluate(rows,[order,order],{budget});assert.ok(q.checks<=budget);if(q.resumedPairs)found=true;}assert.ok(found);});
test('sequence resumed prefix matches unrestricted sampled result',()=>{const rows=seqRows(true),order=['A','B','C'],full=evaluate(rows,[order]);for(const budget of [60,120,240,480]){const q=evaluate(rows,[order,order],{budget});for(const r of q.reports)for(const [i,s] of r.steps.entries())for(const p of s.pairs){const f=full.reports[0].steps[i].pairs.find(x=>x.other===p.other);assert.ok(p.positions<=f.positions);if(p.complete){assert.equal(p.firstCrossing,f.firstCrossing);assert.equal(p.firstContainment,f.firstContainment);}}}});
