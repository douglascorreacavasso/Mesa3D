import {test} from 'node:test';
import assert from 'node:assert/strict';
import {recoveryLandmarks} from './printer-setup.mjs';
const sample=()=>({zs:[.2,.4],ext:{cam:[0,0,0,0,0,1],tipo:[1,1,1,1,8,1],x0:[10,30,30,10,0,100],y0:[10,10,30,30,0,100],x1:[30,30,10,10,200,101],y1:[10,30,30,10,200,100]}});
test('recovery excludes purge and other layers',()=>{const q=recoveryLandmarks(sample());assert.equal(q.z,.2);assert.equal(q.pontos.length,4);assert.ok(q.pontos.every(p=>p.xy.every(v=>v>=10&&v<=30)));});
test('recovery references are real endpoints',()=>{const q=recoveryLandmarks(sample());assert.ok(q.pontos.every(p=>[10,30].includes(p.xy[0])&&[10,30].includes(p.xy[1])));});
test('recovery refuses absent outer perimeter',()=>assert.throws(()=>recoveryLandmarks(sample(),1)));
test('recovery rejects invalid layer',()=>assert.throws(()=>recoveryLandmarks(sample(),3)));
test('recovery does not mutate preview',()=>{const d=sample(),s=JSON.stringify(d);recoveryLandmarks(d);assert.equal(JSON.stringify(d),s);});

test('recovery refuses collinear references',()=>{const d=sample();d.ext.y0.fill(10);d.ext.y1.fill(10);assert.throws(()=>recoveryLandmarks(d));});
