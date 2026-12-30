import test from 'node:test';
import assert from 'node:assert/strict';
import {extraCompatibility} from './printer-extra-compat.mjs';
import {summarizeInventory, scanPassive, scanDeep, mountDetection, requestInventory} from './printer-discovery.mjs';

const sample={portas_sistema:[
  {porta:'COM7',nome:'CH340',provavel:'impressora'},
  {porta:'com7',nome:'duplicate',provavel:'impressora'},
  {porta:'COM3',fabricante:'serial'},
  {porta:'VIRTUAL'}, {porta:'invalid'}
],conectado:{}};
const empty={portas_sistema:[],conectado:{}};
const tick=()=>new Promise(r=>setImmediate(r));

test('candidate is deduplicated; virtual and invalid ports excluded',()=>{
  const r=summarizeInventory(sample);
  assert.equal(r.state,'candidate');assert.deepEqual(r.ports.map(x=>x.port),['COM7','COM3']);
  assert.equal(r.connected,'');
});
test('empty vs connected vs virtual vs invalid are distinct',()=>{
  assert.equal(summarizeInventory(empty).state,'none');
  assert.equal(summarizeInventory({...empty,conectado:{porta:'COM3'}}).state,'connected');
  assert.equal(summarizeInventory({...empty,conectado:{porta:'VIRTUAL'}}).connected,'VIRTUAL');
  assert.throws(()=>summarizeInventory({serial:[]}));
});
test('initial progress stays below 100 until actual response arrives',async()=>{
  let resolve; const calls=[],stages=[];
  const scan=scanPassive(p=>{calls.push(p);return new Promise(r=>resolve=r);},(n,max)=>stages.push([n,max]));
  assert.deepEqual(stages,[[0,2]]);
  resolve(sample); const r=await scan;
  assert.deepEqual(calls,['/api/impressoras']); assert.equal(r.state,'candidate');
  assert.deepEqual(stages,[[0,2],[1,2],[2,2]]);
});
test('failed passive: never falsely reaches completed stage',async()=>{
  const stages=[];
  await assert.rejects(scanPassive(async()=>{throw Error('offline');},(n,max)=>stages.push([n,max])),/offline/);
  assert.deepEqual(stages,[[0,2]]);
});
test('explicit deep uses only metadata paths and real stage order',async()=>{
  const calls=[],stages=[];
  const r=await scanDeep(async p=>{calls.push(p);return p.endsWith('/pnp')?{suportado:true,dispositivos:[{nome:'CH340'}]}:empty;},(n,max)=>stages.push([n,max]));
  assert.deepEqual(calls,['/api/deteccao/pnp','/api/impressoras']);
  assert.deepEqual(stages,[[0,3],[1,3],[2,3],[3,3]]);
  assert.equal(r.state,'none');assert.equal(r.deep.dispositivos.length,1);
});
test('server request uses GET semantics plus abort signal',async()=>{
  const calls=[];
  assert.deepEqual(await requestInventory('/api/impressoras',async(p,opts)=>{
    calls.push([p,opts.method,!!opts.signal]); return {ok:true,json:async()=>empty};
  }),empty);
  assert.deepEqual(calls,[['/api/impressoras',undefined,true]]);
});
class Element {
  constructor(){this.hidden=true;this.disabled=false;this.textContent='';this.value='';this.handlers={};this.children=[];this.dataset={};this.classList={toggle(){},remove(){},add(){}};}
  addEventListener(kind,cb){this.handlers[kind]=cb;}
  setAttribute(name,value){this[name]=value;}
  replaceChildren(){this.children=[];this.value='';}
  append(node){this.children.push(node);if(this.children.length===1)this.value=node.value;}
  fire(){return this.handlers.click?.();}
}
const fixture=()=>{
  const ids=['mdDetectScan','mdDetectState','mdDetectPhase','mdDetectProgress','mdDetectActions','mdDetectPort','mdDetectReview','mdDetectDecline','mdDetectDeep','mdDetectDetail','mdDetectPopover','mdDetectDismiss','mdDetectBadge'];
  const elements=Object.fromEntries(ids.map(id=>[id,new Element()]));
  const root=new Element();root.querySelector=s=>elements[s.slice(1)];
  return {root,elements,doc:{createElement:()=>new Element()}};
};
test('startup sees already plugged COM, yes opens review only, no hides actions',async()=>{
  const {root,elements,doc}=fixture();const calls=[],opened=[];
  const mounted=mountDetection({root,request:async p=>{calls.push(p);return sample;},openPanel:p=>opened.push(p),doc,interval:60000});
  try {
    await tick();assert.equal(root.dataset.state,'candidate');
    assert.match(elements.mdDetectState.textContent,/firmware ainda não confirmado/);
    assert.equal(elements.mdDetectPopover.hidden,true);
    assert.equal(elements.mdDetectBadge.textContent,'2 COM');
    assert.equal(elements.mdDetectReview.hidden,false);
    elements.mdDetectReview.fire();
    assert.deepEqual(opened,['COM7']);
    assert.deepEqual(calls,['/api/impressoras']);
    elements.mdDetectDecline.fire();
    assert.equal(elements.mdDetectActions.hidden,true);
  }finally{mounted.dispose();}
});
test('none asks whether physically connected; deep scan only on explicit yes',async()=>{
  const {root,elements,doc}=fixture();const calls=[];
  const mounted=mountDetection({root,request:async p=>{calls.push(p);return p.endsWith('/pnp')?{suportado:true,dispositivos:[{nome:'CH340',status:'Error'}]}:empty;},openPanel:()=>assert.fail('No device'),doc,interval:60000});
  try{
    await tick();assert.equal(root.dataset.state,'none');assert.equal(elements.mdDetectDeep.hidden,false);
    assert.deepEqual(calls,['/api/impressoras']);
    assert.match(elements.mdDetectDetail.textContent,/ligada e conectada/);
    await elements.mdDetectDeep.fire();assert.deepEqual(calls,['/api/impressoras','/api/deteccao/pnp','/api/impressoras']);
    assert.match(elements.mdDetectDetail.textContent,/sem COM disponível/);assert.equal(elements.mdDetectProgress.value,3);
  }finally{mounted.dispose();}
});
test('demo makes no physical request',()=>{
  const {root,elements,doc}=fixture();const mounted=mountDetection({root,request:()=>assert.fail('No request'),openPanel:()=>assert.fail('No panel'),preview:true,doc});
  assert.equal(root.dataset.state,'preview');assert.equal(elements.mdDetectScan.disabled,true);mounted.dispose();
});
test('error is not represented as no detected printer',async()=>{
  const {root,elements,doc}=fixture();const mounted=mountDetection({root,request:async()=>{throw Error('offline')},openPanel:()=>assert.fail('No device'),doc,interval:60000});
  try{await tick();assert.equal(root.dataset.state,'error');assert.match(elements.mdDetectPhase.textContent,/Falhou/);assert.equal(elements.mdDetectProgress.hidden,true);}finally{mounted.dispose();}
});

test('top toolbar button opens details only on demand, keeps passive result',async()=>{
  const {root,elements,doc}=fixture();const calls=[];
  const mounted=mountDetection({root,request:async p=>{calls.push(p);return sample;},openPanel:()=>{},doc,interval:60000});
  try{
    await tick();assert.equal(elements.mdDetectPopover.hidden,true);
    await elements.mdDetectScan.fire();
    assert.equal(elements.mdDetectPopover.hidden,false);
    assert.equal(elements.mdDetectScan['aria-expanded'],'true');
    assert.deepEqual(calls,['/api/impressoras','/api/impressoras']);
    elements.mdDetectDismiss.fire();assert.equal(elements.mdDetectPopover.hidden,true);
    assert.equal(elements.mdDetectScan['aria-expanded'],'false');
    assert.equal(elements.mdDetectBadge.textContent,'2 COM');
  }finally{mounted.dispose();}
});

const profile='TwoTrees BLU-3 V2 - Direct Drive';
const id=(model,extra={})=>({connected:'COM3',identity:{modelo:model,m115_ack:true,firmware_conflito:false,firmware_origem:'M115:FIRMWARE_NAME',...extra}});
test('offline profile explicit, not a detected printer',()=>{
 const r=extraCompatibility(profile,{connected:''});assert.equal(r.showBlu,true);assert.equal(r.state,'offline');assert.match(r.message,/perfil selecionado/);
 assert.equal(extraCompatibility('Ender 3',{connected:''}).showBlu,false);
 assert.equal(extraCompatibility(profile,{connected:'VIRTUAL'}).state,'offline');
});
test('verified declaration and matching BLU-3 revision',()=>{
 const r=extraCompatibility(profile,id('BLU-3 V2'));assert.equal(r.showBlu,true);assert.equal(r.state,'match');assert.match(r.message,/não confirma placa/);
});
test('other device, revision, profile disagreement hide specific extras',()=>{
 for(const [p,m] of [[profile,'Ender 3'],[profile,'BLU-3 V1'],[profile,'BLU-3'],['Ender 3','BLU-3 V2']]){
  const r=extraCompatibility(p,id(m));assert.equal(r.showBlu,false);assert.equal(r.state,'mismatch');
 }
});
test('unknown, no ACK, conflicting or wrong declaration source hide specific extras',()=>{
 for(const v of [null,id(''),id('BLU-3 V2',{m115_ack:false}),id('BLU-3 V2',{firmware_conflito:true}),id('BLU-3 V2',{firmware_origem:'M115:Firmware'})]){
  const r=extraCompatibility(profile,v);assert.equal(r.showBlu,false);assert.equal(r.state,'unknown');
 }
});
