import test from 'node:test';
import assert from 'node:assert/strict';
import {validAssembly,classifyLink,assemblyReport} from './assembly-core.mjs';
const matrix=[1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1];
const link=(id,side,type='round')=>({id,side,type,anchor:[0,0,0],radius:5});
const part=(p,links=[],group='G1')=>({name:p,assembly:{version:1,group,part:p,matrix:[...matrix],links},copies:1});
test('metadata backward compatible',()=>assert.equal(validAssembly(undefined),null));
test('checkpoint deep copy',()=>{const a=part('P1',[link('J1','male')]).assembly,b=validAssembly(a);b.links[0].anchor[0]=1;assert.equal(a.links[0].anchor[0],0);assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(a))),a);});
test('closed pair',()=>{const g=assemblyReport([part('P1',[link('J1','male')]),part('P2',[link('J1','female')])])[0];assert.equal(g.links[0].complete,true);});
test('chain A B C',()=>{const g=assemblyReport([part('P1',[link('J1','male')]),part('P2',[link('J1','female'),link('J2','male')]),part('P3',[link('J2','female')])])[0];assert.equal(g.parts.length,3);assert.ok(g.links.every(x=>x.complete));});
test('deleted neighbor',()=>assert.equal(assemblyReport([part('P1',[link('J1','male')])])[0].links[0].complete,false));
test('same gender not paired',()=>assert.equal(assemblyReport([part('P1',[link('J1','male')]),part('P2',[link('J1','male')])])[0].links[0].complete,false));
test('same part not paired',()=>assert.equal(assemblyReport([part('P1',[link('J1','male')]),part('P1',[link('J1','female')])])[0].links[0].complete,false));
test('different profile not paired',()=>assert.equal(assemblyReport([part('P1',[link('J1','male')]),part('P2',[link('J1','female','hex')])])[0].links[0].complete,false));
test('cross group independent',()=>assert.equal(assemblyReport([part('P1',[link('J1','male')]),part('P2',[link('J1','female')],'G2')]).filter(g=>g.links[0].complete).length,0));
test('existing link lower',()=>assert.equal(classifyLink(0,5,10),'low'));
test('existing link upper',()=>assert.equal(classifyLink(10,5,0),'high'));
for(const z of [-5,-1,0,1,5,5.05])test('protected plane '+z,()=>assert.throws(()=>classifyLink(0,5,z)));
for(const change of [{matrix:matrix.map(()=>0)},{matrix:[1,2]},{matrix:matrix.map((x,i)=>i===15?2:x)},{version:2},{group:'<bad>'},{links:[link('J1','male'),link('J1','female')]},{links:[{...link('J1','male'),radius:-1}]},{links:[{...link('J1','male'),anchor:[NaN,0,0]}]}])test('invalid metadata '+JSON.stringify(change),()=>assert.throws(()=>validAssembly({...part('P1').assembly,...change})));

for(const type of ['snap_release','snap_retained'])test('persist snap '+type,()=>{const p=part('P1',[link('J1','male',type)]),q=part('P2',[link('J1','female',type)]);assert.equal(assemblyReport([p,q])[0].links[0].complete,true);assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(p.assembly))),p.assembly);});

for(const type of ['dovetail_slide','t_slot_slide'])test('persist rail '+type,()=>{const p=part('P1',[link('J1','male',type)]),q=part('P2',[link('J1','female',type)]);assert.equal(assemblyReport([p,q])[0].links[0].complete,true);assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(p.assembly))),p.assembly);});

test('persist thread profile',()=>{const p=part('P1',[link('J1','male','thread')]),q=part('P2',[link('J1','female','thread')]);assert.equal(assemblyReport([p,q])[0].links[0].complete,true);assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(p.assembly))),p.assembly);});

test('persist bayonet profile',()=>{const p=part('P1',[link('J1','male','bayonet')]),q=part('P2',[link('J1','female','bayonet')]);assert.equal(assemblyReport([p,q])[0].links[0].complete,true);assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(p.assembly))),p.assembly);});

test('persist one-way snap profile',()=>{const p=part('P1',[link('J1','male','snap_oneway')]),q=part('P2',[link('J1','female','snap_oneway')]);assert.equal(assemblyReport([p,q])[0].links[0].complete,true);assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(p.assembly))),p.assembly);});

for(const count of [2,4])test('multiple independent links on same pair '+count,()=>{const ls=Array.from({length:count},(_,i)=>link('J1-'+(i+1),'male','round')),rs=ls.map(x=>({...x,side:'female'}));const p=part('P1',ls),q=part('P2',rs),g=assemblyReport([p,q])[0];assert.equal(g.links.length,count);assert.ok(g.links.every(l=>l.complete));assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(p.assembly))),p.assembly);});

test('mixed profiles persist individual link types',()=>{
 const ls=['round','square','hex','taper'].map((type,i)=>link('Jmix-'+(i+1),'male',type)),rs=ls.map(x=>({...x,side:'female'}));
 const p=part('P1',ls),q=part('P2',rs),g=assemblyReport([p,q])[0];assert.equal(g.links.length,4);assert.ok(g.links.every(l=>l.complete));assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(p.assembly))),p.assembly);
});

import {planGroupJoin,protectJoinFace} from './assembly-core.mjs';

const translation=(x,y,z)=>[1,0,0,0,0,1,0,0,0,0,1,0,x,y,z,1];
const turn=(degrees,x,y,z)=>{const a=degrees*Math.PI/180,c=Math.cos(a),s=Math.sin(a);return [c,s,0,0,-s,c,0,0,0,0,1,0,x,y,z,1];};
const row=(id,group,links=[],m=matrix)=>({id,eligible:true,assembly:group?{version:1,group,part:id,matrix:m,links}:null});
const pairLinks=(id='Jnew')=>[[link(id,'male')],[link(id,'female')]];
const point=(m,p)=>[0,1,2].map(i=>m[i]*p[0]+m[i+4]*p[1]+m[i+8]*p[2]+m[i+12]);
const near=(a,b)=>assert.ok(a.every((v,i)=>Math.abs(v-b[i])<1e-8));
for(const angle of [0,30,90,180])for(const mode of ['none','left','right','both'])test('join reference '+angle+' '+mode,()=>{
 const left=mode==='left'||mode==='both',right=mode==='right'||mode==='both';
 const A=row('A',left?'GA':null,left?[link('JA','female')]:[],translation(10,20,30));
 const B=row('B',right?'GB':null,right?[link('JB','male')]:[],translation(-10,-20,-30));
 const rows=[A,B,...(left?[row('X','GA',[link('JA','male')],translation(10,20,20))]:[]),...(right?[row('Y','GB',[link('JB','female')],translation(-10,-20,-20))]:[]),row('Z','GC')];
 const before=JSON.stringify(rows),refA=turn(angle,100,200,300),refB=turn(angle,100,200,310);
 const result=planGroupJoin(rows,'A','B',refA,refB,'Gnew',pairLinks()),find=id=>result.find(r=>r.id===id).assembly;
 assert.equal(result.length,2+Number(left)+Number(right));assert.equal(JSON.stringify(rows),before);
 assert.ok(result.every(r=>r.assembly.group===(left?'GA':right?'GB':'Gnew')));
 assert.ok(assemblyReport(result.map(r=>({name:r.id,assembly:r.assembly})))[0].links.every(l=>l.complete));
 if(left){near(find('A').matrix,A.assembly.matrix);near(find('X').matrix,rows[2].assembly.matrix);}
 if(right&&!left){near(find('B').matrix,B.assembly.matrix);near(find('Y').matrix,rows[2].assembly.matrix);}
 if(right){const b=point(find('B').matrix,[0,0,0]),y=point(find('Y').matrix,[0,0,0]);near(y.map((v,i)=>v-b[i]),[0,0,10]);}
 const a=point(find('A').matrix,[0,0,0]),b=point(find('B').matrix,[0,0,0]);near(b.map((v,i)=>v-a[i]),[0,0,10]);
});
test('join preserves rotated neighbor relative position',()=>{
 const rows=[row('A','GA',[],matrix),row('B','GB',[],matrix),row('C','GB',[],translation(10,0,0))];
 const r=planGroupJoin(rows,'A','B',matrix,turn(90,0,0,10),'GN',pairLinks());
 near(point(r.find(x=>x.id==='C').assembly.matrix,[0,0,0]),[0,10,10]);
});
test('join chain A B C D E',()=>{
 let rows=['A','B','C','D','E'].map(id=>row(id,null));
 for(let i=0;i<4;i++){const p=planGroupJoin(rows,rows[i].id,rows[i+1].id,translation(0,0,0),translation(0,0,20),'GN',pairLinks('J'+i));rows=rows.map(r=>({...r,assembly:p.find(x=>x.id===r.id)?.assembly??r.assembly}));}
 const report=assemblyReport(rows.map(r=>({name:r.id,assembly:r.assembly})))[0];assert.equal(report.parts.length,5);assert.equal(report.links.length,4);assert.ok(report.links.every(l=>l.complete));near(point(rows[4].assembly.matrix,[0,0,0]),[0,0,80]);
});
for(const [name,rows,refA,links] of [
 ['same group',[row('A','GA'),row('B','GA')],matrix,pairLinks()],
 ['ineligible neighbor',[row('A','GA'),row('B','GB'),{...row('C','GA'),eligible:false}],matrix,pairLinks()],
 ['scaled reference',[row('A',null),row('B',null)],[2,...matrix.slice(1)],pairLinks()],
 ['cross group joint collision',[row('A','GA',[link('J1','male')]),row('B','GB',[link('J1','female')])],matrix,pairLinks()],
 ['new id collision',[row('A','GA',[link('Jnew','male')]),row('B',null)],matrix,pairLinks()],
 ['wrong gender',[row('A',null),row('B',null)],matrix,[[link('J','male')],[link('J','male')]]],
 ['too many links',[row('A','GA',Array.from({length:128},(_,i)=>link('J'+i,'male'))),row('B',null)],matrix,pairLinks()]
])test('join rejects '+name,()=>assert.throws(()=>planGroupJoin(rows,'A','B',refA,matrix,'GN',links)));
for(const distance of [-10,10,20])test('protect face safe '+distance,()=>protectJoinFace([link('J','male')],p=>[p[0]+distance,p[1],p[2]],[0,0,0],[1,0,0]));
for(const distance of [-5,0,5.05])test('protect face blocked '+distance,()=>assert.throws(()=>protectJoinFace([link('J','male')],p=>[p[0]+distance,p[1],p[2]],[0,0,0],[1,0,0])));

import {planAssemblySequence} from './assembly-core.mjs';
function sequenceGraph(ids,edges){
 const pieces=ids.map(p=>part(p));
 for(const [i,[a,b,type='round']] of edges.entries()){pieces.find(p=>p.name===a).assembly.links.push(link('S'+i,'male',type));pieces.find(p=>p.name===b).assembly.links.push(link('S'+i,'female',type));}
 return assemblyReport(pieces)[0];
}
const chainGraph=()=>sequenceGraph(['A','B','C','D','E'],[['A','B'],['B','C'],['C','D'],['D','E']]);
test('sequence five linked parts from A',()=>{const q=planAssemblySequence(chainGraph(),{base:'A'});assert.equal(q.status,'ok');assert.deepEqual(q.alternatives[0].order,['A','B','C','D','E']);assert.equal(q.alternatives[0].steps[4].attachedTo[0].part,'D');});
test('sequence reversed base',()=>assert.deepEqual(planAssemblySequence(chainGraph(),{base:'E'}).alternatives[0].order,['E','D','C','B','A']));
test('sequence alternative branches obey precedence',()=>{const q=planAssemblySequence(chainGraph(),{base:'C',before:[['E','A']],maxAlternatives:10});assert.equal(q.status,'ok');assert.ok(q.alternatives.length>1);for(const a of q.alternatives){assert.ok(a.order.indexOf('E')<a.order.indexOf('A'));assert.equal(a.order[0],'C');}});
test('sequence automatic base deterministic',()=>{const a=planAssemblySequence(chainGraph()),b=planAssemblySequence(chainGraph());assert.deepEqual(a,b);assert.equal(a.alternatives[0].order[0],'B');});
test('sequence no connected order with precedence',()=>assert.equal(planAssemblySequence(chainGraph(),{base:'A',before:[['E','B']]}).status,'no-connected-order'));
test('sequence explicit cycle',()=>assert.equal(planAssemblySequence(chainGraph(),{before:[['A','B'],['B','C'],['C','A']]}).status,'precedence-cycle'));
test('sequence base conflict',()=>assert.equal(planAssemblySequence(chainGraph(),{base:'A',before:[['B','A']]}).status,'base-conflict'));
test('sequence disconnected group',()=>{const g=sequenceGraph(['A','B','C'],[['A','B']]);const q=planAssemblySequence(g);assert.equal(q.status,'disconnected');assert.equal(q.components.length,2);});
test('sequence incomplete link does not connect pieces',()=>{const g=chainGraph();g.links[0].complete=false;const q=planAssemblySequence(g);assert.equal(q.status,'disconnected');assert.deepEqual(q.incomplete,['S0']);});
test('sequence incomplete redundant link warning',()=>{const g=sequenceGraph(['A','B'],[['A','B'],['A','B']]);g.links[1].complete=false;const q=planAssemblySequence(g);assert.equal(q.status,'ok');assert.deepEqual(q.incomplete,['S1']);});
test('sequence budget exhaustion distinct from impossibility',()=>{const q=planAssemblySequence(chainGraph(),{budget:1});assert.equal(q.status,'budget-exhausted');assert.ok(q.limited);});
test('sequence partial alternatives after budget exhaustion',()=>{const q=planAssemblySequence(chainGraph(),{budget:6});assert.equal(q.status,'ok');assert.ok(q.limited);assert.equal(q.alternatives.length,1);});
test('sequence cycle requires multiple-neighbor review',()=>{const g=sequenceGraph(['A','B','C'],[['A','B'],['B','C'],['C','A']]);const q=planAssemblySequence(g,{base:'A'});assert.ok(q.hasCycle);assert.ok(q.alternatives[0].steps[2].multipleNeighbors);assert.ok(q.alternatives[0].steps[2].requiresReview);});
test('sequence multiple connectors on one edge are not a cycle',()=>{const g=sequenceGraph(['A','B'],[['A','B'],['A','B','hex']]);const q=planAssemblySequence(g,{base:'A'});assert.equal(q.hasCycle,false);assert.equal(q.alternatives[0].steps[1].attachedTo[0].links.length,2);});
for(const type of ['thread','bayonet','snap_oneway','dovetail_slide','t_slot_slide'])test('sequence flags profile '+type,()=>{const q=planAssemblySequence(sequenceGraph(['A','B'],[['A','B',type]]),{base:'A'});assert.ok(q.alternatives[0].steps[1].requiresReview);assert.equal(q.alternatives[0].steps[1].attachedTo[0].links[0].type,type);});
test('sequence copy warning and immutable input',()=>{const g=chainGraph();g.parts[0].copies=2;const saved=JSON.stringify(g),q=planAssemblySequence(g);assert.deepEqual(q.copyWarnings,['A']);assert.equal(JSON.stringify(g),saved);assert.equal(q.geometricValidated,false);});
test('sequence single member',()=>{const q=planAssemblySequence(sequenceGraph(['A'],[]));assert.deepEqual(q.alternatives[0].order,['A']);});
for(const opts of [{base:'Z'},{before:[['A','A']]},{before:[['A','Z']]},{budget:0},{maxAlternatives:11}])test('sequence rejects '+JSON.stringify(opts),()=>assert.throws(()=>planAssemblySequence(chainGraph(),opts)));
test('sequence duplicate identifiers rejected',()=>{const g=chainGraph();g.parts.push(g.parts[0]);assert.throws(()=>planAssemblySequence(g));});
test('sequence 32 nodes with chosen root',()=>{const ids=Array.from({length:32},(_,i)=>'P'+i),q=planAssemblySequence(sequenceGraph(ids,ids.slice(1).map((p,i)=>[ids[i],p])),{base:'P0'});assert.deepEqual(q.alternatives[0].order,ids);});

import {validLinkTrajectory,transformLinkTrajectory,makeLinkTrajectory} from './assembly-core.mjs';
const axes=[[1,0,0],[0,1,0],[0,0,1]];
const nominal=(type='round')=>({type,center:[3,4,5],motionAxes:axes,depth:8,gap:.25,radius:5,wall:1.6,...(['dovetail_slide','t_slot_slide'].includes(type)?{slide:{axis:'y',length:40}}:{}),...(type==='thread'?{thread:{pitch:2}}:{}),...(type==='bayonet'?{bayonet:{turnDegrees:90}}:{})});
for(const type of ['round','square','hex','taper','snap_release','snap_retained','snap_oneway','dovetail_slide','t_slot_slide','thread','bayonet'])test('trajectory record '+type,()=>{
 const r=nominal(type),q=makeLinkTrajectory(r,r,'J1',matrix);
 assert.equal(q.type,type);assert.deepEqual(q.pivot,r.center);assert.equal(q.gap,r.gap);
 const a=part('A',[{...link('J1','male',type),trajectory:q}]),b=part('B',[{...link('J1','female',type),trajectory:q}]);
 assert.equal(assemblyReport([a,b])[0].links[0].trajectoryStatus,'recorded');assert.deepEqual(validAssembly(JSON.parse(JSON.stringify(a.assembly))),a.assembly);
});
test('mixed pins share motion pivot and joint id',()=>{
 const r=nominal('mixed'),a=makeLinkTrajectory(r,{type:'round',radius:2,depth:4},'J1',matrix),b=makeLinkTrajectory(r,{type:'hex',radius:3,depth:5},'J1',matrix);
 assert.deepEqual(a.pivot,b.pivot);assert.equal(a.joint,b.joint);assert.equal(a.pinDepth,4);assert.equal(b.pinDepth,5);assert.equal(a.depth,8);
});
test('inclined orientation retained in part-local coordinates',()=>{
 const r={...nominal('thread'),motionAxes:[[0,0,-1],[0,1,0],[1,0,0]]},m=[0,1,0,0,-1,0,0,0,0,0,1,0,9,8,7,1],q=makeLinkTrajectory(r,r,'J1',m);
 assert.deepEqual(q.pivot,[5,11,12]);assert.deepEqual(q.axes,[[0,0,-1],[-1,0,0],[0,1,0]]);
});
test('recut transfer preserves shared reference',()=>{
 const r=nominal(),q=makeLinkTrajectory(r,r,'J1',matrix),a=part('A',[{...link('J1','male'),trajectory:q}]),b=part('B',[{...link('J1','female'),trajectory:q}]);
 a.assembly.links[0].trajectory=transformLinkTrajectory(q,'round',translation(-10,5,3));a.assembly.matrix=translation(10,-5,-3);
 assert.equal(assemblyReport([a,b])[0].links[0].trajectoryStatus,'recorded');assert.deepEqual(q.pivot,r.center);
});
test('group merge preserves prior local records',()=>{
 const r=nominal(),q=makeLinkTrajectory(r,r,'J1',matrix),a=part('A',[{...link('J1','male'),trajectory:q}]),b=part('B',[{...link('J1','female'),trajectory:q}]),c=part('C',[],'G2');
 const rows=[a,b,c].map(p=>({id:p.name,assembly:p.assembly})),p=planGroupJoin(rows,'B','C',translation(10,0,0),translation(20,0,0),'NEW',[[link('J2','male')],[link('J2','female')]]);
 assert.deepEqual(p.find(x=>x.id==='A').assembly.links[0].trajectory,q);assert.equal(assemblyReport(p.map(x=>({name:x.id,assembly:x.assembly})))[0].links.find(x=>x.id==='J1').trajectoryStatus,'recorded');
});
test('legacy and partial records not inferred',()=>{
 const a=part('A',[link('J1','male')]),b=part('B',[link('J1','female')]);assert.equal(assemblyReport([a,b])[0].links[0].trajectoryStatus,'legacy');
 const r=nominal();a.assembly.links[0].trajectory=makeLinkTrajectory(r,r,'J1',matrix);assert.equal(assemblyReport([a,b])[0].links[0].trajectoryStatus,'partial');
});
test('mismatched references reported',()=>{
 const r=nominal(),q=makeLinkTrajectory(r,r,'J1',matrix),a=part('A',[{...link('J1','male'),trajectory:q}]),b=part('B',[{...link('J1','female'),trajectory:q}]);b.assembly.matrix=translation(0,0,1);assert.equal(assemblyReport([a,b])[0].links[0].trajectoryStatus,'mismatch');
});
for(const change of [{version:2},{pivot:[0,0,NaN]},{axes:[[1,0,0],[1,0,0],[0,0,1]]},{axes:[[1,0,0],[0,1,0],[0,0,-1]]},{gap:0},{pinDepth:100},{joint:'bad joint'},{type:'thread'},{slide:{axis:'x',length:1}}])test('invalid stored trajectory '+JSON.stringify(change),()=>{
 const r=nominal(),q=makeLinkTrajectory(r,r,'J1',matrix),a=part('A',[{...link('J1','male'),trajectory:{...q,...change}}]);assert.throws(()=>validAssembly(a.assembly));
});
test('trajectory rejects scale and reflection transforms',()=>{const r=nominal(),q=makeLinkTrajectory(r,r,'J1',matrix);for(const scale of [2,-1])assert.throws(()=>transformLinkTrajectory(q,'round',matrix.map((v,i)=>i===0?scale:v)));});

import {generateConnectors as generateRecorded} from './connectors-core.mjs';
import {connectorMotion as recordedMotion} from './connector-motion.mjs';
import {connectorFrame as recordedFrame} from './connector-plane.mjs';
function recordedCube(x,y,z,w=40,h=40,d=20){
 const p=[[x,y,z],[x+w,y,z],[x+w,y+h,z],[x,y+h,z],[x,y,z+d],[x+w,y,z+d],[x+w,y+h,z+d],[x,y+h,z+d]];
 return new Float64Array([[0,2,1],[0,3,2],[4,5,6],[4,6,7],[0,1,5],[0,5,4],[1,2,6],[1,6,5],[2,3,7],[2,7,6],[3,0,4],[3,4,7]].flatMap(t=>t.flatMap(i=>p[i])));
}
for(const type of ['round','square','hex','taper','snap_release','snap_retained','snap_oneway','dovetail_slide','t_slot_slide','thread','bayonet','mixed'])test('generated trajectory '+type,()=>{
 const opts={type,radius:5,depth:8,gap:.15,interference:.08,...(type==='mixed'?{count:2,profiles:[{type:'round',radius:2,depth:4},{type:'hex',radius:3,depth:5}]}:{})};
 const g=generateRecorded(recordedCube(-20,-20,-20),recordedCube(-20,-20,0),0,opts),frame=recordedFrame([8,12,16],45,35),result={...frame.worldResult(g),motionAxes:[frame.u,frame.v,frame.n]};
 const items=result.connectors??[result];for(const t of items){
  const q=makeLinkTrajectory(result,t,'JREAL',matrix);
  for(const progress of [0,.25,.7,1]){
   const original=recordedMotion(g,progress),replay=recordedMotion({...q,center:[0,0,0]},progress);
   assert.ok(Math.abs(original.angle-replay.angle)<1e-9);assert.deepEqual(original.offset,replay.offset);
  }
 }
});
test('invalid pair is never marked recorded',()=>{const r=nominal(),q=makeLinkTrajectory(r,r,'J1',matrix),a=part('A',[{...link('J1','male'),trajectory:q}]),b=part('B',[{...link('J1','male'),trajectory:q}]);assert.equal(assemblyReport([a,b])[0].links[0].trajectoryStatus,'incomplete');});

import {assemblyManual,assemblyStepState} from './assembly-core.mjs';
test('manual chain step roles and connection',()=>{
 const g=chainGraph(),a=planAssemblySequence(g,{base:'A'}).alternatives[0],m=assemblyManual(g,a),s=assemblyStepState(m,3);
 assert.deepEqual(m.steps[2].placed,['A','B']);assert.deepEqual(m.steps[2].pending,['D','E']);assert.equal(m.steps[2].links[0].other,'B');assert.equal(s[1].attachment,true);assert.equal(s[2].role,'active');assert.equal(s[3].role,'pending');assert.equal(m.steps[2].status,'not-screened');
});
test('manual overview all pieces',()=>{const g=chainGraph(),m=assemblyManual(g,planAssemblySequence(g).alternatives[0]);assert.ok(assemblyStepState(m,0).every(p=>p.role==='overview'));});
test('manual final step has no pending members',()=>{const g=chainGraph(),m=assemblyManual(g,planAssemblySequence(g).alternatives[0]);assert.equal(m.steps.at(-1).pending.length,0);assert.equal(assemblyStepState(m,5).filter(p=>p.role==='installed').length,4);});
test('manual matches selected alternative screening',()=>{
 const g=chainGraph(),a=planAssemblySequence(g,{base:'A'}).alternatives[0],q={order:a.order,steps:a.steps.map(s=>({part:s.part,status:s.number===3?'interference':'sampled-clear',pairs:s.number===3?[{other:'A',firstCrossing:.25,firstContainment:null,complete:true}]:[]}))},m=assemblyManual(g,a,q);
 assert.equal(m.steps[2].status,'interference');assert.equal(m.steps[2].obstacles[0].crossing,.25);assert.ok(assemblyStepState(m,3)[0].obstacle);assert.equal(m.geometricValidated,false);
});
test('manual stale screening ignored',()=>{const g=chainGraph(),a=planAssemblySequence(g,{base:'A'}).alternatives[0],q={order:[...a.order].reverse(),steps:a.steps};assert.equal(assemblyManual(g,a,q).steps[1].status,'not-screened');});
test('manual keeps multiple pin identifiers',()=>{const g=sequenceGraph(['A','B'],[['A','B'],['A','B','hex']]),m=assemblyManual(g,planAssemblySequence(g,{base:'A'}).alternatives[0]);assert.equal(m.steps[1].links.length,2);assert.equal(m.steps[1].links[0].side,'female');});
test('manual warning records and source immutability',()=>{const g=chainGraph();g.parts[0].copies=2;g.links.push({id:'missing',ends:[{part:'A'}],complete:false});const a=planAssemblySequence(g).alternatives[0],before=JSON.stringify({g,a}),m=assemblyManual(g,a);assert.deepEqual(m.copyWarnings,['A']);assert.deepEqual(m.incomplete,['missing']);assert.equal(JSON.stringify({g,a}),before);});
test('manual invalid order and step rejected',()=>{const g=chainGraph(),a=planAssemblySequence(g).alternatives[0];assert.throws(()=>assemblyManual(g,{...a,order:['A','A','C','D','E']}));const m=assemblyManual(g,a);for(const i of [-1,6,1.5])assert.throws(()=>assemblyStepState(m,i));});
test('manual screening uncertainty survives',()=>{const g=chainGraph(),a=planAssemblySequence(g).alternatives[0],q={order:a.order,steps:a.steps.map(s=>({part:s.part,status:'inconclusive',reason:'budget',pairs:[{other:'A',complete:false}]}))},m=assemblyManual(g,a,q);assert.equal(m.steps[1].reason,'budget');assert.equal(m.steps[1].obstacles[0].incomplete,true);});

import {resolveAssemblyStepMotion} from './assembly-core.mjs';
import {assemblyMotionPose} from './connector-motion.mjs';
const applyPose=(m,p)=>[0,1,2].map(i=>m[i]*p[0]+m[4+i]*p[1]+m[8+i]*p[2]+m[12+i]);
const closePose=(a,b)=>assert.ok(a.every((v,i)=>Math.abs(v-b[i])<1e-8));
for(const type of ['round','square','hex','taper','snap_release','snap_retained','snap_oneway','dovetail_slide','t_slot_slide','thread','bayonet','mixed'])test('assembly motion inverse '+type,()=>{
 const r={...nominal(type),motionAxes:[[0,0,-1],[0,1,0],[1,0,0]]},item=type==='mixed'?{type:'round',radius:2,depth:4}:r,t=makeLinkTrajectory(r,item,'J1',matrix),p=[14,-6,18];
 for(const progress of [0,.25,.7,.9,1]){
  const a=assemblyMotionPose(t,'male',progress),b=assemblyMotionPose(t,'female',progress);closePose(applyPose(b.matrix,applyPose(a.matrix,p)),p);
  assert.equal(a.phase,b.phase);
  if(progress===1)assert.deepEqual(a.matrix,matrix);
 }
});
test('inclined axial pose follows recorded normal',()=>{const r={...nominal(),motionAxes:[[0,0,-1],[0,1,0],[1,0,0]]},t=makeLinkTrajectory(r,r,'J1',matrix);closePose(applyPose(assemblyMotionPose(t,'male',0).matrix,t.pivot),[-10,4,5]);});
test('resolution with valid recorded links',()=>{const r=nominal(),q=makeLinkTrajectory(r,r,'J1',matrix),a=part('A',[{...link('J1','male'),trajectory:q}]),b=part('B',[{...link('J1','female'),trajectory:q}]),g=assemblyReport([a,b])[0];assert.equal(resolveAssemblyStepMotion(g,a.assembly,['B']).side,'male');assert.equal(resolveAssemblyStepMotion(g,b.assembly,['A']).side,'female');assert.equal(resolveAssemblyStepMotion(g,a.assembly,[]).reason,'base');});
test('resolution legacy fallback',()=>{const a=part('A',[link('J1','male')]),b=part('B',[link('J1','female')]);assert.equal(resolveAssemblyStepMotion(assemblyReport([a,b])[0],a.assembly,['B']).reason,'missing-trajectory');});
test('resolution rejects multiple distinct joint motions',()=>{const r=nominal(),a=part('A',[]),b=part('B',[]);for(const j of ['J1','J2'])for(const [p,side] of [[a,'male'],[b,'female']])p.assembly.links.push({...link(j,side),trajectory:makeLinkTrajectory(r,r,j,matrix)});assert.equal(resolveAssemblyStepMotion(assemblyReport([a,b])[0],a.assembly,['B']).reason,'multiple-motions');});
test('pose invalid progress and side',()=>{const r=nominal(),t=makeLinkTrajectory(r,r,'J1',matrix);assert.throws(()=>assemblyMotionPose(t,'other',0));assert.throws(()=>assemblyMotionPose(t,'male',1.2));});
