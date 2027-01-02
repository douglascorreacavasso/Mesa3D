// Deterministic USB profile confirmation. This module never queries or controls the printer.
const SHA=/^[a-f0-9]{64}$/i,COM=/^COM[1-9]\d*$/i;
const TTL=30*24*3600*1000,INVENTORY_TTL=10000;
const dims=x=>Array.isArray(x)&&x.length===3&&x.every(n=>typeof n==='number'&&Number.isFinite(n)&&n>0);
const sameDims=(a,b)=>dims(a)&&dims(b)&&a.every((v,i)=>v===b[i]);
const fail=reason=>({ok:false,reason,identity:null});
const portOf=(inventory,port,now)=>{
 if(!inventory||!Number.isFinite(inventory.at)||now-inventory.at<0||now-inventory.at>INVENTORY_TTL||!Array.isArray(inventory.ports))return null;
 const rows=inventory.ports.filter(x=>x?.porta===port);return rows.length===1?rows[0]:null;
};
export function usbProfileIdentity(state,inventory,profile,mesa,now=Date.now()){
 if(!state?.conectado)return fail('Conecte a impressora pela aba Conexão USB; não iniciaremos automaticamente.');
 const i=state.info||{};
 if(i.porta==='VIRTUAL')return {ok:true,virtual:true,reason:'Simulador virtual: nenhuma impressora física.',identity:null};
 if(!profile||typeof profile!=='string'||!dims(mesa))return fail('Selecione o perfil da impressora e as dimensões em mm.');
 if(!COM.test(i.porta||''))return fail('Porta COM da conexão atual não confirmada.');
 if(!Number.isInteger(i.baud)||i.baud<=0)return fail('Velocidade serial da conexão não confirmada.');
 if(i.firmware!=='Marlin'||i.m115_ack!==true||i.firmware_conflito!==false||typeof i.firmware_declarado!=='string'||!i.firmware_declarado)return fail('Identidade Marlin M115 da conexão atual não confirmada.');
 if(!sameDims(i.mesa_configurada,mesa))return fail('Dimensões do perfil diferem da mesa configurada na conexão. Revise e reconecte com a área real.');
 if(!Number.isFinite(i.conexao_confirmada_em)||i.conexao_confirmada_em<=0)return fail('Sessão de conexão sem identificação temporal; reconecte quando seguro.');
 if(!SHA.test(i.instancia_usb_sha256||''))return fail('Identidade USB da conexão não confirmada. Revise cabo/driver e reconecte quando seguro.');
 const detected=portOf(inventory,i.porta,now);
 if(!detected)return fail('Inventário passivo da porta não está atualizado. Aguarde a leitura na aba Conexão USB.');
 if(!SHA.test(detected.instancia_usb_sha256||'')||detected.instancia_usb_sha256!==i.instancia_usb_sha256)return fail('A instância USB detectada mudou ou não corresponde à conexão. Reconecte quando seguro.');
 return {ok:true,virtual:false,reason:'Identidade USB, firmware e dimensões correspondem.',identity:{porta:i.porta,baud:i.baud,instancia_usb_sha256:i.instancia_usb_sha256,firmware_declarado:i.firmware_declarado,modelo:typeof i.modelo==='string'?i.modelo:'',mesa:mesa.slice(),perfil:profile,units:'mm',cartesiano:true,conexao_confirmada_em:i.conexao_confirmada_em}};
}
export function profileKey(i){return i?JSON.stringify([i.porta,i.baud,i.instancia_usb_sha256,i.firmware_declarado,i.modelo,i.mesa,i.perfil,i.units,i.cartesiano,i.conexao_confirmada_em]):'';}
export function makeProfileReceipt(identity,now=Date.now()){return {schema:'mesa3d.cartesian-confirmation/1',at:now,identity:structuredClone(identity)};}
function validReceipt(r,now){return r?.schema==='mesa3d.cartesian-confirmation/1'&&Number.isFinite(r.at)&&now>=r.at&&now-r.at<=TTL&&r.identity?.cartesiano===true&&r.identity.units==='mm';}
export function profileReceiptStatus(result,receipt,now=Date.now()){
 if(!result.ok)return {ok:false,reason:result.reason};
 if(result.virtual)return {ok:true,reason:result.reason};
 if(!validReceipt(receipt,now))return {ok:false,reason:'Confirme uma vez o perfil cartesiano para esta identidade na aba Perfil e material (registro ausente ou antigo).'};
 if(profileKey(receipt.identity)===profileKey(result.identity))return {ok:true,reason:'Perfil cartesiano já confirmado nesta mesma porta, impressora e dimensões.'};
 return {ok:false,reason:'Porta, instância USB, firmware, perfil ou dimensões mudaram; confirme novamente o item na aba Perfil e material.'};
}
export function suggestedSavedPort(receipt,inventory,profile,mesa,now=Date.now()){
 if(!validReceipt(receipt,now)||receipt.identity.perfil!==profile||!sameDims(receipt.identity.mesa,mesa))return '';
 const p=portOf(inventory,receipt.identity.porta,now);
 return p&&SHA.test(p.instancia_usb_sha256||'')&&p.instancia_usb_sha256===receipt.identity.instancia_usb_sha256?receipt.identity.porta:'';
}
export function thermalSummary(text){
 const nozzle=new Set(),bed=new Set(),wn=new Set(),wb=new Set();
 if(typeof text!=='string'||text.length>20_000_000)return {nozzle:[],bed:[],waitNozzle:[],waitBed:[]};
 for(const raw of text.split(/\r?\n/)){
  const l=raw.split(';',1)[0].trim().toUpperCase(),m=/^(M104|M109|M140|M190)\b(.*)$/.exec(l);if(!m)continue;
  const p=/(?:^|\s)[SR]\s*([-+]?(?:\d+(?:\.\d*)?|\.\d+))(?=\s|$)/.exec(m[2]),t=p?Number(p[1]):NaN;
  if(!Number.isFinite(t)||t<=0||t>500)continue;
  (m[1]==='M104'||m[1]==='M109'?nozzle:bed).add(t);
  if(m[1]==='M109')wn.add(t);if(m[1]==='M190')wb.add(t);
 }
 const sorted=x=>[...x].sort((a,b)=>a-b);
 return {nozzle:sorted(nozzle),bed:sorted(bed),waitNozzle:sorted(wn),waitBed:sorted(wb)};
}
export function thermalReview(summary,material,expected){
 if(!material)return {ok:false,reason:'Selecione explicitamente o perfil do filamento.'};
 if(!summary.nozzle.length||(!summary.bed.length&&expected?.bed!==0))return {ok:false,reason:'Alvos de bico/mesa não confirmados no arquivo; revise o G-code e refatie.'};
 const ns=[expected?.nozzle,expected?.first].filter(v=>typeof v==='number'&&Number.isFinite(v)&&v>0);
 const allowedN=[...ns,...[expected?.standby].filter(v=>typeof v==='number'&&Number.isFinite(v)&&v>0)];
 const bs=[expected?.bed].filter(v=>typeof v==='number'&&Number.isFinite(v)&&v>=0);
 const close=(actual,values)=>values.some(v=>Math.abs(v-actual)<=.5);
 const nMax=Math.max(...summary.nozzle),bMax=summary.bed.length?Math.max(...summary.bed):0;
 if(!ns.length||!bs.length)return {ok:false,reason:'Temperaturas do perfil selecionado não confirmadas; revise o perfil.'};
 if(!close(nMax,ns)||!close(bMax,bs)||summary.nozzle.some(v=>!close(v,allowedN))||summary.bed.some(v=>!close(v,bs)))return {ok:false,reason:'Alvos do G-code diferem do perfil de filamento selecionado. Confira o material físico, selecione o perfil correto e refatie; não alteraremos temperaturas.'};
 return {ok:true,reason:'Todos os alvos positivos do arquivo correspondem às temperaturas configuradas do perfil (normal, primeira e espera). Confirme o material físico antes de enviar.'};
}

export function materialFamily(name){
 const u=String(name||'').toUpperCase();
 for(const f of ['PETG','ABS','ASA','PLA','TPU','PA','PC'])if(new RegExp('(?:^|[^A-Z])'+f+'(?:$|[^A-Z])').test(u))return f;
 if(/NYLON/.test(u))return 'PA';return null;
}
export function materialReview(summary,material,expected,loaded){
 const base=thermalReview(summary,material,expected);if(!base.ok)return base;
 if(!['PLA','ABS','PETG','ASA','TPU','PA','PC','Outro'].includes(loaded))return {ok:false,reason:'Informe o filamento realmente inserido (não é uma leitura de sensor).'};
 const f=materialFamily(material);
 if(f&&f!==loaded)return {ok:false,reason:'Filamento informado ('+loaded+') difere do perfil selecionado ('+f+'). Selecione o perfil correto e refatie.'};
 if(!f&&loaded!=='Outro')return {ok:false,reason:'Não foi possível identificar a família do perfil pelo nome. Selecione um perfil identificado ou confirme Outro após revisar os alvos.'};
 return {ok:true,reason:'Filamento informado e perfil revisados. Confirme a área livre e supervisione a impressão.'};
}
