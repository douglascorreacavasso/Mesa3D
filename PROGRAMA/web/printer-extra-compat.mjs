/* Model-specific tools require matching selected profile and acknowledged model declaration.
 * A declaration is not physical board verification. Offline selection remains explicit. */
function bluRevision(value){
 const s=String(value||'').toLowerCase().replace(/[^a-z0-9]+/g,' ');
 const m=s.match(/(?:^|\s)blu\s*3(?:\s*v(?:ersion)?\s*([123]))?(?:\s|$)/);
 return m?{family:'BLU-3',rev:m[1]||''}:null;
}
export function extraCompatibility(profile,inventory,preview=false){
 const p=bluRevision(profile);
 if(preview)return {showBlu:!!p,state:'offline',message:p?'Demonstração: ferramentas BLU-3 conforme perfil selecionado, não dispositivo detectado.':'Demonstração: ferramentas genéricas.'};
 if(!inventory)return {showBlu:false,state:'unknown',message:'Identidade da conexão ainda não verificada. Apenas ferramentas genéricas.'};
 if(!inventory.connected||inventory.connected==='VIRTUAL')return {showBlu:!!p,state:'offline',message:p?'Sem impressora física conectada; ferramentas BLU-3 conforme perfil selecionado.':'Sem conexão física; ferramentas genéricas.'};
 const identity=inventory.identity||{};
 if(identity.m115_ack!==true||identity.firmware_conflito!==false||identity.firmware_origem!=='M115:FIRMWARE_NAME'||!identity.modelo)
 return {showBlu:false,state:'unknown',message:'Impressora conectada, mas modelo não confirmado pela declaração M115. Apenas ferramentas genéricas.'};
 const model=bluRevision(identity.modelo);
 if(!p||!model||!p.rev||!model.rev||p.rev!==model.rev)
 return {showBlu:false,state:'mismatch',message:'Modelo declarado '+identity.modelo+' não corresponde de forma conclusiva a uma BLU-3 da revisão do perfil selecionado. Apenas ferramentas genéricas; revise a conexão.'};
 return {showBlu:true,state:'match',message:'Modelo declarado '+identity.modelo+' e perfil BLU-3 V'+p.rev+' coincidem. Isto não confirma placa ou compatibilidade física.'};
}
