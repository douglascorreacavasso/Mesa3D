export function openFirmwareCatalog({janela,api,preview=false,returnToLibrary=null}){
 const fields=[['modelo','Modelo comercial',['BLU-3 V2','BlueR V2','BlueR V3','BLU-3']],
 ['placa','Placa física',['MKS Robin Nano V1.2','MKS Robin Nano V1.3']],
 ['mcu','Chip da placa',['STM32F103VET6','STM32F407VET6']],
 ['drivers_xy','Drivers X/Y',['2xTMC2225-SA','2xTMC2208']],
 ['drivers_ze','Drivers Z/E',['2xA4988','2xTMC2208']],
 ['display','Tela',['MKS Robin TFT35 FSMC']]];
 const origins=[['desconhecido','Não identificado'],['foto_legivel','Rótulo legível em foto'],['documentacao_fabricante','Documento fabricante'],['relato_operador','Relato do operador'],['inferido','Inferência (cor/passos)']];
 const form=fields.map(([id,label,values])=>`<label>${label}<select id="fcV_${id}"><option value="">Selecione</option>${values.map(x=>'<option>'+x+'</option>').join('')}</select><select id="fcE_${id}" aria-label="Origem da evidência ${label}">${origins.map(([v,t])=>'<option value="'+v+'">'+t+'</option>').join('')}</select></label>`).join('');
 const c=janela('Catálogo de firmware · identificação física',`${returnToLibrary?'<button id="fcBack" type="button">← Voltar à biblioteca</button>':''}<p>Informe os rótulos reais. Nome comercial, cor do dissipador e resposta USB não comprovam placa ou driver. Nenhum firmware é instalado nesta tela.</p><div>${form}</div><button id="fcEvaluate">Avaliar correspondência</button><p id="fcStatus" role="status" aria-live="polite"></p><div id="fcPackages"></div><p>Referências: fabricante TwoTrees, Makerbase e configuração-fonte Marlin; download comunitário não é firmware original certificado.</p>`);
 const by=id=>c.querySelector('#'+id);
 if(returnToLibrary)by('fcBack').onclick=returnToLibrary;
 const state={busy:false,evidence:null};
 const put=(parent,tag,value)=>{const el=document.createElement(tag);el.textContent=value;parent.append(el);return el;};
 const show=result=>{
  const holder=by('fcPackages');holder.replaceChildren();
  for(const p of result.pacotes){
   const card=put(holder,'section','');put(card,'h4',p.placa+' · '+p.mcu);
   put(card,'p',p.drivers_xy+' / '+p.drivers_ze+' · '+p.display);
   put(card,'p','Estado: '+p.estado+' · NÃO HOMOLOGADO');put(card,'p','Divergências: '+(p.divergencias.join(', ')||'nenhuma declarada'));
   put(card,'p','Inferências: '+(p.inferencias.join(', ')||'nenhuma')+' · pendências: '+(p.pendencias.join(', ')||'nenhuma'));
   put(card,'p','SHA256 ZIP: '+p.zip_sha256);
   const btn=put(card,'button','Baixar pacote completo para inspeção');btn.disabled=preview||!p.download_inspecao_permitido;
   btn.onclick=async()=>{
    if(state.busy||!confirm('Autoriza baixar o pacote comunitário indicado apenas para a pasta de inspeção? Nenhum flash ou instalação será realizado.'))return;
    state.busy=true;btn.disabled=true;by('fcStatus').textContent='Baixando e verificando ZIP, binário, assets e CRC…';
    try{const r=await api('/api/firmware/catalogo/download',{confirmado:true,somente_inspecao:true,pacote:p.id,evidencias:state.evidence});by('fcStatus').textContent='Arquivo verificado, apenas inspeção: '+r.arquivo;}
    catch(e){by('fcStatus').textContent='Download interrompido: '+e.message;}finally{state.busy=false;btn.disabled=false;}
   }
  }
  for(const limitation of result.limitacoes)put(holder,'p',limitation);
 };
 by('fcEvaluate').onclick=async()=>{
  if(preview){by('fcStatus').textContent='Prévia: nenhuma consulta ou download.';return;}
  if(state.busy)return;
  state.evidence=Object.fromEntries(fields.map(([id])=>[id,{valor:by('fcV_'+id).value,origem:by('fcE_'+id).value}]));
  try{show(await api('/api/firmware/catalogo',{evidencias:state.evidence}));by('fcStatus').textContent='Evidências declaradas classificadas; verificação física continua necessária.';}
  catch(e){by('fcStatus').textContent=e.message;}
 };
}
