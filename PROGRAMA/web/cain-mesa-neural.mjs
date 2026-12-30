// Passive, abstract virtual-volume evidence only. Does not influence sequence search or screen checks.
import './cain-mesa-neural-runtime.js';
const R=globalThis.MesaCainNeuralRuntime,KEY='mesa3d-cain-neural-abstract-v2',RECEIVER='mesa3d',PROJECT='abstract-virtual-volumes';
const FEATURES=['part_count','volume_sum','triangle_count','scene_class','order_inversions','base_index','sampling_count','screen_budget'];
const permitted=['organizer','branch','obstacle','blocked'];const hash=x=>R.sha256(JSON.stringify(x)),clone=x=>JSON.parse(JSON.stringify(x));
const empty=()=>({version:2,cycle:0,examples:[],graph:null,neural:null,status:{status:'cold_start',samples:0,cycles:0}});
function read(storage){const raw=storage.getItem(KEY);if(raw===null)return empty();const s=JSON.parse(raw);if(s.version!==2||!Array.isArray(s.examples)||!Number.isSafeInteger(s.cycle)||s.examples.length>400)throw Error('invalid profile');return s;}
const p01=x=>Math.max(0,Math.min(1,x));const eq=(a,b)=>JSON.stringify(a)===JSON.stringify(b);
function descriptors(b,f,e){const vs=f.volumes,ids=vs.map(v=>v.id).sort(),order=e.order;if(![3,4].includes(vs.length)||!vs.every(v=>typeof v.id==='string'&&Number.isFinite(v.volume)&&v.volume>0&&v.volume<=8.000001&&v.triangles===12)||!Array.isArray(order)||order.length!==ids.length||!eq([...order].sort(),ids))return null;
let inv=0;for(let i=0;i<order.length;i++)for(let j=i+1;j<order.length;j++)if(order[i]>order[j])inv++;
return [p01(ids.length/4),p01(vs.reduce((n,v)=>n+v.volume,0)/32),p01(vs.reduce((n,v)=>n+v.triangles,0)/48),permitted.indexOf(b.fixture)/3,p01(inv/6),p01(ids.indexOf(order[0])/3),p01(b.samples/15),p01(b.screenBudget/2000000)];}
function checkedLabel(b,r,e){if(!e||typeof e.clear!=='boolean'||!Number.isFinite(e.checks)||!Array.isArray(e.steps)||e.steps.length!==e.order.length||!e.steps.every((x,i)=>x.part===e.order[i])||e.steps[0]?.status!=='base')return null;
const pass=e.steps.slice(1).every(x=>x.status==='sampled-clear'),receipt=r.results.find(x=>eq(x.order,e.order));
if(e.clear!==pass)return null;
if(pass&&(!receipt||receipt.projectMutation!==false||receipt.printer!==false||receipt.exportGeometry!==false||receipt.proof?.geometricValidated!==false||receipt.proof?.clear!==true||receipt.fixture?.kind!=='abstract-volumes'||!eq(receipt.brief,b)))return null;
if(!pass&&receipt)return null;return pass?1:0;}
export function observeAbstract(b,r,storage=globalThis.localStorage){try{if(!permitted.includes(b.fixture)||b.method!=='native'||r.fixture?.kind!=='abstract-volumes'||!Array.isArray(r.evaluated)||!Array.isArray(r.results)||r.evaluated.length>3)return {status:'out_of_scope'};
const s=read(storage),known=new Map(s.examples.map(e=>[e.receipt,e])),fresh=[];for(const e of r.evaluated){const y=checkedLabel(b,r,e),x=descriptors(b,r.fixture,e);if(y===null||!x||x.some(v=>!Number.isFinite(v)))continue;const receipt=hash({b,order:e.order,steps:e.steps,checks:e.checks,x,y});if(!known.has(receipt)){const row={receipt,cycle:s.cycle+1,x,y};known.set(receipt,row);fresh.push(row)}}
if(!fresh.length)return {...s.status,duplicate:true};if(s.examples.length+fresh.length>400)return {status:'archive_full_preserved'};
const verify=e=>{const a=known.get(e.receipt);return !!a&&a.cycle===e.cycle&&a.y===e.y&&eq(a.x,e.x)};const n=new R.ReceiverNeural(R.lab,{receiver:RECEIVER,project:PROJECT,features:FEATURES,verify,saved:s.neural});const g=new R.Graph('mesa3d-cain',{armazenamento:{getItem:()=>s.graph?JSON.stringify(s.graph):null,setItem:(k,v)=>s.graph=JSON.parse(v)},maxEventos:450});
s.cycle++;for(const e of fresh){n.observe({receiver:RECEIVER,project:PROJECT,schema:n.schema,...e});s.examples.push(e);g.registrar('abstract-virtual-fixture',b.fixture,e.y?'sampled_clear':'screen_refused',!!e.y,1,null,e.receipt)}
const cycles=new Set(s.examples.map(e=>e.cycle)).size;s.status=s.examples.length<20||cycles<5||new Set(s.examples.map(e=>e.y)).size<2?n.train():{status:'awaiting_isolated_validation',samples:s.examples.length,cycles};s.neural=n.export();storage.setItem(KEY,JSON.stringify(s));return clone(s.status);
}catch(e){return {status:'unavailable_preserved'}}}
export function abstractStatus(storage=globalThis.localStorage){try{const s=read(storage);return {...s.status,initialSha:s.neural?.initial_sha??null,examples:s.examples.length,cycles:s.cycle,weightsPromoted:!!s.neural?.state?.functionalGuard}}catch{return {status:'unavailable_preserved'}}}
