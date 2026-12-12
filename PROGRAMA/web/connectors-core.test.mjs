// Node: node --test PROGRAMA/web/connectors-core.test.mjs
import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {generateConnectors as generate,auditConnectorMesh} from './connectors-core.mjs';
const src=readFileSync(new URL('./malha.js',import.meta.url),'utf8');
// Exercise the production clipping routine. The connector engine discards old planar caps,
// so the cap triangulator is deliberately stubbed; browser/Three.js integration is not tested here.
const cut=new Function('function tampar(){return [];}\n'+src.slice(src.indexOf('export function cortarZ'),src.indexOf('\nfunction tampar')).replace('export function','function')+'\nreturn cortarZ;')();
function prism(z0=0,z1=40,split=false){
 const p=split?[[-20,-20],[0,-20],[20,-20],[20,0],[20,20],[0,20],[-20,20],[-20,0]]:[[-20,-20],[20,-20],[20,20],[-20,20]],a=p.map(v=>[...v,z0]),b=p.map(v=>[...v,z1]),t=[];
 for(let i=0;i<p.length;i++){const j=(i+1)%p.length;t.push([a[i],a[j],b[j]],[a[i],b[j],b[i]],[[0,0,z0],a[j],a[i]],[[0,0,z1],b[i],b[j]]);}
 return new Float32Array(t.flat(2));
}
function triangles(flat){return Array.from({length:flat.length/9},(_,i)=>[0,3,6].map(j=>Array.from(flat.slice(i*9+j,i*9+j+3))));}
for(const type of ['round','square','hex','taper']){
 for(const gap of [.15,.25,.4])for(const split of [false,true])test(type+' / folga '+gap+' / subdivisão '+split,()=>{
  const l=prism(-15,0,split),h=prism(0,15,split),r=generate(l,h,0,{type,gap});
  assert.equal(r.gap,gap);assert.ok(auditConnectorMesh(triangles(r.baixo))>24000);assert.ok(auditConnectorMesh(triangles(r.cima))<24000);
 });
 for(const z of [10,20,30])test(type+' / cortarZ '+z,()=>{
  const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type});
  assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);
  assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
 });
}
for(const opts of [{radius:30},{depth:30},{gap:0},{type:'unknown'}])test('rejeita '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,opts)));

for(const type of ['snap_release','snap_retained']){
 for(const z of [10,20,30])for(const gap of [.15,.25,.4])for(const interference of [.05,.1,.15])test(type+' cut '+z+' gap '+gap+' interference '+interference,()=>{
 const raw=cut(prism(),z),r=generate(raw.baixo,raw.cima,z,{type,gap,interference,depth:7});
 assert.ok(auditConnectorMesh(triangles(r.baixo))>1600*z);assert.ok(auditConnectorMesh(triangles(r.cima))<1600*(40-z));
 assert.ok(r.snap.throat<r.radius&&r.snap.nominalExpansion>0&&r.snap.nominalExpansion<=.03);
 assert.ok(r.maleProfile.every((p,i,a)=>i===0||p[0]>a[i-1][0]));assert.ok(r.femaleProfile.every((p,i,a)=>i===0||p[0]>a[i-1][0]));
 });
 for(const opts of [{interference:0},{interference:.6},{interference:.5},{depth:4},{radius:2},{depth:40}])test(type+' rejects '+JSON.stringify(opts),()=>assert.throws(()=>generate(prism(-15,0),prism(0,15),0,{type,...opts})));
}
test('reinforced shoulder steeper than removable',()=>{const a=generate(prism(-15,0),prism(0,15),0,{type:'snap_release'}),b=generate(prism(-15,0),prism(0,15),0,{type:'snap_retained'});assert.ok(b.snap.releaseShoulder>a.snap.releaseShoulder);});
