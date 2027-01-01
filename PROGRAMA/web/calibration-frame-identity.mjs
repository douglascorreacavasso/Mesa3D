// Recognition of reserved calibration identity; ordinary custom model dimensions are not identity.
export function calibrationLabel(value){
 const text=String(value||'').normalize('NFKD').replace(/[\u0300-\u036f]/g,'').toLowerCase().split(/[/\\]/).at(-1).trim().replace(/\.(?:gcode|gco|g|stl|obj|3mf)$/,'').replace(/^\d{8}_\d{6}_/,'');
 const words=text.replace(/[^a-z0-9]+/g,' ').split(' ');
 return (words.includes('calibracao')&&['moldura','contorno'].some(x=>words.includes(x)))||/^(?:moldura[ _-]*(?:20|conectada|teste|economica)|economica[ _-]*20|contorno[ _-]*20)(?:$|[^a-z0-9]|mm(?:$|[^a-z0-9])|x\d)/.test(text);
}
export function isCalibrationFrame(text,name=''){
 if(calibrationLabel(name))return true;
 if(typeof text!=='string')return false;
 return text.split('\n').some(line=>{
 if(!line.trimStart().startsWith(';'))return false;
 const c=line.trimStart().slice(1).trim();
 const m=/^(?:printing object|stop printing object|object(?: name)?|model|nome)\s*[:=]?\s+(.+)$/i.exec(c);
 return /^Mesa3D\s*-\s*(?:moldura(?:20)?|economica20)\s+\d+\s*x\s*\d+/i.test(c)||!!(m&&calibrationLabel(m[1]))||/^(?:MESA3D_CALIBRATION_FRAME|MESA3D_MOLDURA_POS_FLASH)\b/i.test(c)||calibrationLabel(c);
 });
}
