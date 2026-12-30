import { strict as assert } from 'node:assert';
import {parseDecimal,measurementFactor} from '../PROGRAMA/web/manip-core.mjs';
for(const [input,expected] of [['100.25',100.25],['100,25',100.25],['1.234,56',1234.56],['1,234.56',1234.56],['-1,2',-1.2],['.75',.75],[' 3,5 ',3.5],['abc',null],['1.2.3',null],['1,2.3',null],['Infinity',null],['1e3',null],['',null]])assert.equal(parseDecimal(input),expected,input);
assert.equal(measurementFactor(10,20),2);
for(const [d,r] of [[0,20],[1e-9,20],[NaN,20],[10,null],[10,0],[10,Infinity],[1,1e9]])assert.throws(()=>measurementFactor(d,r));
console.log('PASS 21 decimal/measurement cases');
