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
