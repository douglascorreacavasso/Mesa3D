// Pure presentation model for native USB sender. No requests or device commands.
const finite=v=>typeof v==='number'&&Number.isFinite(v);
const count=v=>Number.isInteger(v)&&v>=0;
export function printIdentity(s={}){
  const port=s.info?.porta;
  return finite(s.inicio)&&s.inicio>0&&typeof s.arquivo==='string'&&s.arquivo&&count(s.total)&&s.total>0&&typeof port==='string'&&port?
    {inicio:s.inicio,arquivo:s.arquivo,total:s.total,porta:port,sha256_usb:s.sha256_usb??null}:null;
}
export function identityKey(id){return id?JSON.stringify([id.inicio,id.arquivo,id.total,id.porta,id.sha256_usb??null]):'';}
export function printMonitorState(s={},fresh=true,{canStart=false,now=Date.now()/1000}={}){
 if(!fresh)return {phase:'unknown',label:'Sem leitura confiável',note:'Não é possível confirmar o trabalho. Confira o painel físico.',percent:null,ack:null,total:null,eta:null,elapsed:null,start:false,pause:false,resume:false,stop:false,emergency:true,tools:true,identity:null};
 const connected=s.conectado===true,active=s.imprimindo===true,phase=s.fase_usb||'',error=String(s.erro_envio||s.erro_stream_serial||'');
 let label='Pronta para imprimir',note='Envio ocioso. Confirme o arquivo e a impressora.',kind='idle';
 const stopping=['cancelamento_solicitado','emergencia_solicitada'].includes(phase);
 if(!connected){kind='disconnected';label='Desconectada';note='Sem comunicação confirmada. Confira a impressora.';}
 else if(s.erro_stream_serial||s.stream_sincronizado===false){kind='error';label='Comunicação USB incerta';note='Reconecte apenas quando seguro; não inicie novo envio.';}
 else if((!active&&(!count(s.total)||!count(s.linha)||s.linha>s.total||s.pausado===true||s.pausa_confirmada===true))||(active&&(!count(s.total)||s.total===0||!count(s.linha)||s.linha>s.total||['controlador_concluiu','cancelado'].includes(phase)))){kind='error';label='Estado ACK inconsistente';note='Contagem inválida, confira a máquina.';}
 else if(phase==='parada_nao_confirmada'){kind='error';label='Parada não confirmada';note='Confira parada e temperatura no painel físico.';}
 else if(stopping){kind='stopping';label='Parando…';note='Aguardando confirmação do controlador; movimentos já enfileirados podem continuar.';}
 else if(phase==='cancelado'&&!active&&(!s.erro_envio||s.erro_envio==='Cancelamento solicitado.')){kind='cancelled';label='Envio cancelado';note='Não confunda confirmação do controlador com parada ou resfriamento físico.';}
 else if(error||phase==='erro'){kind='error';label='Falha no envio';note='Confira a máquina; não retome automaticamente.';}
 else if(active&&s.pausa_confirmada===true){kind='paused';label='Pausada';note='Envio pausado. Confirme a segurança antes de continuar.';}
 else if(active&&s.pausado===true){kind='pause_pending';label='Pausando…';note='Aguardando confirmação; a máquina pode executar movimentos enfileirados.';}
 else if(active){kind='printing';label='Imprimindo';note=phase==='aquecendo'?'Aquecimento em andamento, ainda não confirma deposição.':phase==='sincronizando'||phase==='preparando'?'Preparando o envio, ainda não confirma deposição.':'Envio de comandos em andamento.';}
 else if(phase==='cancelado'){kind='cancelled';label='Envio cancelado';note='Não confunda confirmação do controlador com parada ou resfriamento físico.';}
 else if(phase==='controlador_concluiu'&&!(count(s.total)&&s.total>0&&s.linha===s.total)){kind='error';label='Conclusão inconsistente';note='Contagem ACK não confirma o encerramento. Confira a máquina.';}
 else if(phase==='controlador_concluiu'||(!phase&&count(s.total)&&s.total>0&&s.linha===s.total)){kind='completed';label='Envio concluído';note='ACK completo não prova a peça impressa nem a temperatura física.';}
 else if(count(s.total)&&s.total>0&&count(s.linha)&&s.linha<s.total){kind='interrupted';label='Envio interrompido';note='Confira a impressora antes de preparar outro trabalho.';}
 else if(!['','ociosa','ocioso'].includes(phase)){kind='error';label='Estado do controlador não confirmado';note='Revise o estado atual; não inicie envio.';}
 const valid=count(s.linha)&&count(s.total)&&s.total>0&&s.linha<=s.total;
 const percent=valid&&connected?100*s.linha/s.total:null;
 const eta=kind==='printing'&&valid&&s.linha>0&&finite(s.falta_s)&&s.falta_s>=0?s.falta_s:null;
 const elapsed=active&&finite(s.inicio)&&s.inicio>0&&finite(now)&&now>=s.inicio?now-s.inicio:null;
 const safeStart=connected&&!active&&!stopping&&!s.erro_stream_serial&&s.stream_sincronizado!==false&&count(s.total)&&count(s.linha)&&s.linha<=s.total&&canStart&&(['idle','completed'].includes(kind)||(kind==='cancelled'&&s.cancelamento_termico?.confirmado===true));
 return {phase:kind,label,note,percent,ack:valid?s.linha:null,total:valid?s.total:null,eta,elapsed,
   start:safeStart,pause:connected&&kind==='printing',resume:connected&&kind==='paused',
   stop:connected&&active&&!stopping,emergency:connected||active,tools:connected&&!active&&!stopping,
   identity:printIdentity(s),error,journalWarning:String(s.erro_diario||''),thermal:s.cancelamento_termico?.detalhe||null};
}
export function hmsEstimate(s){
 if(!finite(s)||s<0)return '—';s=Math.round(s);
 const h=Math.floor(s/3600),m=Math.floor((s%3600)/60),sec=s%60;
 return h?h+'h '+m+'m':m?m+'m '+sec+'s':sec+'s';
}
export function validateProjection(d,identity){
 if(!d?.available||identityKey(d.identity)!==identityKey(identity)||!identity||d.total!==identity.total||d.physical_position_confirmed!==false||!Array.isArray(d.segments)||d.segments.length>61001)return null;
 let prev=0;
 for(const r of d.segments){if(!Array.isArray(r)||r.length!==8||!count(r[0])||r[0]<=prev||r[0]>d.total||!r.slice(1,7).every(v=>finite(v)&&Math.abs(v)<=10000)||![0,1,2,3].includes(r[7]))return null;prev=r[0];}
 return d;
}
export function frameAt(d,ack){
 if(!d||!count(ack)||ack>d.total)return {last:null,deposits:0,travels:0,marker:null,ordinal:null};
 let last=null,deposits=0,travels=0,marker=null;
 for(const r of d.segments){if(r[0]>ack)break;last=r;if(r[7]===1)deposits++;if(r[7]===0)travels++;marker=r[7]===3?null:r.slice(4,7);}
 return {last,deposits,travels,marker,ordinal:last?.[0]??null};
}

export function acceptedSendReceipt(sent,{nome,porta,priorStart,sha,normalizedSha}){
 const coherent=sent?.conectado===true&&sent.arquivo===nome&&sent.info?.porta===porta&&finite(sent.inicio)&&finite(priorStart)&&sent.inicio>priorStart&&sent.sha256_arquivo_recebido===sha&&sent.fonte_envio_sha256===normalizedSha&&count(sent.total)&&sent.total>0&&count(sent.linha)&&sent.linha<=sent.total&&!sent.erro_envio&&!sent.erro_stream_serial&&sent.stream_sincronizado!==false&&(sent.imprimindo===true&&!['erro','cancelado','parada_nao_confirmada','controlador_concluiu','cancelamento_solicitado','emergencia_solicitada'].includes(sent.fase_usb)||sent.imprimindo===false&&sent.fase_usb==='controlador_concluiu'&&sent.linha===sent.total);
 return coherent?{inicio:sent.inicio,nome,sha256:sha,fonte:normalizedSha,total:sent.total}:null;
}
