import assert from 'node:assert/strict';import fs from 'node:fs';import {consultar,validarSeed,listar} from './bestiario-core.mjs';const db=validarSeed(JSON.parse(fs.readFileSync(new URL('./bestiario-fdm.json',import.meta.url),'utf8')));
const samples=[
['O bico está alto e o filamento enrola','z-alto'],
['O bico fica raspando a mesa e rasgou o papel','z-baixo','critico'],
['A peça arrancou tapete quando tirei fria','z-baixo','critico'],
['Pequena pecinha derreteu pros lados quando chegou na ponta','tempo-camada'],
['Aumentei o fluxo mas 120% não resolveu, falta material','fluxo-baixo'],
['O motor do extrusor estala sem parar','extrusor-estala'],
['PLA dentro de cabine fechada para depois de minutos','heat-creep'],
['Parece parada inicial esperando aquecer M109','pausa-termica'],
['OctoPrint perdeu COM3, line number e timeout','serial'],
['Thermal runaway no hotend','thermal-runaway','critico'],
['Cheiro de queimado e faísca na fonte','fumaça','critico'],
['TPU flexível enrola extrusor','flex'],
['PETG grudou demais no vidro','adesao-excessiva','critico'],
['A posição está errada; homing fail','homing','critico'],
['Minha peça ficou com buracos topo','tops'],
['A camada formou degrau lateral','layer-shift'],
['O suporte não sai e deixou marca suporte','suporte-rugoso'],
['G-code desconhecido fora da mesa','gcode-limites','critico'],
['Como funciona extrusão volumétrica M200','gcode-volume'],
['STL com faces invertidas e malha aberta','malha'],
['a impressora não funciona sei lá','', 'incerto'],
['Qual é a capital da França?','','incerto'],
['<img src=x onerror=alert(1)>','','incerto'],
['G-code fim impressão bolinha final','fim-impressao'],
['O botão parar não responde, não para','parada','critico'],
['Queda energia durante a impressão','energia','critico'],
['Ponte caiu no vão e deixou fio pendurado','pontes'],
['Filamento úmido, bolhas e estalos no material','umidade'],
];
let passed=0;for(const [q,id,type] of samples){const r=consultar(db,q);const ids=r.casos.map(c=>c.id);console.log(q,':',r.tipo,ids.join(','));if(type)assert.equal(r.tipo,type);if(id)assert.ok(ids.includes(id),q+' -> '+ids);assert.ok(r.aviso);passed++}
assert.equal(db.cases.length,61);assert.ok(Object.keys(db.fontes).length>=55);assert.ok(listar(db,'Conveyor').length===0);assert.ok(listar(db,'TPU').some(c=>c.id==='flex'));
assert.equal(consultar(db,'PETG','raspando a mesa').tipo,'critico');assert.ok(consultar(db,'na primeira camada','filamento enrola').casos.some(c=>c.id==='z-alto'));passed+=2;
console.log('PASS '+passed+' consultas inéditas, '+db.cases.length+' casos e '+Object.keys(db.fontes).length+' fontes');

