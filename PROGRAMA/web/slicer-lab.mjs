/* Offline comparison of internal slicers; never produces a sendable G-code file. */
export function openSlicerLab({janela,api,getPieces,preview=false}){
 const c=janela('Bancada experimental de fatiadores',`<p>Compara a mesma geometria de bancada e parâmetros de referência. Não usa sua conexão USB, não altera perfil, não exporta G-code físico. Moldura física somente pelo cartão dedicado, com validação pós-flash XYZ/fluxo. Compatibilidade física permanece pendente.</p><div id="slStatus" role="status" aria-live="polite"></div><div id="slEngines"></div><label>Altura de camada de referência (mm) <input id="slLayer" type="number" value=".2" min=".1" max=".32" step=".01"></label><label><input type="checkbox" id="slConservative"> Testar também variante SCAN3D de trajetos conservadores (experimental, padrão preservado)</label><button id="slRun">Comparar a geometria atualmente na bancada</button><progress id="slProgress" hidden></progress><div id="slResults"></div><p>Tempo é processamento de laboratório, não duração de impressão. Viagens, retrações e extrusão são métricas estáticas; não comprovam resultado físico.</p>`);
 const q=id=>c.querySelector('#'+id);let busy=false;
 const active=()=>c.isConnected&&q('slStatus')!==null;
 const node=(tag,text,holder)=>{const e=document.createElement(tag);e.textContent=text;holder.append(e);return e;};
 function showStatus(data){if(!active())return;const root=q('slEngines');root.replaceChildren();const status=Object.fromEntries((data?.componentes_experimentais||[]).map(x=>[x.motor,x]));
 for(const name of ['SCAN3D','PrusaSlicer','OrcaSlicer','CuraEngine']){
  const s=status[name]||{};
  node('p',name+': '+(s.materializado===true&&s.integridade_verificada===true?'Componente materializado e integridade verificada':s.materializado===true?'Materializado, verificação pendente':s.erro?'Preparação pendente / integridade não confirmada':(name==='OrcaSlicer'||name==='CuraEngine'?'Preparação pendente':'Disponibilidade será confirmada pela execução de laboratório')),root);
 }}
 async function run(){
  if(busy||preview)return;const h=q('slLayer').valueAsNumber;if(!Number.isFinite(h)||h<.1||h>.32){q('slStatus').textContent='Altura fora de faixa.';return;}
  const pieces=getPieces();if(!pieces.length){q('slStatus').textContent='Adicione ao menos uma peça de teste à bancada.';return;}
  busy=true;q('slRun').disabled=true;q('slProgress').hidden=false;q('slStatus').textContent='Processando motores internos, aguarde. Nenhum envio à máquina.';
  try{
   const r=await api('/api/pesquisa/bancada',{pecas:pieces,altura_camada:h,otimizar_trajetos:q('slConservative').checked});
   if(!active())return;const result=q('slResults');result.replaceChildren();
   for(const row of r.resultados||[]){const sec=node('section','',result);node('h4',row.motor+(row.variante?' · '+row.variante:''),sec);node('p',row.erro||('Pré-checagem estática: '+(row.candidato_estatico?'aprovada':'não aprovada')+' · '+(row.segundos_lab??'—')+' s de processamento'),sec);
    if(row.metricas)node('pre',JSON.stringify(row.metricas,null,2),sec);node('p','Validação física pendente; envio bloqueado nesta bancada.',sec);}
   if(r.recibo)node('p','Recibo local: '+(typeof r.recibo==='string'?r.recibo:JSON.stringify(r.recibo)),result);
   q('slStatus').textContent='Comparação concluída. Resultados estáticos, nenhuma impressão.';
  }catch(e){if(active())q('slStatus').textContent='Laboratório interrompido: '+String(e.message||e);}
  finally{busy=false;if(active()){q('slRun').disabled=false;q('slProgress').hidden=true;}}
 }
 q('slRun').onclick=run;
 if(preview){q('slRun').disabled=true;q('slStatus').textContent='Demonstração sem execução de motores.';}
 else {q('slStatus').textContent='Verificando componentes internos e inventário…';api('/api/pesquisa/fatiadores').then(d=>{showStatus(d);if(active())q('slStatus').textContent='Catálogo consultado; nenhuma execução iniciada.';}).catch(e=>{if(active())q('slStatus').textContent='Não foi possível consultar catálogo: '+e.message;});}
}
