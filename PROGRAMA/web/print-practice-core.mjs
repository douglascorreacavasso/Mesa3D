// Mesa3D R4 - Orientacao consultiva; nao controla equipamento nem altera perfil.
export const MATERIALS = Object.freeze({
  PLA:{nozzle:[190,230],bed:[0,60],preferred:'PEI lisa ou acetinada',alternate:'Vidro próprio limpo; fita de pintura apropriada ao calor, sobretudo em mesa fria; cola bastão compatível.',risk:'Evite temperatura excessiva e primeira camada esmagada.'},
  PETG:{nozzle:[230,250],bed:[70,90],preferred:'PEI texturizada ou acetinada',alternate:'Vidro próprio somente com barreira de separação compatível; não imprimir diretamente em vidro ou PEI lisa sem conferir compatibilidade.',risk:'Pode arrancar revestimento ou vidro pela aderência excessiva.'},
  ABS:{nozzle:[240,260],bed:[80,110],preferred:'PEI compatível com camada fina separadora',alternate:'Vidro próprio intacto com separador compatível; fita Kapton apropriada sobre base plana firme.',risk:'Ventilação/exaustão adequada; evite correntes de ar; confira capacidade térmica da mesa e do hotend.'},
  ASA:{nozzle:[250,270],bed:[90,110],preferred:'PEI compatível com separador',alternate:'Vidro próprio com separador compatível; outras superfícies somente se especificadas pelo material.',risk:'Emissões e empenamento; use ventilação e controle térmico. Pode exceder limites de impressoras abertas.'},
  TPU:{nozzle:[210,250],bed:[30,75],preferred:'PEI texturizada adequada a flexíveis',alternate:'Kapton ou separador compatível; não use vidro nu quando houver risco de fusão.',risk:'Velocidade baixa e alimentação desobstruída; a dureza e o fabricante alteram as faixas.'},
  PA:{nozzle:[240,290],bed:[70,110],preferred:'Superfície própria para PA/Nylon',alternate:'Adesivo específico para nylon em base compatível; evite improvisar com papel ou fita comum.',risk:'Material higroscópico; seque conforme etiqueta; pode exceder limites do hotend e da mesa.'}
});
export const SURFACES=Object.freeze({
 pei:'PEI lisa, texturizada ou acetinada: escolha conforme o filamento; não confundir as variantes.',
 glass:'Vidro de impressão plano, intacto, fixado e adequado à mesa aquecida; use separador compatível quando necessário.',
 kapton:'Fita de poliimida de alta temperatura (inclusive adesivo); base íntegra e plana, sem emendas altas ou bolhas.',
 painter:'Fita crepe de pintura apropriada: opção principalmente para PLA; não presumir resistência para ABS/ASA.',
 damaged:'Tapete rasgado, solto, empenado ou resíduo saliente: interrompa e substitua/remova conforme a construção da mesa.',
 paper:'Papel/cartolina soltos e fita isolante comum de PVC: não utilizar como superfície de impressão aquecida.',
 unknown:'Material da superfície não identificado: confirme antes de aquecer ou imprimir.'
});
export const SOURCES=[
 ['Guia de materiais e superfícies','https://help.prusa3d.com/filament-material-guide'],
 ['Primeira camada e adesão','https://help.prusa3d.com/article/first-layer-issues_1804'],
 ['Separação e preparação da superfície','https://help.prusa3d.com/article/print-surface-preparation_686951'],
 ['Relatos de usuários: ABS e fita','https://www.reddit.com/r/3Dprinting/comments/m1pnff/'],
 ['Relatos de usuários: fita de pintura','https://www.reddit.com/r/ender3v2/comments/139kc0q/'],
 ['Uso de fita e preparação de mesa','https://www.simplify3d.com/resources/print-quality-troubleshooting/not-sticking-to-the-bed/'],
 ['Ventilação e emissões','https://archive.cdc.gov/www_cdc_gov/niosh/newsroom/feature/2022print3D.html']
];
export function evaluate({material,surface,nozzleLimit,bedLimit}) {
 const m=MATERIALS[material];
 const number=x=>x!==''&&x!==null&&x!==undefined&&Number.isFinite(Number(x))&&Number(x)>=0;
 let alerts=[]; if(!m)alerts.push('Filamento desconhecido: conferir etiqueta; temperatura que flui não identifica o polímero.');
 if(!SURFACES[surface]||['damaged','paper','unknown'].includes(surface))alerts.push('Superfície não confirmada ou inadequada: não inicie.');
 if(m&&surface==='glass'&&['PETG','TPU'].includes(material))alerts.push('Risco de aderência excessiva ao vidro; confirmar separador apropriado.');
 if(m&&surface==='painter'&&material!=='PLA')alerts.push('Fita de papel não é opção confiável para este material.');
 if(!number(nozzleLimit)||!number(bedLimit))alerts.push('Confirme limites térmicos reais do bico e da mesa.');
 let nozzle=null,bed=null;
 if(m&&number(nozzleLimit)&&number(bedLimit)){
 nozzle=[m.nozzle[0],Math.min(m.nozzle[1],Number(nozzleLimit))];
 bed=[m.bed[0],Math.min(m.bed[1],Number(bedLimit))];
 if(nozzle[1]<nozzle[0]||bed[1]<bed[0])alerts.push('A faixa de referência excede a capacidade indicada. Não aquecer além dos limites.');
 if(nozzle[1]<nozzle[0])nozzle=null;
 if(bed[1]<bed[0])bed=null;
 }
 return {material:m??null,surface:SURFACES[surface]??SURFACES.unknown,nozzle,bed,alerts,scope:'Informativo. Não é aprovação física, perfil automático nem ajuste de firmware.'};
}
const parseArgs=line=>Object.fromEntries([...line.matchAll(/(?:^|\s)([XYZES])\s*([-+]?(?:\d+\.?\d*|\.\d+))/gi)].map(m=>[m[1].toUpperCase(),Number(m[2])]));
export function inspectGcode(text){
 if(typeof text!=='string'||text.length>8e6)throw Error('Arquivo inválido ou acima de 8 MB.');
 let pos={X:null,Y:null,Z:null,E:0},abs=true,eAbs=true,first=null,last=null,peak=null,finalZ=null,heat={nozzle:[],bed:[]},stationaryPrime=0,unknown=0,layerSeen=false,firstLayer=null,heatOff={nozzle:false,bed:false};
 for(const raw of text.split(/\r?\n/)){
 if(/^;\s*(LAYER_CHANGE|LAYER:)/i.test(raw))layerSeen=true;
 const line=raw.split(';')[0].trim();if(!line)continue;
 if(/^[A-Z_][A-Z_0-9]+(?:\s|$)/i.test(line)&&!/^([GMT]\d+|T\d+)(?:\s|$)/i.test(line)){unknown++;continue;}
 const cmd=line.match(/^([GM]\d+)\b/i)?.[1]?.toUpperCase(),a=parseArgs(line);
 if(cmd==='G90')abs=true; else if(cmd==='G91')abs=false;else if(cmd==='M82')eAbs=true;else if(cmd==='M83')eAbs=false;
 else if(cmd==='G28'){for(let k of ['X','Y','Z'])pos[k]=null;}
 else if(cmd==='G92'){for(let k of ['X','Y','Z','E'])if(k in a)pos[k]=a[k];}
 else if(['M104','M109','M140','M190'].includes(cmd)&&'S'in a){const key=['M104','M109'].includes(cmd)?'nozzle':'bed';heat[key].push(a.S);heatOff[key]=a.S===0;}
 else if(['G0','G1','G2','G3'].includes(cmd)){
  const prior={...pos};for(let k of ['X','Y','Z'])if(k in a)pos[k]=abs?a[k]:pos[k]===null?null:pos[k]+a[k];
  let de=0;if('E'in a){de=eAbs?a.E-pos.E:a.E;pos.E=eAbs?a.E:pos.E+a.E}
  const xy=('X'in a||'Y'in a)&&(prior.X!==pos.X||prior.Y!==pos.Y||cmd==='G2'||cmd==='G3');
  if(de>0&&xy&&pos.Z!==null){const r={z:pos.Z,x:pos.X,y:pos.Y};first??=r;last=r;peak=peak===null?pos.Z:Math.max(peak,pos.Z);if(layerSeen)firstLayer??=r;}
  if(de>0&&!xy&&first===null)stationaryPrime+=de;
  finalZ=pos.Z;
 }
 }
 const lift=last&&finalZ!==null?Math.round((finalZ-last.z)*1000)/1000:null;
 return {firstDeposition:first,firstModelLayer:firstLayer,lastDeposition:last,peakDepositionZ:peak,finalZ,lift,primeBeforeFirst:Math.round(stationaryPrime*1000)/1000,heat,heatOff,unknownCommands:unknown,scope:'Leitura estática aproximada. Não comprova folga física, fluxo, superfície ou segurança; macros e estados externos exigem revisão.'};
}
