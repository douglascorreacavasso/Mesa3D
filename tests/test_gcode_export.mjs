import {test} from 'node:test';
import assert from 'node:assert/strict';
import {webcrypto, createHash} from 'node:crypto';
import {saveGcode,saveCatalogStl} from '../PROGRAMA/web/gcode-export.mjs';
const text='; teste á\r\nG90\r\n';
const hash=createHash('sha256').update(text).digest('hex');
test('native verifies real backend receipt',async()=>{
  let requests=0;
  const r=await saveGcode(text,'moldura',{local:true,crypto:webcrypto,fetch:async(url,init)=>{
    requests++; assert.equal(url,'/api/exportar-gcode'); assert.equal(init.method,'POST');
    assert.deepEqual(JSON.parse(init.body),{nome:'moldura.gcode',texto_gcode:text,sha256:hash});
    return {ok:true,json:async()=>({ok:true,caminho:'C:/Users/test/Downloads/moldura (1).gcode',nome:'moldura (1).gcode',sha256:hash,bytes:Buffer.byteLength(text)})};
  }});
  assert.equal(requests,1); assert.equal(r.confirmed,true); assert.match(r.path,/moldura \(1\)/);
});
test('native failure cannot claim success or fall back',async()=>{
  for(const body of [{ok:false,erro:'sem permissão'},{ok:true,caminho:'x',sha256:'bad',bytes:0}]){
    await assert.rejects(saveGcode(text,'x',{local:true,crypto:webcrypto,fetch:async()=>({ok:body.ok,json:async()=>body})}),/permissão|confirmada/);
  }
});
test('experimental export blocked in both modes',async()=>{
  for(const local of [true,false])await assert.rejects(saveGcode('; MESA3D_SIMULACAO_NAO_IMPRIMIR\nG90','x',{local}),/bloqueada/);
});
test('browser request does not claim physical file',async()=>{
  let clicked=0; let anchor={click:()=>clicked++};
  const r=await saveGcode(text,'x',{local:false,document:{createElement:()=>anchor},URL:{createObjectURL:()=>'blob:test',revokeObjectURL:()=>{}}});
  assert.equal(clicked,1); assert.equal(anchor.download,'x.gcode'); assert.equal(r.confirmed,false);
});

test('all four STL IDs export originals without passing paths',async()=>{
  for(const id of ['labirinto','rolamento','piramide','cupula']){
    const r=await saveCatalogStl(id,{local:true,fetch:async(url,init)=>{
      assert.equal(url,'/api/exportar-stl-universal');
      assert.deepEqual(JSON.parse(init.body),{id});
      return {ok:true,json:async()=>({ok:true,id,caminho:'C:/Downloads/'+id+'.stl',nome:id+'.stl',sha256:hash,bytes:84})};
    }});
    assert.equal(r.confirmed,true);
  }
  await assert.rejects(saveCatalogStl('../labirinto',{local:true}),/quatro/);
  await assert.rejects(saveCatalogStl('moldura20',{local:true}),/quatro/);
});
test('STL native failure and browser no false success',async()=>{
  await assert.rejects(saveCatalogStl('labirinto',{local:true,fetch:async()=>({ok:true,json:async()=>({ok:true,id:'labirinto',bytes:0})})}),/confirmada/);
  const anchor={click(){}}; const r=await saveCatalogStl('cupula',{local:false,document:{createElement:()=>anchor}});
  assert.equal(anchor.href,'testes-universais/cupula.stl');assert.equal(r.confirmed,false);
});
