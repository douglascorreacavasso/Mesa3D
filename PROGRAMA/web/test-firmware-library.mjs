import test from 'node:test';
import assert from 'node:assert/strict';
import {safeReportHref,deviceRows,openFirmwareLibrary} from './firmware-library-ui.mjs';

test('only exact local generated report paths allow download; no external or executable',()=>{
  const good='/saida/Firmware_Configuracoes/20261229T235959Z-abcdef123456/identidade.json';
  assert.equal(safeReportHref(good),true);
  for(const bad of ['https://example.org/firmware.bin','/saida/../secret.json',good.replace('identidade.json','x.gcode'),good.replace('identidade.json','flash.bin'),good+'?external=1'])
    assert.equal(safeReportHref(bad),false,bad);
});
test('exact firmware kept separate from model/physical revision/profile',()=>{
  const rows=deviceRows({conectada_fisicamente:true,porta:'COM7',firmware_declarado:'Robin_nano_v2.0.3.c',firmware_familia:'MKS Robin Nano',firmware_compatibilidade:'nao_homologada'});
  assert.equal(Object.fromEntries(rows)['Firmware declarado'],'Robin_nano_v2.0.3.c');
  assert.equal(Object.fromEntries(rows)['Modelo declarado'],'Não informado pelo firmware');
  assert.match(Object.fromEntries(rows)['Identidade física'],/não verificados/);
});
test('virtual and disconnected remain distinct',()=>{
  assert.match(Object.fromEntries(deviceRows({simulacao:true}))['Estado'],/Simulação/);
  assert.match(Object.fromEntries(deviceRows({}))['Estado'],/Nenhuma conexão física/);
});
class Element {
  constructor(){this.hidden=false;this.disabled=false;this.textContent='';this.children=[];this.handlers={};this.isConnected=true;}
  replaceChildren(...items){this.children=items;}
  append(...items){this.children.push(...items);}
  addEventListener(kind,cb){this.handlers[kind]=cb;}
  removeAttribute(){}
  fire(){return this.handlers.click?.();}
}
function fixture(){
  const ids=['fwStatus','fwProgress','fwRefresh','fwReview','fwCatalog','fwBackup','fwStopServer','fwDevice','fwProfile','fwBlocked','fwAppVersion','fwShutdownNote','fwRefs','fwInstall','fwExport','fwCopyApp','fwAboutType','fwAboutVersion','fwBoardNote','fwDriversNote','fwLanguage'];
  const map=Object.fromEntries(ids.map(id=>[id,new Element()]));
  const root=new Element();root.querySelector=x=>map[x.slice(1)];
  const body={querySelector:()=>root};
  return {map,root,doc:{createElement:()=>new Element(),createTextNode:text=>text},janela:()=>body};
}
const tick=()=>new Promise(r=>setImmediate(r));
const sample={sessao:'token',pode_capturar:true,dispositivo:{porta:'COM7',firmware_declarado:'Robin_nano_v2.0.3.c',conectada_fisicamente:true},
              mesa3d:{versao:'3.3B',pode_encerrar:false},referencias:[],bloqueio_firmware:'Não validado'};
test('opening library reads catalog only; explicit decline prevents backup',async()=>{
  const f=fixture(),calls=[];
  const lib=openFirmwareLibrary({...f,closeWindow:()=>{},reviewConnection:()=>{},api:async(...args)=>{calls.push(args);return sample},confirmAction:()=>false,preview:false});
  try{await tick();assert.deepEqual(calls,[['/api/instalacao/catalogo']]);assert.equal(f.map.fwInstall.disabled,true);
    await f.map.fwBackup.fire();assert.equal(calls.length,1);assert.equal(f.map.fwStopServer.disabled,true);}
  finally{lib.dispose();}
});
test('explicit consent sends fixed current port, session and boolean only',async()=>{
  const f=fixture(),calls=[];
  const lib=openFirmwareLibrary({...f,closeWindow:()=>{},reviewConnection:()=>{},api:async(...args)=>{
    calls.push(args);
    return args[0].endsWith('catalogo')?sample:{pasta:'local-export',arquivos:[]};
  },confirmAction:()=>true,preview:false});
  try{await tick();await f.map.fwBackup.fire();
    assert.deepEqual(calls,[['/api/instalacao/catalogo'],['/api/instalacao/backup_config',{porta:'COM7',sessao:'token',confirmado:true,observacoes:{}}]]);
    assert.equal(f.map.fwExport.hidden,false);assert.match(f.map.fwStatus.textContent,/Nenhuma configuração alterada/);}
  finally{lib.dispose();}
});
test('demo never contacts backend or enables firmware/backup',()=>{
  const f=fixture();
  const lib=openFirmwareLibrary({...f,closeWindow:()=>{},reviewConnection:()=>{},api:()=>assert.fail('No backend in demo'),confirmAction:()=>true,preview:true});
  assert.equal(f.map.fwInstall.disabled,true);assert.equal(f.map.fwBackup.disabled,true);lib.dispose();
});

test('library opens physical evidence catalog only on explicit request',async()=>{
 const f=fixture();let opened=0;const lib=openFirmwareLibrary({...f,closeWindow:()=>{},reviewConnection:()=>{},api:async()=>sample,confirmAction:()=>false,preview:false,openCatalog:()=>{opened++}});
 try{await tick();assert.equal(opened,0);assert.equal(f.map.fwCatalog.disabled,false);f.map.fwCatalog.fire();assert.equal(opened,1);assert.equal(f.map.fwInstall.disabled,true);}finally{lib.dispose();}
});
