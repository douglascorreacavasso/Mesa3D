// Synthetic callback test; executes the actual app.js reference modal in a DOM-like fixture.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import vm from 'node:vm';
import {uniformReferencePlan, scaleAssembly} from './manip-core.mjs';
const s=fs.readFileSync(new URL('./app.js',import.meta.url),'utf8');
const start=s.indexOf('function referenceMeshStamp('),end=s.indexOf('function excluirPartes(',start);
assert.ok(start>=0&&end>start);
class V{
 constructor(x=0,y=0,z=0){this.x=x;this.y=y;this.z=z}
 clone(){return new V(...this.toArray())}
 sub(v){this.x-=v.x;this.y-=v.y;this.z-=v.z;return this}
 toArray(){return [this.x,this.y,this.z]}
 fromArray(a){[this.x,this.y,this.z]=a;return this}
}
class Box{
 constructor(){this.min=new V(Infinity,Infinity,Infinity);this.max=new V(-Infinity,-Infinity,-Infinity)}
 union(b){for(let k of ['x','y','z']){this.min[k]=Math.min(this.min[k],b.min[k]);this.max[k]=Math.max(this.max[k],b.max[k])}return this}
 getSize(v){return v.fromArray(this.max.toArray().map((x,i)=>x-this.min.toArray()[i]))}
 getCenter(v){return v.fromArray(this.max.toArray().map((x,i)=>(x+this.min.toArray()[i])/2))}
}
function mesh(x=0){const m={position:new V(x,0,0),scale:new V(1,1,1),geometry:{uuid:'g'+x,getAttribute:()=>({version:0,count:24})},updateMatrixWorld(){},matrixWorld:{toArray:()=>[...m.position.toArray(),...m.scale.toArray()]}};return m}
function fixture(two=false){
 let a=mesh(),b=mesh(20),all=two?[a,b]:[a];let selected=all.slice(),modal,notice=[],saved=0,changed=0;
 let medida={pts:[],obj:null,secondObj:null,stamp:null,secondStamp:null};
 const ctx={THREE:{Box3:Box,Vector3:V},uniformReferencePlan,scaleAssembly,medida,grupoMedida:{clear(){}},
  selecionado:()=>selected[0],selecionados:()=>selected.slice(),todosMeshes:()=>all.slice(),
  caixaMundo(m){const b=new Box();b.min=m.position.clone();b.max=m.position.clone().fromArray(m.position.toArray().map((v,i)=>v+[16,10,6][i]*m.scale.toArray()[i]));return b},
  janela(title,html){const nodes={};for(const match of html.matchAll(/id="([^"]+)"/g)){nodes[match[1]]={value:'',checked:false,disabled:false,textContent:''}};nodes.refUnit.value='mm';nodes.refSecondUnit.value='mm';nodes.refScope.value='one';modal=nodes;return {querySelector:id=>nodes[id.slice(1)]}},
  fmt:(n,k)=>Number(n).toFixed(k||2),aviso:(msg,bad)=>notice.push({msg,bad}),guardar:()=>saved++,assentar:()=>{},mudouCena:()=>changed++,fecharJanela:()=>{},fora:()=>false};
 vm.createContext(ctx);vm.runInContext(s.slice(start,end),ctx);
 return {a,b,ctx,medida,open:(opts={})=>ctx.escalaReferencia(opts),get nodes(){return modal},get notices(){return notice},get saved(){return saved},get changed(){return changed},select:(list)=>{selected=list}};
}
function positive(f,axis='x',value='8'){
 const n=f.nodes;n.refAxis.value=axis;n.refAxis.onchange();n.refCm.value=value;n.refCm.oninput();n.refFaithful.checked=true;n.refFaithful.onchange();
}
let count=0;const test=(name,fn)=>{fn();count++;console.log('OK',name)};
test('initial button disabled; explicit confirmation enables',()=>{let f=fixture();f.open();assert.equal(f.nodes.refApply.disabled,true);positive(f);assert.equal(f.nodes.refApply.disabled,false)});
test('consistent scale click changes exactly once',()=>{let f=fixture();f.open();positive(f);f.nodes.refApply.onclick();assert.deepEqual(f.a.scale.toArray(),[.5,.5,.5]);assert.equal(f.saved,1);assert.equal(f.changed,1)});
test('incompatible second measure remains disabled',()=>{let f=fixture();f.open();positive(f);f.nodes.refSecondAxis.value='z';f.nodes.refSecondAxis.onchange();f.nodes.refSecond.value='4';f.nodes.refSecond.oninput();assert.equal(f.nodes.refApply.disabled,true);f.nodes.refApply.onclick();assert.equal(f.saved,0)});
test('stale mesh transform fails on click',()=>{let f=fixture();f.open();positive(f);f.a.position.x=1;f.nodes.refApply.onclick();assert.equal(f.saved,0);assert.equal(f.nodes.refApply.disabled,true)});
test('nonuniform pre-existing scaling blocked',()=>{let f=fixture();f.a.scale.x=2;f.open();positive(f);assert.equal(f.nodes.refApply.disabled,true)});
test('group preserving spacing',()=>{let f=fixture(true);f.open();positive(f,'x','18');f.nodes.refApply.onclick();assert.equal(f.saved,1);assert.equal(f.b.position.x-f.a.position.x,10)});
test('selection changed blocks transaction',()=>{let f=fixture(true);f.open();positive(f,'x','18');f.select([f.b]);f.nodes.refApply.onclick();assert.equal(f.saved,0)});
test('fresh measured points can seed landmark',()=>{let f=fixture();let stamp=f.ctx.referenceMeshStamp(f.a);Object.assign(f.medida,{pts:[new V(0,0,0),new V(16,0,0)],obj:f.a,secondObj:f.a,stamp,secondStamp:stamp});f.open({landmark:true,value:'8',unit:'mm'});assert.equal(f.nodes.refAxis.value,'landmark');f.nodes.refFaithful.checked=true;f.nodes.refFaithful.onchange();f.nodes.refApply.onclick();assert.equal(f.saved,1);assert.deepEqual(f.a.scale.toArray(),[.5,.5,.5]);assert.equal(f.medida.pts.length,0)});
console.log('TOTAL',count);
