// One dedicated worker per task; no transfer list (preserve source geometry).
import {screenAssemblyPath,screenAssemblyGroups,screenAssemblySequences} from './connector-collision.mjs';
export function dispatchCollision(kind,args,options={},onProgress){
 if(!Array.isArray(args))throw Error('Argumentos da triagem inválidos.');
 const opts={...options,onProgress};
 if(kind==='path'&&args.length===1)return screenAssemblyPath(args[0],opts);
 if(kind==='groups'&&args.length===3)return screenAssemblyGroups(...args,opts);
 if(kind==='sequences'&&args.length===2)return screenAssemblySequences(...args,opts);
 throw Error('Operação de triagem desconhecida.');
}
export function startCollisionTask(kind,args,{options={},onProgress=()=>{},makeWorker=()=>new Worker(new URL('./connector-collision-worker.mjs',import.meta.url),{type:'module'})}={}){
 let worker,settled=false,resolve,reject;
 const promise=new Promise((ok,fail)=>{resolve=ok;reject=fail;});
 function finish(error,value){if(settled)return;settled=true;if(worker){worker.onmessage=worker.onerror=worker.onmessageerror=null;worker.terminate();}if(error)reject(error);else resolve(value);}
 try{
  worker=makeWorker();
  worker.onmessage=e=>{if(settled)return;const m=e.data;
   if(m?.type==='progress'){onProgress(m.progress);return;}
   if(m?.type==='result'){finish(null,m.result);return;}
   finish(Error(m?.message||'Resposta inválida do trabalhador de colisão.'));
  };
  worker.onerror=e=>{e.preventDefault?.();finish(Error(e.message||'Trabalhador de colisão indisponível.'));};
  worker.onmessageerror=()=>finish(Error('Falha de comunicação com o trabalhador de colisão.'));
  worker.postMessage({kind,args,options});
 }catch(e){finish(Error('Não foi possível iniciar a triagem em segundo plano: '+e.message));}
 return {promise,cancel(){const e=Error('Triagem cancelada.');e.name='AbortError';finish(e);}};
}
if(typeof WorkerGlobalScope!=='undefined'&&globalThis instanceof WorkerGlobalScope){
 globalThis.onmessage=e=>{
  try{const {kind,args,options}=e.data;const result=dispatchCollision(kind,args,options,progress=>globalThis.postMessage({type:'progress',progress}));globalThis.postMessage({type:'result',result});}
  catch(err){globalThis.postMessage({type:'error',message:err.message||String(err)});}
 };
}
