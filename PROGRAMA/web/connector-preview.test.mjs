import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import {sectionViewport,snapPoint,nearestMarker,svgPoint} from './connector-preview.mjs';
import {connectorSectionOutline} from './connectors-core.mjs';
const src=readFileSync(new URL('./malha.js',import.meta.url),'utf8');
const cut=new Function('function tampar(){return [];}\n'+src.slice(src.indexOf('export function cortarZ'),src.indexOf('\nfunction tampar')).replace('export function','function')+'\nreturn cortarZ;')();
function prism(z0=0,z1=40,split=false){
 const p=split?[[-20,-20],[0,-20],[20,-20],[20,0],[20,20],[0,20],[-20,20],[-20,0]]:[[-20,-20],[20,-20],[20,20],[-20,20]],a=p.map(v=>[...v,z0]),b=p.map(v=>[...v,z1]),t=[];
 for(let i=0;i<p.length;i++){const j=(i+1)%p.length;t.push([a[i],a[j],b[j]],[a[i],b[j],b[i]],[[0,0,z0],a[j],a[i]],[[0,0,z1],b[i],b[j]]);}
 return new Float32Array(t.flat(2));
}
function triangles(flat){return Array.from({length:flat.length/9},(_,i)=>[0,3,6].map(j=>Array.from(flat.slice(i*9+j,i*9+j+3))));}

for(const size of [[40,40],[80,20],[20,80],[.5,2]])for(const dims of [[480,260],[800,400],[220,500]])test('viewport round trip '+size+' '+dims,()=>{
 const points=[[0,0],[size[0],0],[size[0],size[1]],[0,size[1]]],v=sectionViewport(points,...dims);
 for(const p of [...points,[size[0]/3,size[1]/7]]){const q=v.toModel(v.toScreen(p));assert.ok(q.every((x,j)=>Math.abs(x-p[j])<1e-9));}
 assert.ok(v.toScreen([0,0])[1]>v.toScreen([0,size[1]])[1]);
 assert.ok(v.toScreen(points[0]).every((x,j)=>x>=24&&x<=dims[j]-24));
});
for(const z of [5,10,20,30,35])test('real clipped outline '+z,()=>{
 const r=cut(prism(),z),o=connectorSectionOutline(r.baixo,z);assert.deepEqual(o.origin,[0,0]);assert.ok(o.points.length>=4);assert.ok(o.points.every(p=>Math.abs(p[0])===20||Math.abs(p[1])===20));
});
test('closed existing shifted section',()=>{const a=prism(-15,0);for(let i=0;i<a.length;i++)a[i]+=[33,-24,10][i%3];const o=connectorSectionOutline(a,10);assert.deepEqual(o.origin,[33,-24]);assert.ok(o.points.every(p=>Math.abs(p[0])===20||Math.abs(p[1])===20));});
test('section rejects interior of uncut mesh',()=>assert.throws(()=>connectorSectionOutline(prism(),20)));
test('snap positive and negative',()=>assert.deepEqual(snapPoint([2.34,-3.76]),[2.3,-3.8]));
test('snap custom',()=>assert.deepEqual(snapPoint([2.34,-3.76],.25),[2.25,-3.75]));
test('marker nearest',()=>assert.equal(nearestMarker([10,12],[[0,0],[10,10],[11,15]]),1));
test('marker no hit',()=>assert.equal(nearestMarker([100,100],[[0,0],null]),-1));
test('marker ignores invalid',()=>assert.equal(nearestMarker([2,3],[null,[NaN,0],[2,3]]),2));
test('marker exact tie',()=>assert.equal(nearestMarker([0,0],[[-1,0],[1,0]]),0));
test('invalid viewport',()=>assert.throws(()=>sectionViewport([[0,0],[0,1],[0,2]])));
test('invalid padding',()=>assert.throws(()=>sectionViewport([[0,0],[1,0],[1,1]],20,20,20)));
test('invalid snap',()=>assert.throws(()=>snapPoint([0,0],0)));
test('SVG inverse transform',()=>{const svg={getScreenCTM:()=>({inverse:()=>({})}),createSVGPoint:()=>({matrixTransform(){return {x:(this.x-10)/2,y:(this.y-20)/2};}})};assert.deepEqual(svgPoint(svg,110,70),[50,25]);});
test('SVG detached',()=>assert.throws(()=>svgPoint({getScreenCTM:()=>null},0,0)));
