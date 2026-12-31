// Consultor offline por evidências. Sem conexão com API de impressão.
const norm=x=>String(x??'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9%]+/g,' ').trim();
const STOP=new Set('a o os as de da do dos das no na nos nas um uma uns umas e ou eu ele ela meu minha que pra para por com sem tem foi ficou muito mais menos nao esta estou ser fazer impressora impressao imprimir peca material plastico problema acontece'.split(' '));
const tok=x=>norm(x).split(' ').filter(t=>t.length>2&&!STOP.has(t));
const contains=(q,a)=>(' '+q+' ').includes(' '+a+' ');
// Uma negação imediatamente anterior vale só para aquela ocorrência.
// "sem fumaça, agora fumaça" continua sendo um relato crítico.
function hasPositiveOccurrence(q,a){
  const hay=' '+q+' ', needle=' '+a+' '; let start=0, i;
  while((i=hay.indexOf(needle,start))!==-1){
    const before=hay.slice(0,i).trimEnd();
    if(!/(?:^| )(?:sem|nao tem|nao ha|nao houve|nenhuma|nenhum)$/.test(before))return true;
    start=i+1;
  }
  return false;
}
const near=(a,b)=>a===b||(a.length>=5&&b.length>=5&&a.slice(0,5)===b.slice(0,5));
function score(q,c){
  let exact=0, partial=0; const qs=tok(q), terms=[];
  for(const phrase of c.aliases){const a=norm(phrase),at=tok(a);
    if(contains(q,a)){if(c.nivel==='crítico'&&!hasPositiveOccurrence(q,a))continue;let v=at.length>1?7+at.length:5;exact=Math.max(exact,v);terms.push({termo:phrase,tipo:'literal'});}
    else if(at.length>=2){const n=at.filter(t=>qs.some(u=>near(t,u))).length;if(n===at.length){partial=Math.max(partial,4+n);terms.push({termo:phrase,tipo:'termos relacionados'});}}
  }
  return {n:exact+partial,exact,partial,terms};
}
const questions=['Qual material e fabricante da bobina?','Em qual etapa ocorre: purga, primeira camada, meio ou fim?','Qual modelo, bico, superfície e perfil? Há erro no visor/log ou marca física?'];
export function consultar(db, pergunta, contexto=''){
 const q=norm(pergunta).slice(0,1800);if(!q)return {tipo:'incerto',perguntas:questions,casos:[],aviso:'Descreva o sintoma observado.'};
 const other=norm(contexto).slice(0,1200);const current=db.cases.map(c=>({c,...score(q,c)}));
 const evidence=cases=>cases.map(c=>({id:c.id,atual:score(q,c).terms,anterior:other?score(other,c).terms:[]}));
 const withEvidence=result=>({...result,evidencias:evidence(result.casos)});
 const danger=current.map(x=>{const y=other?score(other,x.c):{exact:0,partial:0,n:0};return {...x,exact:Math.max(x.exact,y.exact),partial:Math.max(x.partial,y.partial),n:Math.max(x.n,y.n)}}).filter(x=>x.c.nivel==='crítico'&&(x.exact>=5||x.partial>=6)).sort((a,b)=>b.n-a.n);
 if(danger.length)return withEvidence({tipo:'critico',casos:danger.slice(0,2).map(x=>x.c),perguntas:['A máquina já está parada e em condição segura?','Qual foi a mensagem, marca ou situação observada?'],aviso:'Prioridade: interromper o trabalho com segurança. Não enviar novo movimento ou aquecimento até avaliação humana. O chat não controla a impressora.'});
 const ranked=current.map(x=>{const extra=other?score(other,x.c).n:0;return {...x,n:x.n+(x.n?Math.min(extra,4):0)}}).filter(x=>x.n>=5).sort((a,b)=>b.n-a.n||a.c.id.localeCompare(b.c.id));
 if(!ranked.length&&other){const prior=db.cases.map(c=>({c,...score(other,c)})).filter(x=>x.n>=5).sort((a,b)=>b.n-a.n).slice(0,2).map(x=>x.c);if(prior.length)return withEvidence({tipo:'casos',casos:prior,perguntas:questions,aviso:'Evidência complementar registrada apenas nesta conversa. O sintoma anterior continua como hipótese; faltam checagens.'});}
 if(!ranked.length)return {tipo:'incerto',casos:[],perguntas:questions,aviso:'Não encontrei uma correspondência suficientemente específica. Não vou inventar diagnóstico nem sugerir temperaturas ou comandos.'};
 const top=ranked[0].n;const matches=ranked.filter(x=>x.n>=Math.max(5,top-4)).slice(0,3).map(x=>x.c);
 return withEvidence({tipo:'casos',casos:matches,perguntas:questions,aviso:'Correspondências por sintomas, não probabilidades nem diagnóstico confirmado. Faça uma checagem discriminante antes de alterar um parâmetro por vez.'});
}
export function listar(db, termo='',categoria='Todos'){const q=norm(termo);return db.cases.filter(c=>(categoria==='Todos'||c.categoria===categoria)&&(!q||norm([c.titulo,c.categoria,...c.aliases].join(' ')).includes(q)||score(q,c).n>=5));}
export function validarSeed(db){if(db.schema!=='mesa3d.bestiario.fdm.v1'||!Array.isArray(db.cases)||new Set(db.cases.map(x=>x.id)).size!==db.cases.length||db.cases.some(c=>!c.titulo||!c.aliases?.length||!c.causas?.length||!c.checagens?.length||!c.correcoes?.length||!c.fontes?.length||c.fontes.some(f=>!f.startsWith('https://')||!db.fontes?.[f])))throw Error('Base de conhecimento inválida');return db;}

