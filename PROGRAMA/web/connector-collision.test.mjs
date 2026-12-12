import test from 'node:test';
import assert from 'node:assert/strict';
import {screenAssemblyPath,screenAssemblyGroups} from './connector-collision.mjs';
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
