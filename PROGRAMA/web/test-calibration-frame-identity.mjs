import assert from 'node:assert/strict';
import {isCalibrationFrame,calibrationLabel} from './calibration-frame-identity.mjs';
for(const x of ['moldura20.stl','20270101_120000_moldura-20.gcode','moldura_conectada','moldura_teste','economica20-20mm','contorno20','moldura_de_calibração','moldura20-custom'])assert.equal(calibrationLabel(x),true);
for(const x of ['GEAR BALL B única com contorno quadrado20mm','GEAR_B_contorno20','gear ball moldura20 custom','gear moldura20mm'])assert.equal(isCalibrationFrame('; printing object '+x,x),false);
for(const x of ['; Mesa3D - moldura20 20 x 20 x 0.40 mm','; printing object moldura20.stl','; MESA3D_CALIBRATION_FRAME','; object name: contorno20.gcode'])assert.equal(isCalibrationFrame(x,'gear'),true);
assert.equal(isCalibrationFrame('; filler\n'.repeat(30000)+'; Mesa3D - moldura 20 x 20 x 0.40 mm'),true);
console.log('17 identity fixtures passed (no hardware).');
