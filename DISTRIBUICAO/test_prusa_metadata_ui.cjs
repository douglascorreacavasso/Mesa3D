'use strict';
// Test the actual rendering function, not a reimplementation. No browser or network.
const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),vm=require('node:vm');
const app=fs.readFileSync(path.join(__dirname,'../PROGRAMA/web/app.js'),'utf8');
const start=app.indexOf('function desenharFatiado() {');
const end=app.indexOf('\n// ================================================================= visualização: réguas',start);
assert.ok(start>=0&&end>start);
const source=app.slice(start,end);
function render(resumo,aj={filamento:1.75,densidade_material:1.24,custo_kg:100}){
 const nodes=new Map(['#blocoFatiado','#infoFatiado','#conferenciaResumo','#btConferirLado'].map(x=>[x,{hidden:true,innerHTML:''}]));
 const S={aj,apenasGcode:true,dados:{filamento_mm:100,zs:[0,.2,.4],total:123},fatiado:{texto:'fixture',resumo}};
 const ctx={S,$:id=>nodes.get(id)||null,fmt:(n,p)=>Number(n).toFixed(p),GC:{hms:n=>'fixture:'+n},SIM_MARK:'never',conferir:()=>{throw Error('not needed')}};
 vm.runInNewContext(source+'\ndesenharFatiado();',ctx);
 return nodes.get('#infoFatiado').innerHTML;
}
let html=render({filamento_m:.0872985,estimativas_prusa:{tempo_normal_s:157,massa_calculada_g:.267,custo_calculado:.0267,volume_calculado_cm3:.209977}});
assert.match(html,/PrusaSlicer\): fixture:157/);
assert.match(html,/não medição física/);
assert.match(html,/>0\.27<\/dd>/);
assert.match(html,/R\$ 0\.03/);
html=render({filamento_m:.0872985,estimativas_prusa:{tempo_normal_s:null,massa_calculada_g:null,custo_calculado:null,volume_calculado_cm3:.209977}});
assert.match(html,/densidade não informada/);
assert.match(html,/estimativa da visualização\): fixture:123/);
assert.doesNotMatch(html,/NaN|null/);
html=render({});
assert.match(html,/estimativa da visualização\): fixture:123/);
assert.match(html,/>0\.30<\/dd>/);
console.log('PASS actual desenharFatiado: exact engine provenance, unknowns, immutable profile estimates, local fallback');
