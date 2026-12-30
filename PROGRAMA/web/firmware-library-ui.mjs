// Internal native modal; no external navigation, flashing or settings replay.
const MARKUP = '<div class="fw-library" id="fwLibrary">'+
 '<p class="fw-intro">Instalação local da Mesa3D, identidade da impressora e cópias de configuração. Firmware da placa e aplicativo Windows são itens distintos.</p>'+
 '<div class="fw-progress"><progress id="fwProgress" aria-label="Progresso da biblioteca" hidden></progress><span id="fwStatus" role="status" aria-live="polite"></span></div>'+
 '<section class="fw-card"><h4>1 · Impressora conectada de verdade</h4><div id="fwDevice"></div><p id="fwProfile"></p>'+
 '<div class="botoes"><button id="fwRefresh">Atualizar identificação armazenada</button><button id="fwReview">Detectar / revisar conexão</button></div></section>'+
 '<section class="fw-card"><h4>2 · Copiar configurações atuais (somente leitura)</h4>'+
 '<p>Consulta <code>M115</code> e <code>M503</code> uma vez, na conexão física ociosa que você confirmar. Não envia movimento, aquecimento, gravação de EEPROM ou atualização.</p>'+
 '<p class="fw-warn">Isso não é dump da flash, cópia integral da EEPROM ou imagem restaurável de firmware. A Mesa3D não extrai o binário da MCU via serial, não contorna proteção e não reaplica os comandos do relatório.</p>'+
 '<details><summary>Observações manuais (opcionais, não comprovam compatibilidade)</summary><p>A tela Sobre pode mostrar rótulos configuráveis da marca; a declaração serial e a versão visual são evidências separadas.</p><div class="fw-observations"><label>Tipo na tela Sobre <input id="fwAboutType" maxlength="150"></label><label>Versão na tela Sobre <input id="fwAboutVersion" maxlength="150"></label><label>Placa/revisão (documento ou etiqueta) <input id="fwBoardNote" maxlength="150"></label><label>Drivers informados <input id="fwDriversNote" maxlength="150"></label></div></details>'+
 '<button id="fwBackup" class="principal" disabled>Salvar captura de configurações</button><div id="fwExport" hidden></div></section>'+
 '<section class="fw-card"><h4>3 · Biblioteca oficial de referências</h4><p id="fwBlocked" class="fw-warn"></p><div id="fwRefs" class="fw-grid"></div>'+
 '<details open><summary>O que falta verificar antes de qualquer firmware?</summary><ul><li>Modelo comercial exato pela etiqueta ou documento, independente do perfil selecionado.</li><li>Placa/revisão física, tipo de MCU, drivers e display conforme documentação oficial. Não abra equipamento energizado.</li><li>Pacote oficial destinado exatamente a essa variante, versão e integridade comprovadas; somente procedimento do fabricante, autorização separada e plano de recuperação.</li></ul></details>'+
 '<button id="fwCatalog" type="button">Avaliar compatibilidade por evidências físicas</button> <button disabled id="fwInstall">Instalar firmware — bloqueado</button><p class="fw-note">Não há pacote homologado para a combinação física atual. A biblioteca não baixa, grava, atualiza nem reinicia firmware automaticamente.</p><p id="fwLanguage" class="fw-note"></p></section>'+
 '<section class="fw-card"><h4>4 · Instalação / atualização do aplicativo Mesa3D</h4><p id="fwAppVersion"></p>'+
 '<p>Para atualizar o aplicativo Windows, obtenha uma versão aprovada no repositório do projeto. Antes de instalar, conclua os trabalhos, salve a sua sessão e desconecte a impressora. Use o instalador oficial; não se trata de firmware da placa.</p>'+
 '<code id="fwAppSource">https://github.com/douglascorreacavasso/Mesa3D</code><div class="botoes"><button id="fwCopyApp">Copiar endereço oficial</button><button id="fwStopServer" disabled>Encerrar servidor local para atualizar</button></div><p id="fwShutdownNote"></p></section></div>';

export function safeReportHref(href) {
  return typeof href==='string' && /^\/saida\/Firmware_Configuracoes\/\d{8}T\d{6}Z-[a-f0-9]{12}\/(?:identidade\.json|configuracao_M503\.txt|LEIA_ME\.txt|manifesto\.json)$/.test(href);
}
export function deviceRows(device={}) {
  const x=device;
  return [
    ['Estado', x.conectada_fisicamente ? (x.ocupada?'Conexão física ocupada':'Conexão física estabelecida') : x.simulacao ? 'Simulação virtual; não é equipamento físico' : 'Nenhuma conexão física estabelecida'],
    ['Porta', x.porta||'Não informada'],
    ['Firmware declarado', x.firmware_declarado||'Não confirmado na sessão atual'],
    ['Família (não é revisão de placa)', x.firmware_familia||'Não identificada'],
    ['Modelo declarado', x.modelo_declarado||'Não informado pelo firmware'],
    ['Identidade física', 'Modelo físico, placa/revisão, MCU, drivers e display ainda não verificados'],
    ['Compatibilidade ativa', x.firmware_compatibilidade||'Não homologada'],
  ];
}
export function openFirmwareLibrary({janela, closeWindow, api, reviewConnection, preview=false, profile='', confirmAction=window.confirm.bind(window), doc=document, openCatalog=null}) {
  let alive=true, busy=false, snapshot=null, serverStopped=false;
  const body=janela('Instalação · biblioteca de firmware e configurações',MARKUP,()=>{alive=false;});
  const root=body.querySelector('#fwLibrary');
  const el=id=>root.querySelector('#'+id);
  const active=()=>alive && root.isConnected!==false;
  const status=el('fwStatus'), progress=el('fwProgress');
  function message(text,done=false) {
    if(!active())return;
    status.textContent=text;progress.hidden=done;
    if(!done)progress.removeAttribute('value');
  }
  function setBusy(value) {
    busy=value;if(!active())return;
    el('fwRefresh').disabled=value||preview||serverStopped;
    el('fwReview').disabled=value||preview||serverStopped;
    el('fwCatalog').disabled=value||preview||serverStopped||typeof openCatalog!=='function';
    el('fwBackup').disabled=value||preview||serverStopped||!snapshot?.pode_capturar;
    el('fwStopServer').disabled=value||preview||serverStopped||!snapshot?.mesa3d?.pode_encerrar;
  }
  function paragraph(label,value) {
    const p=doc.createElement('p'),strong=doc.createElement('strong');
    strong.textContent=label+': ';p.append(strong,doc.createTextNode(String(value)));
    return p;
  }
  async function copy(text) {
    try{
      if(typeof navigator==='undefined'||!navigator.clipboard?.writeText)throw Error('Clipboard indisponível');
      await navigator.clipboard.writeText(text);
      message('Endereço ou caminho copiado.',true);
    }catch(_){message('Copie manualmente o texto visível.',true);}
  }
  function render(data) {
    if(!active())return;
    snapshot=data;
    const device=el('fwDevice');device.replaceChildren(...deviceRows(data.dispositivo).map(([label,value])=>paragraph(label,value)));
    el('fwProfile').textContent='Perfil da bancada (apenas referência, não identificação): '+(profile||'não selecionado.');
    el('fwBlocked').textContent=data.bloqueio_firmware||'Nenhum pacote oficial validado.';
    el('fwLanguage').textContent='Idioma do painel: '+(data.idioma_painel?.nota||'Português não confirmado; consulte o menu e o fabricante do equipamento.');
    el('fwAppVersion').textContent='Versão do aplicativo local: '+(data.mesa3d?.versao||'Não informada');
    el('fwShutdownNote').textContent=data.mesa3d?.pode_encerrar?'Servidor ocioso e desconectado. O encerramento é opcional e exige confirmação.':'Encerre os trabalhos e desconecte antes de atualizar o aplicativo.';
    const refs=el('fwRefs');refs.replaceChildren();
    for(const ref of data.referencias||[]) {
      const card=doc.createElement('article');card.className='fw-reference';
      const heading=doc.createElement('h5');heading.textContent=String(ref.titulo||'Referência');
      const scope=paragraph('Escopo',ref.escopo||'Referência de fabricante');
      const reason=paragraph('Não validado',ref.motivo||'Sem combinação física comprovada');
      const url=doc.createElement('code');url.textContent=String(ref.url||'');
      const button=doc.createElement('button');button.type='button';button.textContent='Copiar referência oficial';
      button.addEventListener('click',()=>copy(String(ref.url||'')));
      card.append(heading,scope,reason,url,button);
      refs.append(card);
    }
    // No UI route to flash or program arbitrary firmware.
    el('fwInstall').disabled=true;
  }
  async function refresh(){
    if(busy||preview||serverStopped)return;
    setBusy(true);message('Lendo o estado da conexão já existente (sem abrir portas)…');
    try{const data=await api('/api/instalacao/catalogo');if(!active())return;render(data);message('Biblioteca carregada. Nenhum comando foi enviado.',true);}
    catch(error){snapshot=null;message('Não foi possível ler a biblioteca: '+String(error?.message||error),true);}
    finally{setBusy(false);}
  }
  function renderCapture(result){
    if(!active())return;
    const target=el('fwExport');target.hidden=false;target.replaceChildren();
    target.append(paragraph('Pasta local',result.pasta||'Não informada'),
                  paragraph('Tipo','Relatório de configuração, não backup de flash/restaurável.'));
    const path=doc.createElement('code');path.textContent=String(result.pasta||'');target.append(path);
    const copyPath=doc.createElement('button');copyPath.type='button';copyPath.textContent='Copiar caminho da pasta';
    copyPath.addEventListener('click',()=>copy(String(result.pasta||'')));target.append(copyPath);
    const files=doc.createElement('ul');
    for(const file of result.arquivos||[]){
      if(!safeReportHref(file.href))continue;
      const li=doc.createElement('li'),a=doc.createElement('a');
      a.textContent=String(file.nome);a.href=file.href;a.download=String(file.nome);
      const sha=doc.createElement('code');sha.textContent=' SHA-256: '+String(file.sha256||'');
      li.append(a,sha);files.append(li);
    }
    target.append(files);
  }
  el('fwRefresh').addEventListener('click',refresh);
  el('fwReview').addEventListener('click',()=>{if(!busy&&!preview&&!serverStopped){closeWindow();reviewConnection();}});
  el('fwCatalog').addEventListener('click',()=>{if(!busy&&!preview&&!serverStopped&&typeof openCatalog==='function')openCatalog();});
  el('fwBackup').addEventListener('click',async()=>{
    if(busy||preview||serverStopped||!snapshot?.pode_capturar)return;
    const port=snapshot.dispositivo.porta, session=snapshot.sessao;
    if(!confirmAction('Autoriza SOMENTE leitura M115 e M503 da conexão física '+port+'? Confirme que está ociosa. A captura não é imagem de firmware nem restauração.'))return;
    setBusy(true);message('Consultando M115 e M503 e verificando a cópia local. Aguarde a resposta real…');
    try{
      const observacoes=Object.fromEntries([['tipo_sobre','fwAboutType'],['versao_sobre','fwAboutVersion'],['placa_informada','fwBoardNote'],['drivers_informados','fwDriversNote']].map(([k,id])=>[k,String(el(id).value||'').trim()]).filter(([,value])=>value));
      const result=await api('/api/instalacao/backup_config',{porta:port,sessao:session,confirmado:true,observacoes});
      if(!active())return;renderCapture(result);
      message('Captura concluída: arquivos e manifesto de integridade salvos na pasta local. Nenhuma configuração alterada.',true);
    }catch(error){message('Captura não concluída: '+String(error?.message||error),true);}
    finally{setBusy(false);}
  });
  el('fwCopyApp').addEventListener('click',()=>copy('https://github.com/douglascorreacavasso/Mesa3D'));
  el('fwStopServer').addEventListener('click',async()=>{
    if(busy||preview||serverStopped||!snapshot?.mesa3d?.pode_encerrar)return;
    if(!confirmAction('Encerrar o servidor local da Mesa3D para atualizar o aplicativo? Confirme que a sessão foi salva e a impressora está desconectada.'))return;
    setBusy(true);message('Solicitando encerramento seguro do servidor local…');
    try{
      await api('/api/encerrar',{});serverStopped=true;
      message('Encerramento solicitado. Feche a janela da Mesa3D antes de executar o instalador aprovado.',true);
    }catch(error){message('Servidor não encerrado: '+String(error?.message||error),true);}
    finally{setBusy(false);}
  });
  if(preview){
    render({dispositivo:{},mesa3d:{versao:'Demonstração web'},bloqueio_firmware:'Demonstração não acessa equipamentos nem instala firmware.'});
    message('Demonstração: instale o aplicativo local para usar a biblioteca física.',true);
    setBusy(false);
  }else refresh();
  return {refresh,dispose(){alive=false;}};
}
