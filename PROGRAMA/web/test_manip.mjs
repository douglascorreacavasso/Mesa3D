import assert from 'node:assert/strict';import {fitFactor,nextIndex,zoomDistance} from './manip-core.mjs';
let n=0;function test(label,f){f();console.log('PASS '+label);n++;}
test('peça pequena sem aumento',()=>assert.equal(fitFactor([20,20,20],[235,235,280]),1));
test('peça larga',()=>assert.equal(fitFactor([462,20,20],[235,235,280]),.5));
test('peça alta',()=>assert.equal(fitFactor([20,20,556],[235,235,280]),.5));
test('peça plana',()=>assert.equal(fitFactor([20,20,0],[235,235,280]),1));
test('dimensão inválida',()=>assert.throws(()=>fitFactor([NaN,20,20],[235,235,280])));
test('mesa inválida',()=>assert.throws(()=>fitFactor([20,20,20],[0,235,280])));
test('seleção inicial',()=>assert.equal(nextIndex(3,-1),0));
test('seleção circular',()=>assert.equal(nextIndex(3,2),0));
test('sem seleção disponível',()=>assert.equal(nextIndex(0,-1),-1));
test('zoom inferior',()=>assert.equal(zoomDistance(2,.8),2));
test('zoom superior',()=>assert.equal(zoomDistance(3500,1.25),3500));
test('zoom normal',()=>assert.equal(zoomDistance(100,.8),80));
test('zoom inválido',()=>assert.throws(()=>zoomDistance(0,1)));
console.log(`${n} verificações`);
