/* Post-flash manual survey; only fixed read operations can reach the server. */
export function openPostFlash({janela,api,preview=false,openFrame}){
 const c=janela('Perfil pós-flash · diagnóstico e centro físico',`<p>Depois de trocar o firmware, não confie nas dimensões nominais nem na posição informada isoladamente. A extrusão real continua não verificada: E em M92 é apenas configuração, não comprova alimentação. Este assistente não move, aquece, grava EEPROM, altera firmware ou imprime.</p>
 <button id="pfRead">Ler configuração atual (M115, M503, M114, M119, M105, M211)</button><progress id="pfProgress" hidden></progress><p id="pfStatus" role="status" aria-live="polite"></p><pre id="pfResult" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre>
 <section id="pfSurvey" hidden><h4>Medir área útil e centro pela posição física</h4><p>Com bico/mesa frios (até 45 °C) e alvos zerados, use somente o painel da máquina. Não toque em partes aquecidas. Confirme homing seguro e mantenha o bico pelo menos 5 mm alto. Leve o bico a um ponto interno de cada canto e ao centro físico; não procure batentes. Pare se houver divergência ou risco. Meça com régua o espaçamento físico dos mesmos pontos.</p>
 <p id="pfPoint"></p><button id="pfRecord">Estou no ponto indicado, máquina parada — registrar M114</button><ol id="pfPoints"></ol>
 <fieldset id="pfMeasure" hidden><legend>Medidas físicas do retângulo observado</legend><label>Distância física esquerda–direita mm <input id="pfX" type="number" min="1" max="500" step=".1"></label><label>Distância física frente–fundo mm <input id="pfY" type="number" min="1" max="500" step=".1"></label><label>Altura útil Z verificada mm <input id="pfZ" type="number" min="40" max="1000" step=".1"></label><button id="pfValidate">Confirmar minhas medidas e avaliar</button></fieldset></section>
 <button id="pfFrame" hidden>Voltar à moldura com centro confirmado</button>`);
 const q=id=>c.querySelector('#'+id),names=['Frente esquerda','Frente direita','Fundo direita','Fundo esquerda','Centro físico'];
 let state=null,busy=false;const active=()=>c.isConnected&&q('pfResult')!==null;
 const render=s=>{if(!active())return;state=s;const con=s.configuracao; q('pfSurvey').hidden=!con;
 q('pfResult').textContent=con?JSON.stringify({porta:s.porta,baud:s.baud,firmware:con.identidade,passos_mm:con.passos,offset_logico:con.offset,nivelamento:con.nivelamento,limites_logicos:con.limites_logicos,posicao_logica:s.posicao_logica,fins_curso:s.fins_curso,temperatura:s.temperatura,area_logica:s.area_logica_mm,centro_logico:s.centro_logico_mm,medidas_fisicas:s.dimensoes_fisicas_mm,comparacao_passos:s.eixos,centro_coerente:s.centro_coerente,arquivo_observacao:s.arquivo_observacao},null,2):'Sem diagnóstico atual.';
 const pts=s.pontos||[];q('pfPoint').textContent=pts.length<5?'Ponto '+(pts.length+1)+'/5 · '+names[pts.length]:'Cinco posições registradas. Confirme as distâncias físicas.';
 q('pfPoints').replaceChildren(...pts.map(p=>{const x=document.createElement('li');x.textContent=p.nome+' — M114 '+p.logico_mm.join(', ')+' (lógico, observado pelo operador)';return x;}));
 q('pfRecord').disabled=pts.length>=5||s.estado!=='medicao';q('pfMeasure').hidden=pts.length!==5;q('pfFrame').hidden=s.estado!=='validada';
 if(s.estado==='divergente')q('pfStatus').textContent='Divergência: não exporte moldura. A estimativa de passos/mm é apenas diagnóstico; nada foi gravado.';
 else if(s.estado==='validada')q('pfStatus').textContent='Centro lógico associado ao centro físico observado e medidas coerentes. Não comprova nivelamento, fluxo ou homing futuro.';
 };
 async function act(payload){if(busy||preview)return;busy=true;q('pfProgress').hidden=false;q('pfStatus').textContent='Executando somente as leituras previstas…';try{const s=await api('/api/pos-flash/acao',payload);render(s);if(s.estado==='medicao')q('pfStatus').textContent='Leitura concluída; confira resultado e ponto físico.';}catch(e){if(active())q('pfStatus').textContent=String(e.message||e);}finally{busy=false;if(active())q('pfProgress').hidden=true;}}
 const action=(acao,extra={})=>act({acao,id:state?.id,rev:state?.rev,...extra});
 q('pfRead').onclick=()=>act({acao:'diagnosticar',confirmado:true});
 q('pfRecord').onclick=()=>action('registrar',{visual_confirmado:true});
 q('pfValidate').onclick=()=>action('validar',{medidas_confirmadas:true,medido_x:q('pfX').valueAsNumber,medido_y:q('pfY').valueAsNumber,altura_util:q('pfZ').valueAsNumber});
 q('pfFrame').onclick=()=>openFrame?.();
 if(preview){q('pfRead').disabled=true;q('pfStatus').textContent='Demonstração sem contato físico.';return;}
 api('/api/pos-flash/status').then(render).catch(e=>{if(active())q('pfStatus').textContent=e.message;});
}
