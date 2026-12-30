(()=>{const b=document.getElementById('mesaStop'),s=document.getElementById('mesaStopState');if(!b||!s)return;
let target=null,busy=false,epoch=0;
function show(t){s.textContent=t; b.title=t}
async function call(path,body){const r=await fetch(path,{method:body?'POST':'GET',credentials:'same-origin',cache:'no-store',headers:body?{'Content-Type':'application/json'}:{},body:body?JSON.stringify(body):undefined});if(!r.ok)throw Error('HTTP');return r.json()}
async function refresh(){if(busy)return;const i=++epoch;try{let d=await call('/api/parada/estado');if(i!==epoch||busy)return;target=d.state==='active'?d.target:null;b.disabled=!target;show(d.message)}catch{if(i===epoch&&!busy){target=null;b.disabled=true;show('Parada indisponível: estado não confirmado.')}}}
b.addEventListener('click',async()=>{if(!target||busy)return;const selected=target;busy=true;++epoch;b.disabled=true;show('Solicitando cancelamento...');try{const d=await call('/api/parada/cancelar',{target:selected});show(d.message)}catch{show('Não foi possível confirmar o cancelamento; confira a impressora.')}finally{target=null;setTimeout(()=>{busy=false;refresh()},5000)}});
refresh();setInterval(refresh,4000)})();

