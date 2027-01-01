// Impressora 3D v2.0 · app.js (Claude, 07/12/2026; infraestrutura, fora do Nerael).
// Pedido do doug (07/12): "fazer mimetismo com o PrusaSlicer 2.9.5 ... depois acrescentar as funcionalidades extras ... especializado
// principalmente na minha impressora". Aqui: abas Preparar / Visualização / Configurações, barra de cima, ferramentas da esquerda
// (mover, escala, rotacionar, colocar em uma face, cortar, medir), lista de objetos, manipulação, informação, fatiar e exportar;
// e os extras da BLU-3 (peças de teste, nivelar, USB, conferir G-code, comparar com o PrusaSlicer, continuar de onde parou...).
import * as THREE from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';
import * as MA from './malha.js';
import * as GC from './gcode.js';
import {recoveryContours,contourLandmarks,assessRecoveryAlignment,recoveryHeight,reconstructRecovery,previewRecoveryEnvelope,recoveryVirtualPose,recoveryDigest,recoveryIdentity,compareRecoveryContinuation} from './printer-setup.mjs';
import * as CF from './config.js';
import * as RI from './regioes-ui.js';
import {fitFactor,nextIndex,zoomDistance,referenceFactor,scaleAssembly,parseDecimal,measurementFactor,uniformReferencePlan} from './manip-core.mjs';
import {readDimensionState,planDimensionEdit,applyDimensionPlan,scaleByFactor,verifiedDimensionStl} from './dimension-scale.mjs';
import {captureCage,handleDescriptor,planCage,previewCage,restoreCage,prepareCageCommit,applyCageCommit,cageGroup,resizeCageHandles,disposeCage} from './scale-cage.mjs';
import {openRepair} from './mesh-repair-ui.mjs';
import {mountToolRailHints} from './tool-rail-layout.mjs';
import {precisionMeasureMarkup,mountPrecisionMeasure,precisionPlacementMarkup,mountPrecisionPlacement} from './precision-tools-ui.mjs';
import {generateConnectors,connectExistingParts,connectorSectionOutline,matchConnectorFaces} from './connectors-core.mjs';
import {assemblyMotionPose} from './connector-motion.mjs';
import {startCollisionTask} from './connector-collision-worker.mjs';
import {mountConnectorPreview} from './connector-preview-ui.mjs';
import {mountTestGallery} from './test-gallery.mjs';
import {connectorFrame,extremePlane,suggestConnectorFaces} from './connector-plane.mjs';
import {validAssembly,classifyLink,assemblyReport,assemblyManual,assemblyStepState,resolveAssemblyStepMotion,makeLinkTrajectory,transformLinkTrajectory,planAssemblySequence,planGroupJoin,protectJoinFace} from './assembly-core.mjs';

import {mountDetection, requestInventory} from './printer-discovery.mjs';
import {extraCompatibility} from './printer-extra-compat.mjs';
import {openQualification} from './robin-qualification-ui.mjs';
import {mountInternalPages} from './internal-pages.mjs';
import {openBedCalibration} from './bed-calibration.mjs';
import {openFirmwareLibrary} from './firmware-library-ui.mjs';
import {openFirmwareCatalog} from './firmware-catalog-ui.mjs';
import {openPostFlash} from './post-flash.mjs';
import {openSlicerLab} from './slicer-lab.mjs';
import {monitorMarkup,mountPrintMonitor} from './print-monitor-ui.mjs';
import {printMonitorState,acceptedSendReceipt} from './print-monitor-core.mjs';
import {usbProfileIdentity,profileReceiptStatus,makeProfileReceipt,profileKey,suggestedSavedPort,thermalSummary,thermalReview,materialReview} from './printer-profile-confirmation.mjs';

const SIM_MARK = "; MESA3D_SIMULACAO_NAO_IMPRIMIR";
const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const internalPages=mountInternalPages();
const fmt = (v, c = 2) => (v === undefined || v === null || isNaN(v) ? '—' : (Math.abs(v) < 0.5 * 10 ** -c ? 0 : Number(v)).toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c }));

// ================================================================= servidor, avisos e janelas
async function api(rota, corpo) {
  const r = await fetch(rota, corpo === undefined ? {} : { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(corpo) });
  const j = await r.json().catch(() => ({ erro: 'resposta inválida do programa' }));
  if (!r.ok || (j && j.erro && !Array.isArray(j))) throw new Error(j.erro || r.statusText);
  return j;
}
let tAviso;
function aviso(txt, erro = false, ms = 5000) {
  const a = $('#aviso');
  a.textContent = txt; a.className = erro ? 'erro' : ''; a.hidden = false;
  clearTimeout(tAviso); tAviso = setTimeout(() => (a.hidden = true), ms);
}
let aoFecharModal = null;
function janela(titulo, html, aoFechar) {
  if(aoFecharModal){const previous=aoFecharModal;aoFecharModal=null;previous();}
  $('#modal h3').textContent = titulo;
  const c = $('#modal .modal-corpo');
  c.innerHTML = html;
  $('#modal').hidden = false;
  aoFecharModal = aoFechar || null;
  return c;
}
function fecharJanela() { $('#modal').hidden = true; if (aoFecharModal) { const f = aoFecharModal; aoFecharModal = null; f(); } }
$('#modal .fechar').onclick = fecharJanela;
$('#modal').addEventListener('mousedown', e => { if (e.target.id === 'modal') fecharJanela(); });
function confirmar(titulo, html, rotuloSim = 'Sim') {
  return new Promise(res => {
    const c = janela(titulo, html + `<div class="botoes"><button class="principal" data-r="1">${rotuloSim}</button><button data-r="0">Cancelar</button></div>`, () => res(false));
    c.querySelectorAll('[data-r]').forEach(b => (b.onclick = () => { aoFecharModal = null; $('#modal').hidden = true; res(b.dataset.r === '1'); }));
  });
}

// ================================================================= estado
function readStorage(key){try{return localStorage.getItem(key);}catch{return null;}}
function writeStorage(key,value){try{localStorage.setItem(key,value);return true;}catch{return false;}}
function savedJSON(key,fallback){try{const v=JSON.parse(readStorage(key)||'null');return v??fallback;}catch{return fallback;}}
const savedProfiles=savedJSON('imp3d_meus_perfis',{});
const S = {
  perfis: null, sel: {}, meus: Object.fromEntries(['impressao','filamento','impressora'].map(t=>[t,Array.isArray(savedProfiles[t])?savedProfiles[t]:[]])),
  meuSel: { impressao: null, filamento: null, impressora: null },
  base: {}, aj: {}, nivel: +(readStorage('imp3d_nivel') || 1), aba: 'preparar', pagina: {},
  objetos: [], sel3d: null, selSet: new Set(), gizmo: null, fatiado: null, dados: null, vistaObj: null, conferencia: null, prontoParaFatiar: false,
  desfazer: [], refazer: [], copiado: null, proxId: 1, visTipos: GC.TIPOS.map(() => true), modoVista: 'tipo', apenasGcode: false,
};

// ================================================================= 3D: cena, mesa da BLU-3, câmera
const canvas = $('#tela3d'); canvas.tabIndex=0;
let renderer;
try{renderer=new THREE.WebGLRenderer({canvas,antialias:true});}catch(e){const p=$('#falha3d');p.hidden=false;p.textContent='WebGL indisponível: '+e.message;throw e;}
canvas.addEventListener('webglcontextlost',e=>{e.preventDefault();const p=$('#falha3d');p.hidden=false;p.textContent='Contexto gráfico perdido. Recarregue a bancada.';});
renderer.setPixelRatio(Math.min(2, devicePixelRatio));
const cena = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(40, 1, 0.5, 5000);
camera.up.set(0, 0, 1);
const controles = new OrbitControls(camera, canvas);
controles.mouseButtons = { LEFT: THREE.MOUSE.ROTATE, MIDDLE: THREE.MOUSE.PAN, RIGHT: THREE.MOUSE.ROTATE };
controles.enableDamping = false;
controles.zoomToCursor = true;
cena.add(new THREE.HemisphereLight(0xffffff, 0x404048, 1.6));
const sol = new THREE.DirectionalLight(0xffffff, 1.5); sol.position.set(-200, -300, 500); cena.add(sol);
const sol2 = new THREE.DirectionalLight(0xffffff, 0.5); sol2.position.set(300, 400, 200); cena.add(sol2);
let sujo = true;
const pedir = () => { sujo = true; };
controles.addEventListener('change', pedir);

const grupoMesa = new THREE.Group(), grupoObjetos = new THREE.Group(), grupoGizmo = new THREE.Group(), grupoMedida = new THREE.Group();
cena.add(grupoMesa, grupoObjetos, grupoGizmo, grupoMedida);
let MESA = [235, 235, 280];
// Precisão: medições consultivas e translações explícitas, sem tocar no fatiador.
let precisionMeasureController=null;
const precisionMeasureGroup=new THREE.Group(),precisionPlacementGroup=new THREE.Group();
function clearPrecisionGroup(group){
 for(const child of [...group.children]){
  group.remove(child);
  child.geometry?.dispose();
  if(Array.isArray(child.material))child.material.forEach(m=>m.dispose());else child.material?.dispose();
 }
 pedir();
}
function precisionStamp(mesh){
 return todosMeshes().includes(mesh)?referenceMeshStamp(mesh):null;
}
function precisionProjectHit(hit){
 const m=hit?.object,f=hit?.face,positions=m?.geometry?.getAttribute('position');
 if(!m||!f||!positions)return null;
 m.updateMatrixWorld(true);
 const vertices=[f.a,f.b,f.c].map(i=>new THREE.Vector3().fromBufferAttribute(positions,i).applyMatrix4(m.matrixWorld).toArray());
 return {query:hit.point.toArray(),vertices,edges:[[0,1],[1,2],[2,0]],faces:[[0,1,2]],target:m,stamp:precisionStamp(m)};
}
function drawPrecisionMeasure(points){
 clearPrecisionGroup(precisionMeasureGroup);
 if(precisionMeasureGroup.parent!==grupoMedida)grupoMedida.add(precisionMeasureGroup);
 const ps=points.map(p=>new THREE.Vector3(...p));
 // Marker size follows current camera distance, not fixed real-world 4 mm.
 for(const p of ps){
  const radius=Math.max(.03,Math.min(3,camera.position.distanceTo(p)*.003));
  const m=new THREE.Mesh(new THREE.SphereGeometry(radius,12,8),new THREE.MeshBasicMaterial({color:0xffd355,depthTest:false}));m.position.copy(p);m.renderOrder=15;precisionMeasureGroup.add(m);
 }
 if(ps.length>=2){
  const line=new THREE.Line(new THREE.BufferGeometry().setFromPoints(ps),new THREE.LineBasicMaterial({color:0xffd355,depthTest:false}));line.renderOrder=15;precisionMeasureGroup.add(line);
 }
 pedir();
}
function collectPrecisionPlacement(){
 const all=todosMeshes(),selection=selecionados(),selectedSet=new Set(selection),map=new Map();
 for(const m of all){
  const group=groupId(m.userData.editGroup),obj=m.userData.obj,key=group?'g:'+group:'m:'+obj.id+':'+obj.inst.indexOf(m);
  let x=map.get(key);
  if(!x){x={id:key,label:group?'Grupo '+obj.nome:obj.nome,members:[],box:new THREE.Box3(),selected:false};map.set(key,x);}
  x.members.push(m);x.box.union(caixaMundo(m));x.selected=x.selected||selectedSet.has(m);
 }
 const units=[...map.values()];
 // Linked assembly geometry remains valid; this candidate cannot safely edit part positioning as a partial assembly.
 if(units.some(x=>x.selected&&x.members.some(m=>m.userData.obj.assembly)))throw Error('Montagem vinculada: use as ferramentas próprias da montagem; revisão de alinhamento não homologada.');
 if(units.some(x=>x.selected&&x.members.some(m=>!selectedSet.has(m))))throw Error('Seleção parcial de grupo. Selecione a unidade inteira.');
 const boxes=units.map(x=>({id:x.id,label:x.label,min:x.box.min.toArray(),max:x.box.max.toArray()}));
 const selected=boxes.filter(x=>map.get(x.id).selected);
 const stamp=JSON.stringify({bed:MESA,units:units.map(x=>({id:x.id,selected:x.selected,members:x.members.map(precisionStamp)}))});
 return {boxes,selected,bed:MESA.slice(),stamp,units:map};
}
function drawPrecisionPlacement(boxes,warningIds){
 clearPrecisionGroup(precisionPlacementGroup);
 if(precisionPlacementGroup.parent!==grupoMedida)grupoMedida.add(precisionPlacementGroup);
 for(const r of boxes){
  const box=new THREE.Box3(new THREE.Vector3(...r.min),new THREE.Vector3(...r.max));
  const helper=new THREE.Box3Helper(box,warningIds.has(r.id)?0xff6868:0x42ffbb);helper.material.depthTest=false;helper.renderOrder=16;precisionPlacementGroup.add(helper);
 }
 pedir();
}
function abrirPrecisionPlacement(){
 if(!selecionados().length)return aviso('Selecione as peças na mesa primeiro.',true);
 if(S.gizmo)escolherGizmo(S.gizmo);
 let session=null;
 try{
  collectPrecisionPlacement();
  const host=janela('Alinhar, distribuir e posicionar',precisionPlacementMarkup(),()=>{session?.dispose();clearPrecisionGroup(precisionPlacementGroup);});
  session=mountPrecisionPlacement(host,{
   collect:collectPrecisionPlacement,draw:drawPrecisionPlacement,clear:()=>clearPrecisionGroup(precisionPlacementGroup),
   apply:(translations,stamp)=>{
    const c=collectPrecisionPlacement();
    if(c.stamp!==stamp)throw Error('A cena mudou, reveja a operação.');
    const ids=c.selected.map(x=>x.id);
    if(translations.length!==ids.length||new Set(translations.map(q=>q.id)).size!==ids.length||translations.some(q=>!ids.includes(q.id)||!Array.isArray(q.delta)||q.delta.length!==3||q.delta.some(v=>!Number.isFinite(v))))throw Error('Planejamento incompleto.');
    const updates=[];
    for(const q of translations){if(q.delta.every(v=>Math.abs(v)<=1e-9))continue;for(const m of c.units.get(q.id).members){const pos=m.position.clone().add(new THREE.Vector3(...q.delta));if(pos.toArray().some(v=>!Number.isFinite(v)))throw Error('Posição inválida.');updates.push({m,pos});}}
    if(!updates.length)throw Error('Nenhum deslocamento necessário.');
    guardar();for(const {m,pos} of updates){m.position.copy(pos);m.updateMatrixWorld(true);}
    fecharJanela();mudouCena();aviso('Deslocamentos aplicados. Ctrl+Z desfaz. Nenhuma malha foi deformada.');
   }
  });
 }catch(e){fecharJanela();aviso(e.message,true);}
}

function desenharMesa() {
  grupoMesa.clear();
  const [X, Y, Z] = MESA;
  const placa = new THREE.Mesh(new THREE.PlaneGeometry(X, Y), new THREE.MeshLambertMaterial({ color: 0x123e60 }));
  placa.position.set(X / 2, Y / 2, -0.05); placa.receiveShadow = true; placa.name = 'mesa';
  grupoMesa.add(placa);
  const linhas = [], fortes = [];
  for (let x = 0; x <= X + 1e-6; x += 10) (x % 50 === 0 ? fortes : linhas).push(x, 0, 0, x, Y, 0);
  for (let y = 0; y <= Y + 1e-6; y += 10) (y % 50 === 0 ? fortes : linhas).push(0, y, 0, X, y, 0);
  const lg = new THREE.BufferGeometry(); lg.setAttribute('position', new THREE.Float32BufferAttribute(linhas, 3));
  const fg = new THREE.BufferGeometry(); fg.setAttribute('position', new THREE.Float32BufferAttribute(fortes, 3));
  const linhasMesa=new THREE.LineSegments(lg,new THREE.LineBasicMaterial({color:0x1685b6}));linhasMesa.name="grade";linhasMesa.visible=grade;grupoMesa.add(linhasMesa);
  const fortesMesa=new THREE.LineSegments(fg,new THREE.LineBasicMaterial({color:0x38ff9c}));fortesMesa.name="grade";fortesMesa.visible=grade;grupoMesa.add(fortesMesa);
  // volume de impressão (arame bem discreto)
  const caixa = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(X, Y, Z)), new THREE.LineBasicMaterial({ color: 0x20c9ff, transparent: true, opacity: 0.65 }));
  caixa.position.set(X / 2, Y / 2, Z / 2); grupoMesa.add(caixa);
  // eixos na origem (X vermelho, Y verde, Z azul), como o PrusaSlicer
  for (const [d, cor] of [[[1, 0, 0], 0xc86464], [[0, 1, 0], 0x6eb46e], [[0, 0, 1], 0x6a8ad0]]) {
    const a = new THREE.ArrowHelper(new THREE.Vector3(...d), new THREE.Vector3(0, 0, 0.05), 22, cor, 5, 3); grupoMesa.add(a);
  }
  // nome da impressora na frente da mesa (textura de texto)
  const cv = document.createElement('canvas'); cv.width = 1024; cv.height = 128;
  const c2 = cv.getContext('2d'); c2.fillStyle = 'rgba(0,0,0,0)'; c2.fillRect(0, 0, 1024, 128);
  c2.font = '600 64px Segoe UI, sans-serif'; c2.fillStyle = 'rgba(56,255,156,0.58)'; c2.textAlign = 'center'; c2.fillText('TwoTrees BLU-3 V2 i3', 512, 86);
  const tx = new THREE.CanvasTexture(cv);
  const rot = new THREE.Mesh(new THREE.PlaneGeometry(X * 0.7, X * 0.7 / 8), new THREE.MeshBasicMaterial({ map: tx, transparent: true, depthWrite: false }));
  rot.position.set(X / 2, 14, 0.02); grupoMesa.add(rot);
  pedir();
}
function vistaPadrao(tipo = 'iso') {
  const [X, Y] = MESA, c = new THREE.Vector3(X / 2, Y / 2, 0), d = Math.max(X, Y) * 1.55;
  const pos = { iso: [-0.55, -1.0, 0.75], topo: [0, -0.001, 1.2], base: [0, 0.001, -1.2], frente: [0, -1.2, 0.25], tras: [0, 1.2, 0.25], esquerda: [-1.2, 0, 0.25], direita: [1.2, 0, 0.25] }[tipo];
  camera.position.copy(c).add(new THREE.Vector3(...pos).multiplyScalar(d));
  controles.target.copy(c);
  controles.update(); pedir();
}
function renderizarAgora(){renderer.render(cena,camera);}
function ajustarTamanho() {
  const r = $('#vista').getBoundingClientRect();
  if(r.width<=0||r.height<=0)return;
  renderer.setSize(r.width, r.height, false);
  camera.aspect = r.width / Math.max(1, r.height); camera.updateProjectionMatrix(); pedir();
}
new ResizeObserver(ajustarTamanho).observe($('#vista'));
(function laco() {
  requestAnimationFrame(laco);
  if (!sujo) return;
  sujo = false;
  atualizarGizmoEscala();
  if (cena.userData.selectionOutlineMaterial) cena.userData.selectionOutlineMaterial.uniforms.viewport.value.set(canvas.clientWidth||1,canvas.clientHeight||1);
  renderer.render(cena, camera);
})();

// ================================================================= objetos na mesa
const COR = { normal: 0x20c9ff, sel: 0x38ff9c, fora: 0xb45a5a, transp: 0x20c9ff };
const selectionOutlineMaterial = new THREE.ShaderMaterial({
 uniforms:{viewport:{value:new THREE.Vector2(1,1)}},side:THREE.BackSide,depthTest:true,depthWrite:false,
 vertexShader:`uniform vec2 viewport;void main(){vec4 c=projectionMatrix*modelViewMatrix*vec4(position,1.0);vec3 n=normalize(normalMatrix*normal);vec2 d=(projectionMatrix*vec4(n,0.0)).xy;float q=length(d);if(q>0.00001)c.xy+=(d/q)*c.w*vec2(5.0/viewport.x,5.0/viewport.y);gl_Position=c;}`,
 fragmentShader:`void main(){gl_FragColor=vec4(1.0,0.86,0.04,1.0);}`
});
cena.userData.selectionOutlineMaterial=selectionOutlineMaterial;
function outlineSelection(m,active){
 let line=m.children.find(c=>c.userData.mesaSelectionOutline);
 if(!active){if(line)m.remove(line);return;}
 if(!line){line=new THREE.Mesh(m.geometry,selectionOutlineMaterial);line.userData.mesaSelectionOutline=true;line.name='Contorno amarelo da seleção';line.frustumCulled=false;line.renderOrder=2;m.add(line);}
 else if(line.geometry!==m.geometry)line.geometry=m.geometry;
}
function materialObjeto() { return new THREE.MeshLambertMaterial({ color: COR.normal, side: THREE.DoubleSide, wireframe: arame }); }
function caixaMundo(m) { return new THREE.Box3().setFromObject(m, true); }
function assentar(m) { m.updateMatrixWorld(true); const b = caixaMundo(m); m.position.z -= b.min.z; m.updateMatrixWorld(true); }
function fora(m) { const b = caixaMundo(m), e = 0.01; return b.min.x < -e || b.min.y < -e || b.max.x > MESA[0] + e || b.max.y > MESA[1] + e || b.max.z > MESA[2] + e; }
function todosMeshes() { return S.objetos.flatMap(o => o.inst); }
function novoMesh(obj) {
  const m = new THREE.Mesh(obj.geo, materialObjeto());
  m.userData.obj = obj;
  grupoObjetos.add(m);
  return m;
}
function adicionarObjeto(geo, nome, onde) {
  const centro = MA.centrar(geo);
  const obj = { id: S.proxId++, nome, geo, inst: [], info: null };
  const m = novoMesh(obj);
  obj.inst.push(m);
  if (onde) m.position.copy(onde); else m.position.set(MESA[0] / 2, MESA[1] / 2, 0);
  assentar(m);
  S.objetos.push(obj);
  return { obj, m, centro };
}
function snapshot(keepCageSelection=false) {
  const snap=S.objetos.map(o => ({ id: o.id, nome: o.nome, geo: o.geo, info: o.info, assembly:validAssembly(o.assembly), inst: o.inst.map(m => ({ p: m.position.toArray(), q: m.quaternion.toArray(), s: m.scale.toArray(), editGroup: groupId(m.userData.editGroup) })) }));
  if(keepCageSelection&&S.sel3d){const o=S.sel3d.userData.obj;const i=o?.inst?.indexOf(S.sel3d);if(o&&i>=0)snap.cageSelection={id:o.id,index:i};}
  return snap;
}
function guardar(keepCageSelection=false) { S.desfazer.push(snapshot(keepCageSelection)); if (S.desfazer.length > 60) S.desfazer.shift(); S.refazer = []; }
function restaurar(snap) {
  grupoObjetos.clear();
  S.objetos = snap.map(o => {
    const obj = { id: o.id, nome: o.nome, geo: o.geo, info: o.info, assembly:validAssembly(o.assembly), inst: [] };
    for (const t of o.inst) { const m = novoMesh(obj); m.position.fromArray(t.p); m.quaternion.fromArray(t.q); m.scale.fromArray(t.s); m.userData.editGroup=groupId(t.editGroup); obj.inst.push(m); }
    return obj;
  });
  S.sel3d = null; S.selSet.clear();
  S.proxId=Math.max(S.proxId, ...S.objetos.map(o=>o.id+1),1);
  const saved=snap.cageSelection,o=saved&&S.objetos.find(x=>x.id===saved.id),m=o?.inst?.[saved.index];
  if(m){S.sel3d=m;S.selSet=new Set([m]);}
  mudouCena();
}
function groupId(v){return typeof v==='string'&&/^edit-[a-z0-9-]{1,70}$/i.test(v)?v:null;}
let editGroupSeq=0;
function expandedSelection(meshes){
 const universe=todosMeshes(),chosen=new Set(meshes.filter(m=>universe.includes(m))),groups=new Set([...chosen].map(m=>groupId(m.userData.editGroup)).filter(Boolean));
 for(const m of universe)if(groups.has(groupId(m.userData.editGroup)))chosen.add(m);
 return [...chosen];
}
function selecionados(){
 const all=todosMeshes();if(!S.sel3d||!all.includes(S.sel3d)){S.sel3d=null;S.selSet.clear();return [];}
 if(!S.selSet.has(S.sel3d))S.selSet=new Set(expandedSelection([S.sel3d]));
 else S.selSet=new Set(expandedSelection([...S.selSet]));
 return [...S.selSet];
}
let additiveSelection=false;
function logicalUnits(ms){return new Set(ms.map(m=>groupId(m.userData.editGroup)||m)).size;}
function multipartSelection(ms){if(ms.length!==1)return false;const o=ms[0].userData.obj;if(o.assembly)return false;if(!o.info)o.info=MA.info(o.geo);return o.info.partes>1;}
function contextSelection(){
 const ms=selecionados(),n=ms.length,unit=logicalUnits(ms),grouped=ms.some(m=>groupId(m.userData.editGroup)),split=multipartSelection(ms);
 const g=$('#selectionGroup'),u=$('#selectionUngroup'),bar=$('#selectionActions'),ct=$('#selectionCount');
 if(ct)ct.textContent=n===0?'Nenhuma seleção':n===1?'1 peça':n+' peças · '+unit+(unit===1?' grupo':' seleções');
 if(g){g.hidden=unit<2;g.disabled=unit<2;}
 if(u){u.hidden=!grouped&&!split;u.disabled=!grouped&&!split;u.textContent=grouped?'Desagrupar':'Desagrupar peças';}
 if(bar)bar.hidden=n===0;
 const add=$('#selectionAdd');if(add){add.hidden=n===0;add.setAttribute('aria-pressed',String(additiveSelection));add.classList.toggle('ativo',additiveSelection);}
 const one=n===1, validAny=n>0;
 for(const el of $$('[data-mesa-context]')){const rule=el.dataset.mesaContext,on=rule==='one'?one:rule==='many'?unit>=2:rule==='split'?split:validAny;el.classList.toggle('mesa-context-ready',on);el.classList.toggle('mesa-context-muted',!on);el.setAttribute('aria-disabled',String(!on));if(el.tagName==='BUTTON')el.disabled=!on;}
 const f=$('#selectionSlice');if(f)f.disabled=!validAny||todosMeshes().some(fora);
}
function paintSelection(){
 const set=new Set(selecionados());for(const m of todosMeshes()){m.material.color.set(fora(m)?COR.fora:COR.normal);outlineSelection(m,set.has(m));}
 if(!set.size)additiveSelection=false;contextSelection();
}
function setSelection(meshes,primary=null){
 if(arraste?.tipo==='cage') finishCage(false);
 const ms=expandedSelection(meshes);S.selSet=new Set(ms);S.sel3d=ms.includes(primary)?primary:(ms.at(-1)||null);if(ms.length>1&&S.gizmo)escolherGizmo(S.gizmo);paintSelection();desenharLista();desenharManip();desenharInfo();posicionarGizmo();pedir();
}
function selecionar(m){setSelection(m?[m]:[],m);}
function toggleSelection(m){
 const current=new Set(selecionados()),other=expandedSelection([m]);if(other.every(x=>current.has(x)))other.forEach(x=>current.delete(x));else other.forEach(x=>current.add(x));setSelection([...current],current.has(m)?m:null);
}
function mudouCena(){precisionMeasureController?.invalidate();paintSelection();invalidarFatiado();desenharLista();desenharManip();desenharInfo();posicionarGizmo();pedir();}
function excluirSelecionados(){
 const ms=selecionados();if(!ms.length)return aviso('Clique em uma peça ou arraste um retângulo na vista.');guardar();
 for(const m of ms){const o=m.userData.obj;o.inst=o.inst.filter(x=>x!==m);grupoObjetos.remove(m);}
 S.objetos=S.objetos.filter(o=>o.inst.length);S.sel3d=null;S.selSet.clear();mudouCena();aviso(ms.length+' peça(s) excluída(s) da bancada. Ctrl+Z desfaz.');
}
function criarGrupoEdicao(){
 const ms=selecionados();if(ms.length<2)return aviso('Selecione duas ou mais peças.');guardar();const id='edit-'+Date.now().toString(36)+'-'+(++editGroupSeq).toString(36);for(const m of ms)m.userData.editGroup=id;setSelection(ms,S.sel3d);mudouCena();aviso(ms.length+' peças agrupadas sem fundir malhas. Arraste ou exclua juntas.');
}
function desagruparEdicao(){
 const ms=selecionados(),groups=new Set(ms.map(m=>groupId(m.userData.editGroup)).filter(Boolean));
 if(!groups.size){if(ms.length===1){ACOES.dividirObjetos();return;}return aviso('Não há grupo de edição selecionado.');}
 guardar();for(const m of todosMeshes())if(groups.has(groupId(m.userData.editGroup)))m.userData.editGroup=null;
 // Selection cleared after ungroup so the next click is an individual mesh.
 setSelection([]);mudouCena();aviso('Grupo desfeito. Clique nas peças individualmente.');
}
// ---------------------------------------------------------------- lista de objetos (Nome / Edição)
function desenharLista() {
  const tb = $('#listaObj tbody');
  if (!S.objetos.length) { tb.innerHTML = '<tr><td class="vazio" colspan="2">Nenhum objeto. Clique em “Adicionar” (barra de cima), arraste um STL/OBJ/3MF para a janela, ou use a biblioteca de peças de teste nas Ferramentas extras quando disponível.</td></tr>'; return; }
  tb.innerHTML = '';
  for (const o of S.objetos) {
    const tr = document.createElement('tr');
    const algumFora = o.inst.some(fora);
    tr.className = (o.inst.some(m=>selecionados().includes(m)) && o.inst.length === 1 ? 'sel' : '') + (algumFora ? ' fora' : '');
    tr.innerHTML = `<td title="Clique duas vezes para renomear"><span class="obj-name"></span>${o.inst.length > 1 ? ` <span style="color:var(--texto3)">(${o.inst.length})</span>` : ''}${algumFora ? ' · fora da mesa' : ''}</td><td class="ed"><button title="Deletar">✕</button></td>`;
    tr.querySelector(".obj-name").textContent=o.nome;
    tr.onclick = ev => (ev.shiftKey||ev.ctrlKey||ev.metaKey||additiveSelection)?toggleSelection(o.inst[0]):selecionar(o.inst[0]);
    tr.ondblclick = () => { const n = prompt('Nome do objeto', o.nome); if (n) { o.nome = n.trim() || o.nome; desenharLista(); } };
    tr.querySelector('button').onclick = ev => { ev.stopPropagation(); guardar(); removerObjeto(o); };
    tb.appendChild(tr);
    if (o.inst.length > 1) o.inst.forEach((m, i) => {
      const ti = document.createElement('tr');
      ti.className = 'inst' + (selecionados().includes(m) ? ' sel' : '') + (fora(m) ? ' fora' : '');
      ti.innerHTML = `<td>Instância ${i + 1}</td><td class="ed"></td>`;
      ti.onclick = ev => (ev.shiftKey||ev.ctrlKey||ev.metaKey)?toggleSelection(m):selecionar(m);
      tb.appendChild(ti);
    });
  }
}
function removerObjeto(o) {
  for (const m of o.inst) grupoObjetos.remove(m);
  S.objetos = S.objetos.filter(x => x !== o);
  if (S.sel3d && S.sel3d.userData.obj === o) S.sel3d = null;
  mudouCena();
}

// ---------------------------------------------------------------- manipulação de objetos
const grausDe = r => (r * 180) / Math.PI;
const dimState = m => readDimensionState(m,THREE,caixaMundo);
const scaleContext = new WeakMap();
function desenharManip(force = false) {
  const m = S.sel3d, group=selecionados().length>1, lock=$('#escalaUniforme');
  $('#blocoManip').hidden = !m || S.aba === 'visualizar';
  for(const inp of $$('#blocoManip input[data-m],#escalaUniforme'))inp.disabled=group;
  $('#btDeitar').disabled=group;
  $('#btExportStlDim').disabled=group||!m;
  $('#grupoManipNota').hidden=!group;
  if (!m) return;
  const locked=lock.checked;
  $('#medidaLabel').textContent=locked?'Tamanho na mesa':'Tamanho local';
  $('#escalaModo').textContent=locked?'Proporções bloqueadas: edite X, Y ou altura Z na mesa, as demais dimensões acompanham.':'Escala livre: os campos de tamanho alteram eixos locais da peça; podem deformá-la.';
  let d;
  try{d=dimState(m);}
  catch(e){
    for(const inp of $$('#blocoManip input[data-m]'))if(/^[et]/.test(inp.dataset.m)){inp.disabled=true;inp.value='';}
    $('#btExportStlDim').disabled=true;
    $('#dimensoesFinais').textContent='Dimensões efetivas indisponíveis. Revise a geometria.';
  }
  const size=d&&(locked?d.worldMm:d.localMm);
  const v = { px: m.position.x, py: m.position.y, pz: m.position.z, rx: grausDe(m.rotation.x), ry: grausDe(m.rotation.y), rz: grausDe(m.rotation.z),
    ex: Math.abs(m.scale.x)*100, ey: Math.abs(m.scale.y)*100, ez: Math.abs(m.scale.z)*100, tx: size?.[0], ty: size?.[1], tz: size?.[2] };
  for (const inp of $$('#blocoManip input[data-m]')) if((force || document.activeElement!==inp)&&Number.isFinite(v[inp.dataset.m]))inp.value=fmt(v[inp.dataset.m],inp.dataset.m[0]==='t'?3:2);
  if(d)$('#dimensoesFinais').textContent='Dimensões efetivas na mesa: X '+fmt(d.worldMm[0],3)+' × Y '+fmt(d.worldMm[1],3)+' × Z '+fmt(d.worldMm[2],3)+' mm.';
}
function aplicarEscalaNumerica(m,key,value,locked){
  const plan=planDimensionEdit(dimState(m),key,value,locked);
  const result=applyDimensionPlan(m,plan,{readState:dimState,settle:assentar,saveUndo:guardar});
  if(result.changed)mudouCena();
  desenharManip(true);
  return result;
}
for (const inp of $$('#blocoManip input[data-m]')) {
  inp.addEventListener('focus',()=>scaleContext.set(inp,{mesh:S.sel3d,locked:$('#escalaUniforme').checked}));
  inp.addEventListener('keydown', e => { if (e.key === 'Enter') inp.blur(); });
  inp.addEventListener('change', () => {
    const m = S.sel3d, ctx=scaleContext.get(inp);scaleContext.delete(inp);
    if (!m||selecionados().length>1) return desenharManip(true);
    const val = parseDecimal(inp.value), k = inp.dataset.m, eixo = k[1], uni = $('#escalaUniforme').checked;
    if(ctx&&(ctx.mesh!==m||(/^[et]/.test(k)&&ctx.locked!==uni))){aviso('A seleção ou o cadeado mudou. Confirme novamente a medida.',true);return desenharManip(true);}
    if (val === null || Math.abs(val)>1e6) { aviso('Informe um número válido dentro da faixa de edição (vírgula ou ponto decimal).',true);return desenharManip(true); }
    if(k[0]==='e'||k[0]==='t'){
      try{aplicarEscalaNumerica(m,k,inp.value,uni);}
      catch(e){aviso(e.message,true);desenharManip(true);}
      return;
    }
    guardar();
    if (k[0] === 'p') {
      m.position[eixo]=val;m.updateMatrixWorld(true);
      // O campo Z e os movimentos XY não são um comando de assentar.
      // Preserva elevação intencional; limita somente a penetração da mesa.
      if(eixo==='z'){const b=caixaMundo(m);if(b.min.z<0){m.position.z-=b.min.z;m.updateMatrixWorld(true);aviso('Z limitado ao plano da mesa.');}}
    } else if (k[0] === 'r') {m.rotation[eixo]=(val*Math.PI)/180;assentar(m);}
    mudouCena();desenharManip(true);
  });
}
$('#escalaUniforme').addEventListener('change',()=>desenharManip(true));
$('#btExportStlDim').onclick=()=>{
  const m=S.sel3d;
  if(!m||selecionados().length!==1)return aviso('Selecione uma única peça para exportar STL.',true);
  try{
    const r=verifiedDimensionStl(m,{readState:dimState,trianglesWorld:MA.triangulosNoMundo,stlBinary:MA.stlBinario});
    const nome=(String(m.userData.obj?.nome||'peca').replace(/[^a-zA-Z0-9_-]+/g,'_').slice(0,80)||'peca')+'_dimensionado_mm.stl';
    const link=document.createElement('a'),url=URL.createObjectURL(new Blob([r.buffer],{type:'model/stl'}));
    link.href=url;link.download=nome;link.click();setTimeout(()=>URL.revokeObjectURL(url),5000);
    aviso('STL verificado em mm: X '+fmt(r.actualMm[0],3)+' × Y '+fmt(r.actualMm[1],3)+' × Z '+fmt(r.actualMm[2],3)+'. Sem envio à impressora.');
  }catch(e){aviso(e.message,true);}
};
$('#btDeitar').onclick = () => { const m = S.sel3d; if (!m) return; guardar(); m.rotation.set(0, 0, 0); assentar(m); mudouCena(); };

// ---------------------------------------------------------------- informação
function desenharInfo() {
  const m = S.sel3d;
  $('#blocoInfo').hidden = !m || S.aba === 'visualizar';
  if (!m) return;
  const o = m.userData.obj;
  if (!o.info) o.info = MA.info(o.geo);
  const b = caixaMundo(m), t = new THREE.Vector3(); b.getSize(t);
  const vol = o.info.volume * Math.abs(m.scale.x * m.scale.y * m.scale.z);
  const erros = o.info.abertas || o.info.demais ? `${o.info.abertas} arestas abertas${o.info.demais ? `, ${o.info.demais} com mais de 2 faces` : ''}` : 'Nenhum';
  $('#infoObj').innerHTML = `<dt>Tamanho</dt><dd>${fmt(t.x)} × ${fmt(t.y)} × ${fmt(t.z)} mm</dd><dt>Volume</dt><dd>${fmt(vol)} mm³</dd><dt>Faces</dt><dd>${o.info.faces.toLocaleString('pt-BR')}</dd>`
    + `<dt>Partes</dt><dd>${o.info.partes}${o.info.partes > 1 ? ' (dá para “Dividir em objetos”)' : ''}</dd><dt>Erros</dt><dd class="${erros === 'Nenhum' ? 'ok' : 'alerta'}">${erros}</dd>`
    + (erros !== 'Nenhum' ? '<dt></dt><dd><a href="#" id="lkConsertar" title="Abre o extra Consertar arquivo estragado">consertar a malha</a></dd>' : '')
    + (fora(m) ? '<dt>Mesa</dt><dd class="erro">fora da área de impressão</dd>' : '');
  const lk = $('#lkConsertar'); if (lk) lk.onclick = ev => { ev.preventDefault(); EXTRAS.reparoAvancado(); };
}

// ================================================================= carregar arquivos (Adicionar, arrastar e soltar)
async function abrirArquivos(lista) {
  for (const f of lista) {
    const ext = f.name.split('.').pop().toLowerCase(), nome = f.name.replace(/\.[^.]+$/, '');
    try {
      if (ext === 'gcode') { abrirGcode(await f.text(), f.name); continue; }
      let geos = [];
      if (ext === 'stl') geos = [[MA.lerSTL(await f.arrayBuffer()), nome]];
      else if (ext === 'obj') geos = [[MA.lerOBJ(await f.text()), nome]];
      else if (ext === '3mf') {
        const buf = new Uint8Array(await f.arrayBuffer());
        const r = await api('/api/abrir_3mf', { b64: MA.b64(buf), nome: f.name });
        geos = r.objetos.map(o => [MA.deTriangulos(o.tri), o.nome || nome]);
      } else { aviso(`${f.name}: formato não aceito (use STL, OBJ, 3MF ou G-code)`, true); continue; }
      guardar();
      for (const [g, n] of geos) posicionarNovo(adicionarObjeto(g, n).m);
      if (S.aba !== 'preparar') trocarAba('preparar');
      mudouCena();
      selecionar(S.objetos[S.objetos.length - 1].inst[0]);
      api('/api/aprender', { tipo: 'abrir', texto: `abriu ${f.name}` }).catch(() => {});
    } catch (e) { aviso(`${f.name}: ${e.message}`, true); }
  }
}
$('#arquivoEntrada').onchange = e => { abrirArquivos([...e.target.files]); e.target.value = ''; };
$('#vista').addEventListener('dragover', e => e.preventDefault());
$('#vista').addEventListener('drop', e => { e.preventDefault(); abrirArquivos([...e.dataTransfer.files]); });

// ================================================================= barra de cima
function arranjar(comGuardar = true) {
  const ms = todosMeshes(); if (!ms.length) return;
  if (comGuardar) guardar();
  const dist = 6, itens = ms.map(m => { const b = caixaMundo(m), t = new THREE.Vector3(); b.getSize(t); return { m, w: t.x, d: t.y, ox: m.position.x - b.min.x, oy: m.position.y - b.min.y }; });
  itens.sort((a, b) => b.w * b.d - a.w * a.d);
  // prateleiras da esquerda para a direita; depois centraliza o conjunto na mesa
  let x = 0, y = 0, alturaFila = 0, larguraMax = 0;
  for (const it of itens) {
    if (x > 0 && x + it.w > MESA[0] - 2 * dist) { x = 0; y += alturaFila + dist; alturaFila = 0; }
    it.x = x; it.y = y; x += it.w + dist; alturaFila = Math.max(alturaFila, it.d); larguraMax = Math.max(larguraMax, x - dist);
  }
  const altTotal = y + alturaFila, dx = (MESA[0] - larguraMax) / 2, dy = (MESA[1] - altTotal) / 2;
  for (const it of itens) { it.m.position.x = dx + it.x + it.ox; it.m.position.y = dy + it.y + it.oy; it.m.updateMatrixWorld(true); }
  mudouCena();
}
const ACOES = {
  adicionar: () => $('#arquivoEntrada').click(),
  excluir: excluirSelecionados,
  excluirTodos: async () => { if (!S.objetos.length) return; if (await confirmar('Deletar todos', '<p>Tirar todos os objetos da mesa? (dá para desfazer com Ctrl+Z)</p>', 'Deletar todos')) { guardar(); grupoObjetos.clear(); S.objetos = []; S.sel3d = null; mudouCena(); } },
  arranjar: () => arranjar(true),
  copiar: () => { const m = S.sel3d; if (!m) return aviso('Escolha um objeto para copiar.'); S.copiado = { obj: m.userData.obj, q: m.quaternion.clone(), s: m.scale.clone() }; aviso('Copiado. Ctrl+V cola.'); },
  colar: () => {
    if (!S.copiado) return aviso('Nada copiado ainda.');
    guardar();
    const o = S.copiado.obj, geo = o.geo.clone();
    const obj = { id: S.proxId++, nome: o.nome + ' (cópia)', geo, inst: [], info: o.info };
    const m = novoMesh(obj); obj.inst.push(m); m.quaternion.copy(S.copiado.q); m.scale.copy(S.copiado.s);
    m.position.set(MESA[0] / 2, MESA[1] / 2, 0); assentar(m); S.objetos.push(obj); arranjar(false); selecionar(m);
  },
  instMais: () => { const m = S.sel3d; if (!m) return aviso('Escolha um objeto.'); guardar(); const o = m.userData.obj, n = novoMesh(o); n.quaternion.copy(m.quaternion); n.scale.copy(m.scale); n.position.copy(m.position); o.inst.push(n); arranjar(false); selecionar(n); },
  instMenos: () => { const m = S.sel3d; if (!m) return aviso('Escolha um objeto.'); const o = m.userData.obj; if (o.inst.length < 2) return aviso('Só tem uma instância.'); guardar(); const index=o.inst.indexOf(m);o.inst.splice(index,1);grupoObjetos.remove(m);S.sel3d=o.inst[Math.min(index,o.inst.length-1)];mudouCena(); },
  dividirObjetos: () => {
    const m = S.sel3d; if (!m) return aviso('Escolha um objeto.');
    const o=m.userData.obj;if(o.assembly)return aviso('Peça vinculada à montagem. Use Cortar para manter o mapa; divisão de componentes não está homologada.',true);const partes=MA.separar(o.geo);
    if(partes.length<2)return aviso('Este objeto é uma peça só (não tem partes soltas).');
    guardar(); const novos=[];
    for(const [i,g] of partes.entries()){
      g.computeBoundingBox();const c=g.boundingBox.getCenter(new THREE.Vector3());
      const r=adicionarObjeto(g,`${o.nome} parte ${i+1}`);novos.push(r.m);
      for(const [j,old] of o.inst.entries()){
        old.updateMatrixWorld(true);const n=j===0?r.m:novoMesh(r.obj);if(j>0)r.obj.inst.push(n);
        n.quaternion.copy(old.quaternion);n.scale.copy(old.scale);n.position.copy(c.clone().applyMatrix4(old.matrixWorld));n.updateMatrixWorld(true);
      }
    }
    removerObjeto(o);selecionar(novos[0]);aviso(`Dividido em ${partes.length} objetos; posições e instâncias preservadas.`);
  },
  desfazer: () => { if (!S.desfazer.length) return aviso('Nada para desfazer.'); const previous=S.desfazer.pop();S.refazer.push(snapshot(!!previous.cageSelection)); restaurar(previous); },
  refazer: () => { if (!S.refazer.length) return aviso('Nada para refazer.'); const next=S.refazer.pop();S.desfazer.push(snapshot(!!next.cageSelection)); restaurar(next); },
  buscar: () => { trocarAba('cfg-impressao'); $('#cfgBusca').focus(); },
};
$$('#barraTopo [data-acao]').forEach(b => (b.onclick = () => ACOES[b.dataset.acao]()));

// Mesa 3D 3.2C.2 — manipulação adicional, sem comandos físicos.
function selecionado(){return S.sel3d|| (todosMeshes().length===1?todosMeshes()[0]:null);}
function editarSelecionado(fn){const m=selecionado();if(!m)return aviso('Selecione uma peça na bancada.');guardar();fn(m);S.sel3d=m;mudouCena();}
function centrarXY(m){const c=caixaMundo(m).getCenter(new THREE.Vector3());m.position.x+=MESA[0]/2-c.x;m.position.y+=MESA[1]/2-c.y;m.updateMatrixWorld(true);}
function primitiva(tipo){guardar();let geo=tipo==='cube'?new THREE.BoxGeometry(20,20,20):tipo==='sphere'?new THREE.SphereGeometry(10,24,16):new THREE.CylinderGeometry(10,10,20,32);if(tipo==='cylinder')geo.rotateX(Math.PI/2);const g=MA.soldar((geo.index?geo.toNonIndexed():geo).attributes.position.array);geo.dispose();const m=adicionarObjeto(g,{cube:'Cubo 20 mm',sphere:'Esfera 20 mm',cylinder:'Cilindro 20 mm'}[tipo]).m;arranjar(false);selecionar(m);}
const tools={duplicate:()=>{if(!selecionado())return aviso('Selecione uma peça.');selecionar(selecionado());ACOES.copiar();ACOES.colar();},center:()=>editarSelecionado(centrarXY),drop:()=>editarSelecionado(assentar),reset:()=>editarSelecionado(m=>{m.quaternion.identity();m.scale.set(1,1,1);assentar(m);}),fitBed:()=>editarSelecionado(m=>{const size=caixaMundo(m).getSize(new THREE.Vector3()).toArray();m.scale.multiplyScalar(fitFactor(size,MESA));assentar(m);centrarXY(m);}),next:()=>{const ms=todosMeshes(),i=nextIndex(ms.length,ms.indexOf(S.sel3d));if(i>=0)selecionar(ms[i]);else aviso('Nenhuma peça na mesa.');},patterns:()=>{$('#motorFatiar').value='avancado';$('#motorFatiar').dispatchEvent(new Event('change'));$('#designInfill').click();}};
for(const [id,axis] of [['rotX','x'],['rotY','y'],['rotZ','z']])tools[id]=()=>editarSelecionado(m=>{const v=new THREE.Vector3();v[axis]=1;m.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(v,Math.PI/2));assentar(m);});
for(const [id,axis,delta] of [['nudgeLeft','x',-1],['nudgeRight','x',1],['nudgeUp','y',1],['nudgeDown','y',-1]])tools[id]=()=>editarSelecionado(m=>{m.position[axis]+=delta;m.updateMatrixWorld(true);});
for(const tipo of ['cube','sphere','cylinder'])tools[tipo]=()=>primitiva(tipo);
function enquadrar(){const m=selecionado();if(!m){vistaPadrao();return;}const b=caixaMundo(m),c=b.getCenter(new THREE.Vector3()),radius=Math.max(1,b.getSize(new THREE.Vector3()).length()/2);const d=radius/Math.sin(THREE.MathUtils.degToRad(camera.fov/2))*1.2*Math.max(1,1/camera.aspect);const dir=camera.position.clone().sub(controles.target).normalize();controles.target.copy(c);camera.position.copy(c).addScaledVector(dir,Math.min(3500,d));controles.update();pedir();}
function zoom(f){const dir=camera.position.clone().sub(controles.target);camera.position.copy(controles.target).add(dir.setLength(zoomDistance(dir.length(),f)));controles.update();pedir();}
let arame=false,grade=true;
const views={frame:enquadrar,zoomIn:()=>zoom(.8),zoomOut:()=>zoom(1.25),grid:()=>{grade=!grade;grupoMesa.children.filter(o=>o.name==='grade').forEach(o=>o.visible=grade);pedir();return grade;},wire:()=>{arame=!arame;todosMeshes().forEach(m=>m.material.wireframe=arame);pedir();return arame;},panel:()=>$('#btPainel').click(),fullscreen:()=>{if(document.fullscreenElement)document.exitFullscreen?.().catch(e=>aviso(e.message,true));else if(document.documentElement.requestFullscreen)document.documentElement.requestFullscreen().catch(e=>aviso(e.message,true));else aviso('Tela cheia indisponível neste host.');}};
for(const id of ['iso','topo','frente','tras','esquerda','direita','base'])views[id]=()=>vistaPadrao(id);
function posicionarNovo(m){
 const others=todosMeshes().filter(x=>x!==m).map(x=>caixaMundo(x));if(!others.length)return true;
 const b=caixaMundo(m),size=b.getSize(new THREE.Vector3()),delta=m.position.clone().sub(b.min),gap=2;
 const step=Math.max(2,Math.min(10,Math.min(size.x,size.y)/2));
 for(let y=gap;y+size.y<=MESA[1]-gap;y+=step)for(let x=gap;x+size.x<=MESA[0]-gap;x+=step){
  if(others.some(o=>x<o.max.x+gap&&x+size.x>o.min.x-gap&&y<o.max.y+gap&&y+size.y>o.min.y-gap))continue;
  m.position.x=x+delta.x;m.position.y=y+delta.y;m.updateMatrixWorld(true);return true;
 }
 m.position.x=MESA[0]+size.x+gap;m.updateMatrixWorld(true);aviso('Não encontrei espaço livre. A nova peça ficou fora da mesa; reposicione antes de fatiar.',true);return false;
}
function referenceMeshStamp(m){
 m.updateMatrixWorld(true);
 const attr=m.geometry?.getAttribute?.('position');
 return JSON.stringify({matrix:m.matrixWorld.toArray(),geometry:m.geometry?.uuid,positionVersion:attr?.version,count:attr?.count});
}
function escalaReferencia(opts={}){
 const ref=selecionado(),picked=selecionados();if(!ref)return aviso('Selecione a peça de referência primeiro.',true);
 const group=picked.length>1,selected=group?picked:[ref],allAtOpen=todosMeshes().slice(),stamps=new Map(allAtOpen.map(m=>[m,referenceMeshStamp(m)]));
 const bounds=()=>{const b=new THREE.Box3();for(const m of selected)b.union(caixaMundo(m));return b;},box=bounds(),size=box.getSize(new THREE.Vector3()).toArray();
 const landmarkReady=!group&&medida.pts.length===2&&medida.obj===ref&&medida.secondObj===ref&&medida.stamp===stamps.get(ref)&&medida.secondStamp===medida.stamp;
 const delta=landmarkReady?medida.pts[1].clone().sub(medida.pts[0]).toArray():null;
 const c=janela('Redimensionar pela medida real',`<p>Dimensões atuais na orientação da mesa: X ${fmt(size[0],3)} × Y ${fmt(size[1],3)} × Z ${fmt(size[2],3)} mm.</p>
  <label>Qual medida física você conhece? <select id="refAxis"><option value="">Escolher referência</option><option value="x">X (largura total)</option><option value="y">Y (comprimento total)</option><option value="z">Z (altura/espessura total)</option>${landmarkReady?'<option value="landmark">Distância entre os 2 pontos medidos</option>':''}</select></label>
  <p class="nota">Para distância entre pontos, use a régua em dois pontos da mesma peça antes de abrir esta ferramenta. X/Y/Z são eixos atuais da mesa, não eixos automáticos da peça.</p>
  <label>Medida real <input id="refCm" inputmode="decimal"></label><label>Unidade <select id="refUnit"><option value="mm">mm</option><option value="cm">cm</option></select></label>
  <label>Aplicar a <select id="refScope"><option value="one">${group?'Conjunto selecionado (proporcional)':'Somente peça selecionada'}</option><option value="all">Todas as peças (preserva montagem)</option></select></label>
  <fieldset><legend>Segunda referência ortogonal (opcional)</legend><label>Eixo <select id="refSecondAxis"><option value="">Sem segunda medida</option><option value="x">X</option><option value="y">Y</option><option value="z">Z</option></select></label><label>Medida <input id="refSecond" inputmode="decimal"></label><label>Unidade <select id="refSecondUnit"><option value="mm">mm</option><option value="cm">cm</option></select></label></fieldset>
  <label class="chk"><input type="checkbox" id="refFaithful"> Confirmei que a seleção, geometria e orientação correspondem à mesma peça física.</label>
  <p id="refPreview" class="nota" role="status" aria-live="polite"></p><button id="refApply" class="principal" disabled>Redimensionar proporcionalmente</button>
  <p class="nota">Escala uniforme apenas; nunca compensar automaticamente uma discrepância. Z offset e calibração física são separados. Ctrl+Z desfaz.</p>`);
 const get=id=>c.querySelector('#'+id);
 if(opts.landmark&&landmarkReady){get('refAxis').value='landmark';get('refCm').value=opts.value??'';get('refUnit').value=opts.unit==='cm'?'cm':'mm';}
 const targets=()=>get('refScope').value==='all'?allAtOpen:selected;
 function assertFresh(){
  const now=todosMeshes(),currentlySelected=selecionados();
  if(selecionado()!==ref||currentlySelected.length!==selected.length||selected.some(m=>!currentlySelected.includes(m)))throw Error('Selecao alterada. Feche e reabra a ferramenta.');
  if(now.length!==allAtOpen.length||allAtOpen.some(m=>!now.includes(m)||referenceMeshStamp(m)!==stamps.get(m)))throw Error('A cena mudou. Feche e reabra para uma referência atualizada.');
  if(get('refAxis').value==='landmark'&&(!landmarkReady||medida.obj!==ref||medida.secondObj!==ref||medida.stamp!==stamps.get(ref)||medida.secondStamp!==medida.stamp||medida.pts.length!==2||medida.pts[1].clone().sub(medida.pts[0]).toArray().some((n,i)=>Math.abs(n-delta[i])>1e-8)))throw Error('Os pontos medidos mudaram. Use a régua novamente.');
 }
 const calc=()=>{assertFresh();return uniformReferencePlan({size,axis:get('refAxis').value,value:get('refCm').value,unit:get('refUnit').value,landmarkDelta:delta,secondAxis:get('refSecondAxis').value,secondValue:get('refSecond').value,secondUnit:get('refSecondUnit').value,faithful:get('refFaithful').checked,scales:targets().map(m=>m.scale.toArray())});};
 const preview=()=>{try{const p=calc(),r=p.resultMm;get('refPreview').textContent=`Previsão X ${fmt(r[0],3)} × Y ${fmt(r[1],3)} × Z ${fmt(r[2],3)} mm; fator uniforme ${fmt(p.factor,5)}. ${p.secondary?`Segunda medida: previsão ${fmt(p.secondary.predictedMm,3)} mm, informada ${fmt(p.secondary.actualMm,3)} mm; erro ${fmt(p.secondary.deviationMm,3)} mm, tolerância ${fmt(p.secondary.toleranceMm,3)} mm. `:''}${p.errors.concat(p.warnings).join(' ')}`;get('refApply').disabled=!p.canApply;}catch(e){get('refPreview').textContent=e.message;get('refApply').disabled=true;}};
 for(const id of ['refAxis','refUnit','refScope','refSecondAxis','refSecondUnit','refFaithful'])get(id).onchange=preview;
 for(const id of ['refCm','refSecond'])get(id).oninput=preview;
 get('refApply').onclick=()=>{try{const p=calc();if(!p.canApply)throw Error(p.errors.join(' '));const ms=targets(),all=get('refScope').value==='all',a=box.getCenter(new THREE.Vector3());a.z=0;const tx=scaleAssembly(ms.map(m=>({p:m.position.toArray(),s:m.scale.toArray()})),a.toArray(),p.factor);guardar();ms.forEach((m,i)=>{m.position.fromArray(tx[i].p);m.scale.fromArray(tx[i].s);m.updateMatrixWorld(true);});if(!all&&!group)assentar(ref);medida.pts=[];medida.obj=null;medida.secondObj=null;medida.stamp=null;medida.secondStamp=null;grupoMedida.clear();mudouCena();fecharJanela();aviso(ms.some(fora)?'Escala aplicada. Existem peças fora da mesa; revise as posições.':'Escala proporcional aplicada; confira as medidas previstas.');}catch(e){aviso(e.message,true);preview();}};
 preview();
}

function excluirPartes(){
 const ms=todosMeshes();if(!ms.length)return aviso('Nenhuma peça na mesa.');
 const c=janela('Selecionar e isolar peças','<p>Se o STL contém componentes desconectados, divida primeiro em objetos. Marque peças para remover da bancada ou mantenha somente uma. Arquivos originais não são alterados.</p><div id="partsList"></div><button id="partsDelete" class="perigo">Excluir marcadas</button>');
 const rem=(selected)=>{const active=todosMeshes();selected=selected.filter(m=>active.includes(m));if(!selected.length)return aviso('Marque as partes.');guardar();for(const m of selected){const o=m.userData.obj;o.inst=o.inst.filter(x=>x!==m);grupoObjetos.remove(m);}S.objetos=S.objetos.filter(o=>o.inst.length);if(selected.includes(S.sel3d))S.sel3d=null;mudouCena();fecharJanela();if(todosMeshes().length===1)selecionar(todosMeshes()[0]);aviso(`${selected.length} parte(s) excluída(s) da bancada; Ctrl+Z desfaz.`);};
 ms.forEach((m,i)=>{const row=document.createElement('div');row.style.cssText='display:flex;align-items:center;gap:8px;margin:5px 0;flex-wrap:wrap';const l=document.createElement('label');l.className='chk';const inp=document.createElement('input');inp.type='checkbox';inp.value=i;const d=caixaMundo(m).getSize(new THREE.Vector3());l.append(inp,document.createTextNode(' '+m.userData.obj.nome+' — X '+fmt(d.x,2)+' × Y '+fmt(d.y,2)+' × Z '+fmt(d.z,2)+' mm'));const keep=document.createElement('button');keep.type='button';keep.textContent='Manter só esta';keep.className='bt-pequeno';keep.onclick=()=>{if(window.confirm('Manter somente esta peça na bancada? É possível desfazer com Ctrl+Z.'))rem(todosMeshes().filter(x=>x!==m));};row.append(l,keep);c.querySelector('#partsList').append(row);});
 c.querySelector('#partsDelete').onclick=()=>rem([...c.querySelectorAll('input:checked')].map(x=>ms[+x.value]));
}
tools.assembly=abrirMontagem;tools.cainAssembly=abrirCainMontagem;
tools.connectParts=abrirConectoresEntre;
tools.precisionPlacement=abrirPrecisionPlacement;tools.referenceScale=escalaReferencia;tools.deleteParts=excluirPartes;tools.universalTests=()=>abrirTestesUniversais();
$('#btReferenceScale').onclick=escalaReferencia;$('#btDeleteParts').onclick=excluirPartes;$('#selectionGroup').onclick=criarGrupoEdicao;$('#selectionUngroup').onclick=desagruparEdicao;$('#selectionAdd').onclick=()=>{additiveSelection=!additiveSelection;contextSelection();canvas.focus({preventScroll:true});};
$('#selectionEdit').onclick=()=>{if(selecionados().length===1){if(S.gizmo!=='mover')escolherGizmo('mover');}else{if(S.gizmo)escolherGizmo(S.gizmo);aviso('Arraste qualquer peça selecionada para mover o conjunto.');}canvas.focus({preventScroll:true});};
$('#selectionResize').onclick=escalaReferencia;$('#selectionDelete').onclick=excluirSelecionados;$('#selectionSlice').onclick=fatiar;
$('#selectionArea').onclick=()=>{areaMode=!areaMode;$('#selectionArea').classList.toggle('ativo',areaMode);$('#selectionArea').setAttribute('aria-pressed',String(areaMode));};
for(const b of $$('[data-tool]'))b.onclick=()=>{try{if(S.aba!=='preparar')trocarAba('preparar');tools[b.dataset.tool]();}catch(e){aviso(e.message,true);}};
for(const b of $$('[data-view]'))b.onclick=()=>{try{const v=views[b.dataset.view]();if(typeof v==='boolean')b.classList.toggle('ativo',v);}catch(e){aviso(e.message,true);}};

// ================================================================= mouse na mesa: escolher, arrastar, ferramentas
const ray = new THREE.Raycaster(), mouse = new THREE.Vector2();
function apontar(e) { const r = canvas.getBoundingClientRect(); mouse.set(((e.clientX - r.left) / r.width) * 2 - 1, -((e.clientY - r.top) / r.height) * 2 + 1); ray.setFromCamera(mouse, camera); }
function noPlano(plano) { const p = new THREE.Vector3(); return ray.ray.intersectPlane(plano, p) ? p : null; }
let arraste = null, areaMode=false;
const boxEl=$('#mesaSelectionRect');
function boxRect(a,b){return {left:Math.min(a.x,b.x),top:Math.min(a.y,b.y),right:Math.max(a.x,b.x),bottom:Math.max(a.y,b.y)};}
function projectedBounds(m){
 const b=caixaMundo(m),r=canvas.getBoundingClientRect();let l=Infinity,t=Infinity,rr=-Infinity,bb=-Infinity;
 for(const x of [b.min.x,b.max.x])for(const y of [b.min.y,b.max.y])for(const z of [b.min.z,b.max.z]){
  const p=new THREE.Vector3(x,y,z).project(camera);if(p.z>=-1&&p.z<=1){const X=r.left+(p.x+1)*r.width/2,Y=r.top+(1-p.y)*r.height/2;l=Math.min(l,X);t=Math.min(t,Y);rr=Math.max(rr,X);bb=Math.max(bb,Y);}
 }
 return Number.isFinite(l)?{left:l,top:t,right:rr,bottom:bb}:null;
}
function inRect(b,r,crossing){return !!b&&(crossing?b.right>=r.left&&b.left<=r.right&&b.bottom>=r.top&&b.top<=r.bottom:b.left>=r.left&&b.right<=r.right&&b.top>=r.top&&b.bottom<=r.bottom);}
function drawSelectionRect(a,b){const r=boxRect(a,b);Object.assign(boxEl.style,{left:r.left+'px',top:r.top+'px',width:(r.right-r.left)+'px',height:(r.bottom-r.top)+'px'});boxEl.hidden=false;}
canvas.addEventListener('pointerdown', e => {
 if(S.aba!=='preparar'||e.button!==0||arraste)return;
 canvas.focus({preventScroll:true});apontar(e);
 const hit=ray.intersectObjects(todosMeshes(),false)[0];
 if(S.gizmo==='face'){if(hit)colocarNaFace(hit);return;}
 if(S.gizmo==='precisao'){e.preventDefault();e.stopImmediatePropagation();precisionMeasureController?.click(hit);return;}
 if(S.gizmo==='medir'){cliqueMedir(hit);return;}
 const alca=ray.intersectObjects(grupoGizmo.children,true).find(h=>h.object.userData.alca);
 if(alca&&S.sel3d&&!areaMode&&!e.ctrlKey&&!e.shiftKey&&!e.metaKey&&!additiveSelection){e.preventDefault();e.stopImmediatePropagation();iniciarAlca(alca.object.userData.alca,e);return;}
 const add=e.shiftKey||e.ctrlKey||e.metaKey||additiveSelection;
 if(!hit||areaMode){
  e.preventDefault();e.stopImmediatePropagation();controles.enabled=false;
  const ini={x:e.clientX,y:e.clientY};arraste={tipo:'retangulo',ini,atual:ini,add,initial:selecionados(),pointerId:e.pointerId};
  canvas.setPointerCapture(e.pointerId);drawSelectionRect(ini,ini);return;
 }
 e.preventDefault();e.stopImmediatePropagation();
 if(add){toggleSelection(hit.object);return;}
 if(!selecionados().includes(hit.object))selecionar(hit.object);
 else setSelection(selecionados(),hit.object);
 const plano=new THREE.Plane(new THREE.Vector3(0,0,1),-hit.point.z);
 arraste={tipo:'peca',m:hit.object,plano,ini:hit.point.clone(),pos0:hit.object.position.clone(),members:selecionados().map(m=>({m,pos0:m.position.clone()})),guardado:false,pointerId:e.pointerId};
 controles.enabled=false;canvas.setPointerCapture(e.pointerId);
},true);
canvas.addEventListener('pointermove',e=>{
 if(arraste&&arraste.pointerId!==e.pointerId)return;
 if(arraste?.tipo==='retangulo'){arraste.atual={x:e.clientX,y:e.clientY};drawSelectionRect(arraste.ini,arraste.atual);return;}
 apontar(e);if(!arraste){if(S.gizmo==='face'||S.gizmo==='medir')passarMouse();return;}
 if(arraste.tipo==='peca'){
  const p=noPlano(arraste.plano);if(!p)return;
  if(!arraste.guardado){if(p.distanceToSquared(arraste.ini)<1e-10)return;guardar();arraste.guardado=true;}
  const dx=p.x-arraste.ini.x,dy=p.y-arraste.ini.y;
  for(const {m,pos0} of arraste.members){m.position.set(pos0.x+dx,pos0.y+dy,pos0.z);m.updateMatrixWorld(true);}
  paintSelection();posicionarGizmo();desenharManip();pedir();
 }else moverAlca(e);
});
function encerrarArraste(e){
 if(!arraste||arraste.pointerId!==e.pointerId)return;
 if(arraste.tipo==='cage'){finishCage(e.type==='pointerup');return;}
 const a=arraste;arraste=null;alcaAtiva=null;controles.enabled=true;boxEl.hidden=true;
 try{if(canvas.hasPointerCapture(e.pointerId))canvas.releasePointerCapture(e.pointerId);}catch(_){}
 if(a.tipo==='retangulo'){
  if(e.type==='pointerup'){
   const end={x:e.clientX,y:e.clientY},r=boxRect(a.ini,end),drag=Math.hypot(end.x-a.ini.x,end.y-a.ini.y)>4;
   if(drag){const hits=todosMeshes().filter(m=>inRect(projectedBounds(m),r,end.x<a.ini.x));setSelection(a.add?[...a.initial,...hits]:hits);}
   else if(!a.add){const rayHit=areaMode?(apontar(e),ray.intersectObjects(todosMeshes(),false)[0]):null;selecionar(rayHit?.object||null);}
  }
  return;
 }
 if(a.guardado)mudouCena();else pedir();
}
for(const event of ['pointerup','pointercancel','lostpointercapture'])canvas.addEventListener(event,encerrarArraste);
// ---------------------------------------------------------------- ferramentas da esquerda (gizmos)
const PAINEIS = {
  precisao:precisionMeasureMarkup,
  mover: () => `<h5>Mover</h5><p>Arraste as setas (X vermelho, Y verde, Z azul) ou a própria peça. Para um número exato use “Manipulação de objetos” à direita.</p>`,
  escala: () => `<h5>Escala</h5><p>Cadeado marcado: todas as alças preservam proporções. Cadeado livre: as alças dos eixos alteram a escala local; a do canto mantém proporções.</p><div class="linha">Tudo: <input type="number" id="gzEscala" value="${S.sel3d ? fmt(Math.abs(S.sel3d.scale.x) * 100, 1).replace(',', '.') : 100}" step="1"> % <button class="bt-pequeno" id="gzEscalaOk">Aplicar</button></div>`,
  cage: () => `<h5>Gaiola de escala · mm</h5><p>Arraste qualquer cubo nas seis faces. O lado oposto fica fixo; sem assentar automaticamente. Vermelho X · verde Y · azul Z. Solte para confirmar, Esc para cancelar.</p><label>Referência <select id="cageFrame"><option value="local">Eixos da peça</option><option value="world">Eixos da mesa</option></select></label><br><label class="chk"><input id="cageUniform" type="checkbox"> Manter proporções</label><br><button type="button" class="bt-pequeno" id="cageFrameObject">Enquadrar peça</button><p id="cageReadout" role="status" aria-live="polite" style="font-size:16px;line-height:1.5">Selecione uma peça e arraste uma face.</p><p class="nota">A escala preserva a malha fechada original, mas não repara lacunas existentes. Se sair da mesa, ajuste a posição antes de fatiar.</p>`,
  rotacionar: () => `<h5>Rotacionar</h5><p>Arraste um anel para girar em volta daquele eixo (vermelho X, verde Y, azul Z). Segure Shift para ir de 15 em 15°.</p><div class="linha"><button class="bt-pequeno" data-rot="x">X +90°</button><button class="bt-pequeno" data-rot="y">Y +90°</button><button class="bt-pequeno" data-rot="z">Z +90°</button></div>`,
  face: () => `<h5>Colocar em uma face</h5><p>Clique numa face plana da peça: ela gira e essa face fica deitada na mesa.</p>`,
  cortar: () => {
    const m = S.sel3d, b = m ? caixaMundo(m) : null, alt = b ? b.max.z : 10;
    return `<h5>Cortar</h5><p>Escolha a altura do corte (o plano laranja). As duas partes viram objetos separados, com o corte tampado.</p>
      <div class="linha">Altura <input type="range" id="gzCorteZ" min="0.2" max="${fmt(alt, 2).replace(',', '.')}" step="0.1" value="${fmt(alt / 2, 2).replace(',', '.')}"><input type="number" id="gzCorteN" step="0.1" value="${(alt / 2).toFixed(2)}"> mm</div>
      <label class="chk"><input type="checkbox" id="gzCima" checked> manter a parte de cima</label><br><label class="chk"><input type="checkbox" id="gzBaixo" checked> manter a parte de baixo</label><br>
      <label class="chk"><input type="checkbox" id="gzVirar" checked> virar a parte de cima (o corte deita na mesa)</label>
      <div class="linha"><button class="bt-pequeno" id="gzCortar" style="border-color:var(--laranja)">Cortar</button><button class="bt-pequeno" id="gzConectores" style="border-color:#38ff9c">Cortar + conectores</button></div><p>Encaixes macho/fêmea experimentais: conserve as duas partes e escolha o modelo antes de confirmar o corte.</p>`;
  },
  medir: () => `<h5>Medir e a régua</h5><p>Clique em dois pontos (na peça ou na mesa). A régua mostra a distância e quanto anda em X, Y e Z.</p><div id="gzMedida"><p>Primeiro ponto: clique.</p></div>
      <p>Tem a peça de verdade na mão? Meça com a régua de verdade o mesmo trecho e escreva aqui: a peça fica exatamente desse tamanho.</p>
      <div class="linha">Medida real <input type="number" id="gzReal" step="0.01" placeholder="Medida"> <select id="gzUnit"><option value="mm">mm</option><option value="cm">cm</option></select> <button class="bt-pequeno" id="gzAplicaReal">Deixar deste tamanho</button></div>`,
};
function escolherGizmo(g) {
  if(arraste?.tipo==='cage')finishCage(false);
  if (S.aba !== 'preparar') trocarAba('preparar');
  const anterior=S.gizmo;S.gizmo = S.gizmo === g ? null : g;
  if(anterior==='precisao'&&S.gizmo!=='precisao'){precisionMeasureController?.dispose();precisionMeasureController=null;}
  if(anterior==='medir'&&S.gizmo!=='medir'){grupoMedida.clear();medida.pts=[];medida.obj=null;medida.secondObj=null;medida.dist=0;}
  if(anterior==='face'&&S.gizmo!=='face'&&marcaFace){grupoMedida.remove(marcaFace);marcaFace=null;}
  $$('#barraGizmos [data-gizmo]').forEach(b => b.classList.toggle('ativo', b.dataset.gizmo === S.gizmo));
  const p = $('#painelGizmo');
  if (!S.gizmo) { p.hidden = true; grupoMedida.clear(); medida.pts = []; posicionarGizmo(); return; }
  if (!S.sel3d && ['escala', 'cage', 'rotacionar', 'cortar', 'mover'].includes(S.gizmo) && todosMeshes().length === 1) selecionar(todosMeshes()[0]);
  p.innerHTML = PAINEIS[S.gizmo](); p.hidden = false;
  ligarPainel();
  posicionarGizmo();
}
$$('#barraGizmos [data-gizmo]').forEach(b => (b.onclick = () => escolherGizmo(b.dataset.gizmo)));

function ligarPainel() {
  const g = S.gizmo;
  if (g === 'escala') $('#gzEscalaOk').onclick = () => { const m = S.sel3d; if (!m||selecionados().length!==1) return aviso('Escolha uma única peça.'); try{aplicarEscalaNumerica(m,'ex',$('#gzEscala').value,true);}catch(e){aviso(e.message,true);} };
  if (g === 'cage') { $('#cageFrameObject').onclick=enquadrar; $('#cageFrame').onchange=()=>{if(arraste?.tipo==='cage')finishCage(false);posicionarGizmo();}; $('#cageUniform').onchange=()=>{if(arraste?.tipo==='cage')finishCage(false);posicionarGizmo();}; }
  if (g === 'rotacionar') $$('#painelGizmo [data-rot]').forEach(b => (b.onclick = () => { const m = S.sel3d; if (!m) return aviso('Escolha um objeto.'); guardar(); const eixo = new THREE.Vector3(...{ x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] }[b.dataset.rot]); m.quaternion.premultiply(new THREE.Quaternion().setFromAxisAngle(eixo, Math.PI / 2)); assentar(m); mudouCena(); }));
  if (g === 'cortar') {
    const r = $('#gzCorteZ'), n = $('#gzCorteN');
    r.oninput = () => { n.value = (+r.value).toFixed(2); planoCorte(); };
    n.onchange = () => { r.value = n.value; planoCorte(); };
    $('#gzCortar').onclick = () => cortar();
    $('#gzConectores').onclick = abrirConectoresCorte;
    planoCorte();
  }
  if (g === 'medir') $('#gzAplicaReal').onclick = aplicarMedidaReal;
  if (g === 'precisao') { precisionMeasureController?.dispose(); precisionMeasureController=mountPrecisionMeasure($('#painelGizmo'),{stamp:precisionStamp,projectHit:precisionProjectHit,draw:drawPrecisionMeasure,clear:()=>clearPrecisionGroup(precisionMeasureGroup)}); }
}

// alças: setas (mover), cubinhos (escala), anéis (rotacionar), plano (cortar)
function clearGizmo(){for(const g of grupoGizmo.children)disposeCage(g);grupoGizmo.clear();}
function posicionarGizmo() {
  clearGizmo();
  const m = S.sel3d;
  if (!m || !['mover', 'escala', 'cage', 'rotacionar', 'cortar'].includes(S.gizmo)) { pedir(); return; }
  if(S.gizmo==='cage'){
    if(selecionados().length!==1){cageRead('Selecione uma única peça.');pedir();return;}
    try{const C=captureCage(m,THREE,$('#cageFrame')?.value||'local');grupoGizmo.add(cageGroup(C));cageRead(cageSize(C.size));atualizarGizmoEscala();}catch(e){cageRead(e.message);}
    pedir();return;
  }
  const b = caixaMundo(m), c = new THREE.Vector3(), t = new THREE.Vector3(); b.getCenter(c); b.getSize(t);
  const r = Math.max(t.x, t.y, t.z) * 0.5 + 8;
  const mat = cor => new THREE.MeshBasicMaterial({ color: cor, depthTest: false, transparent: true, opacity: 0.95 });
  const cores = { x: 0xd86a6a, y: 0x73b86f, z: 0x6c8fd6 };
  const dirs = { x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1] };
  const g = new THREE.Group(); g.position.copy(c); g.userData.raio = r;
  if (S.gizmo === 'mover') {
    for (const k of ['x', 'y', 'z']) {
      const d = new THREE.Vector3(...dirs[k]);
      const haste = new THREE.Mesh(new THREE.CylinderGeometry(0.5, 0.5, r, 10), mat(cores[k]));
      const ponta = new THREE.Mesh(new THREE.ConeGeometry(2.4, 7, 16), mat(cores[k]));
      const q = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 1, 0), d);
      haste.quaternion.copy(q); haste.position.copy(d.clone().multiplyScalar(r / 2));
      ponta.quaternion.copy(q); ponta.position.copy(d.clone().multiplyScalar(r + 3.5));
      haste.userData.alca = ponta.userData.alca = { tipo: 'mover', eixo: k };
      haste.renderOrder = ponta.renderOrder = 10;
      g.add(haste, ponta);
    }
  } else if (S.gizmo === 'escala') {
    for (const k of ['x', 'y', 'z']) {
      const cubo = new THREE.Mesh(new THREE.BoxGeometry(4, 4, 4), mat(cores[k]));
      cubo.position.copy(new THREE.Vector3(...dirs[k]).multiplyScalar(r)); cubo.userData.alca = { tipo: 'escala', eixo: k }; cubo.renderOrder = 10; g.add(cubo);
    }
    const canto = new THREE.Mesh(new THREE.BoxGeometry(4.5, 4.5, 4.5), mat(0xe39a58));
    canto.position.set(r * 0.72, r * 0.72, r * 0.72); canto.userData.alca = { tipo: 'escala', eixo: 'todos' }; canto.renderOrder = 10; g.add(canto);
  } else if (S.gizmo === 'rotacionar') {
    for (const k of ['x', 'y', 'z']) {
      const anel = new THREE.Mesh(new THREE.TorusGeometry(r, 0.9, 8, 96), mat(cores[k]));
      if (k === 'x') anel.rotation.y = Math.PI / 2; else if (k === 'y') anel.rotation.x = Math.PI / 2;
      anel.userData.alca = { tipo: 'rotacionar', eixo: k }; anel.renderOrder = 10; g.add(anel);
    }
  }
  grupoGizmo.add(g);
  if (S.gizmo === 'cortar') planoCorte();
  pedir();
}
function atualizarGizmoEscala() {
  // as alças ficam do mesmo tamanho na tela, longe ou perto
  const g = grupoGizmo.children[0]; if (!g) return;
  if(g.userData.cage){resizeCageHandles(g,camera,canvas.getBoundingClientRect().height);return;}
  if(!g.userData.raio)return;
}
let alcaAtiva = null;
function iniciarAlca(a, e) {
  if(a.tipo==='cage'){startCage(a,e);return;}
  const m = S.sel3d, c = new THREE.Vector3(); caixaMundo(m).getCenter(c);
  const eixo = new THREE.Vector3(...{ x: [1, 0, 0], y: [0, 1, 0], z: [0, 0, 1], todos: [1, 1, 1] }[a.eixo]).normalize();
  let plano;
  if (a.tipo === 'rotacionar') plano = new THREE.Plane().setFromNormalAndCoplanarPoint(eixo, c);
  else { // plano que contém o eixo e olha para a câmera
    const olho = camera.position.clone().sub(c), n = olho.clone().sub(eixo.clone().multiplyScalar(olho.dot(eixo))).normalize();
    plano = new THREE.Plane().setFromNormalAndCoplanarPoint(n.lengthSq() > 1e-6 ? n : new THREE.Vector3(0, 0, 1), c);
  }
  const p0 = noPlano(plano); if (!p0) return;
  arraste = { tipo: 'alca', guardado:false, pointerId:e.pointerId };
  alcaAtiva = { a, m, c, eixo, plano, p0, pos0: m.position.clone(), esc0: m.scale.clone(), q0: m.quaternion.clone(), uniformLock: $('#escalaUniforme').checked };
  controles.enabled = false; canvas.setPointerCapture(e.pointerId);
}
function moverAlca(e) {
  if(arraste?.tipo==='cage'){moveCage(e);return;}
  const A = alcaAtiva; if (!A) return;
  const p = noPlano(A.plano); if (!p) return;
  let dragScale=null;
  if(A.a.tipo==='escala'){
    const d0=A.p0.clone().sub(A.c).length(),d1=p.clone().sub(A.c).length(),f=Math.max(0.01,d1/Math.max(1e-6,d0));
    try{dragScale=scaleByFactor(A.esc0.toArray(),A.a.eixo,f,A.uniformLock);}catch(_){return;}
  }
  if(!arraste.guardado){if(p.distanceToSquared(A.p0)<1e-10)return;guardar();arraste.guardado=true;}
  const m = A.m;
  if (A.a.tipo === 'mover') {
    const d = p.clone().sub(A.p0).dot(A.eixo);
    m.position.copy(A.pos0).add(A.eixo.clone().multiplyScalar(d));
  } else if (A.a.tipo === 'escala') {
    m.scale.fromArray(dragScale);
  } else if (A.a.tipo === 'rotacionar') {
    const v0 = A.p0.clone().sub(A.c), v1 = p.clone().sub(A.c);
    let ang = Math.atan2(v0.clone().cross(v1).dot(A.eixo), v0.dot(v1));
    if (e.shiftKey) ang = Math.round(ang / (Math.PI / 12)) * (Math.PI / 12);
    m.quaternion.copy(A.q0).premultiply(new THREE.Quaternion().setFromAxisAngle(A.eixo, ang));
  }
  if (A.a.tipo !== 'mover' || A.a.eixo !== 'z') assentar(m);
  else { m.updateMatrixWorld(true); const b = caixaMundo(m); if (b.min.z < 0) m.position.z -= b.min.z; }
  m.material.color.set(fora(m) ? COR.fora : COR.sel);
  desenharManip(); pedir();
}


// Escalable cage: pointer movement is preview only, undo is saved after valid commit.
function cageRead(text){const el=$('#cageReadout');if(el)el.textContent=text;}
function cageSize(v){return 'X '+fmt(v.x,3)+' × Y '+fmt(v.y,3)+' × Z '+fmt(v.z,3)+' mm';}
function startCage(a,e){
  if(selecionados().length!==1)return;
  try{
    const C=captureCage(S.sel3d,THREE,$('#cageFrame')?.value||'local'), H=handleDescriptor(C,a.eixo,a.side);
    const eye=camera.position.clone().sub(H.point),normal=eye.clone().sub(H.direction.clone().multiplyScalar(eye.dot(H.direction)));
    if(normal.lengthSq()<1e-8){cageRead('Vista alinhada ao eixo: gire a câmera para arrastar esta face.');return;}
    const plane=new THREE.Plane().setFromNormalAndCoplanarPoint(normal.normalize(),H.point),p0=noPlano(plane);
    if(!p0)return;
    arraste={tipo:'cage',C,H,plane,p0,axis:a.eixo,side:a.side,uniform:$('#cageUniform').checked,pointerId:e.pointerId,valid:true,plan:null};
    controles.enabled=false;canvas.setPointerCapture(e.pointerId);
  }catch(e){cageRead(e.message);}
}
function moveCage(){
  const A=arraste;if(A?.tipo!=='cage')return;
  const p=noPlano(A.plane);if(!p){A.valid=false;return;}
  try{
    const delta=p.clone().sub(A.p0).dot(A.H.direction),P=planCage(A.C,A.axis,A.side,delta,A.uniform);
    previewCage(A.C,P);A.plan=P;A.valid=true;
    clearGizmo();grupoGizmo.add(cageGroup(A.C,P.targetBox));atualizarGizmoEscala();
    cageRead(A.axis.toUpperCase()+(A.side>0?'+':'−')+': Δ '+(P.delta>=0?'+':'')+fmt(P.delta,3)+' mm · '+cageSize(P.size));
    pedir();
  }catch(e){A.valid=false;cageRead(e.message+' Solte para cancelar.');}
}
function finishCage(commit){
  const A=arraste;if(A?.tipo!=='cage')return;
  arraste=null;alcaAtiva=null;controles.enabled=true;
  try{if(canvas.hasPointerCapture(A.pointerId))canvas.releasePointerCapture(A.pointerId);}catch(_){}
  let result=null,error=null;
  try{
    if(commit&&A.valid&&A.plan?.changed&&S.sel3d===A.C.mesh&&selecionados().length===1){
      const obj=A.C.mesh.userData.obj;
      result=prepareCageCommit(A.C,A.plan,{allowBake:obj.inst.length===1&&!obj.assembly});
    }
  }catch(e){error=e.message;}
  finally{restoreCage(A.C);}
  if(result){
    const m=A.C.mesh,obj=m.userData.obj;
    guardar(true);applyCageCommit(A.C,result);
    if(result.baked){obj.geo=result.geometry;obj.info=null;outlineSelection(m,true);}
    mudouCena();
    cageRead(A.axis.toUpperCase()+(A.side>0?'+':'−')+': Δ '+(A.plan.delta>=0?'+':'')+fmt(A.plan.delta,3)+' mm · '+cageSize(A.plan.size)+(fora(m)?' · Fora da mesa; reposicione antes de fatiar.':''));
  }else {posicionarGizmo();if(error)cageRead(error);else if(!commit||!A.valid)cageRead('Gesto cancelado; peça preservada.');}
}

// colocar em uma face
let marcaFace = null;
function passarMouse() {
  const hit = ray.intersectObjects(todosMeshes(), false)[0];
  if (S.gizmo === 'face') {
    if (marcaFace) { grupoMedida.remove(marcaFace); marcaFace = null; }
    if (hit && hit.face) {
      const n = hit.face.normal.clone().transformDirection(hit.object.matrixWorld);
      marcaFace = new THREE.Mesh(new THREE.CircleGeometry(6, 32), new THREE.MeshBasicMaterial({ color: 0xe39a58, transparent: true, opacity: 0.55, depthTest: false, side: THREE.DoubleSide }));
      marcaFace.position.copy(hit.point); marcaFace.quaternion.setFromUnitVectors(new THREE.Vector3(0, 0, 1), n); marcaFace.renderOrder = 12;
      grupoMedida.add(marcaFace);
    }
    pedir();
  }
}
function colocarNaFace(hit) {
  const m = hit.object, n = hit.face.normal.clone().transformDirection(m.matrixWorld).normalize();
  guardar();
  const q = new THREE.Quaternion().setFromUnitVectors(n, new THREE.Vector3(0, 0, -1));
  const c = new THREE.Vector3(); caixaMundo(m).getCenter(c);
  m.quaternion.premultiply(q);
  m.position.x = c.x; m.position.y = c.y;
  assentar(m);
  selecionar(m); mudouCena();
  if (marcaFace) { grupoMedida.remove(marcaFace); marcaFace = null; }
}

// cortar
let planoMostrado = null;
function planoCorte() {
  if (planoMostrado) { grupoGizmo.remove(planoMostrado); planoMostrado = null; }
  const m = S.sel3d, inp = $('#gzCorteZ'); if (!m || !inp) return;
  const b = caixaMundo(m), c = new THREE.Vector3(), t = new THREE.Vector3(); b.getCenter(c); b.getSize(t);
  planoMostrado = new THREE.Mesh(new THREE.PlaneGeometry(t.x + 16, t.y + 16), new THREE.MeshBasicMaterial({ color: 0xe39a58, transparent: true, opacity: 0.35, side: THREE.DoubleSide, depthWrite: false }));
  planoMostrado.position.set(c.x, c.y, +inp.value);
  grupoGizmo.add(planoMostrado); pedir();
}
function abrirCainMontagem(){
  let closed=false,dispose=null;
  const c=janela('CAIN · Laboratório virtual de montagem','<div id="cainMesaHost">Carregando...</div>',()=>{closed=true;dispose?.();});
  const host=c.querySelector('#cainMesaHost');
  import('./cain-mesa-ui.mjs').then(ui=>{if(!closed&&host.isConnected)dispose=ui.mountVirtualAssembly(host);}).catch(e=>{if(!closed&&host.isConnected)host.textContent=e.message;});
}
function abrirMontagem(){
  let groups;
  try{groups=assemblyReport(S.objetos.map(o=>({name:o.nome,assembly:o.assembly,copies:o.inst.length})));}catch(e){return aviso(e.message,true);}
  if(!groups.length)return aviso('Crie um par em Cortar + conectores para iniciar o mapa de montagem.');
  let dispose=()=>{},sequenceTask=null;
  const cancelSequence=()=>{const task=sequenceTask;sequenceTask=null;task?.cancel();};
  const c=janela('Mapa de montagem 3D',`<label>Montagem <select id="amGroup"></select></label><p id="amWarning" class="nota"></p><div style="height:300px;min-width:0;background:#0b2030"><canvas id="amCanvas" style="width:100%;height:100%;display:block"></canvas></div><label>Vista explodida <input id="amExplode" type="range" min="0" max="100" value="0"></label><div class="botoes"><button id="amFit">Enquadrar</button><button id="amExport">Exportar mapa JSON</button></div><h4>Peças e conexões</h4><div id="amList"></div><h4>Sequência de montagem — experimental</h4><label>Peça base <select id="amBase"></select></label><p class="nota">Precedências opcionais, uma por linha: A -> B significa que A deve ser instalada antes de B. Use os IDs da lista. Registre restrições de acesso ou interferências observadas. A ordem proposta verifica vínculos, não colisões.</p><textarea id="amBefore" rows="3" placeholder="P3 -> P5" style="width:100%"></textarea><div class="botoes"><button id="amPlan">Planejar sequência</button><label>Alternativa <select id="amAlt" disabled></select></label></div><button type="button" id="amGeometry" disabled>Comparar trajetórias das alternativas</button> <button type="button" id="amCancelGeometry" disabled>Cancelar análise</button><progress id="amGeoProgress" value="0" max="1" hidden></progress><div id="amPlanResult" role="status"></div><div id="amGeometryResult" role="status"></div><h4>Manual visual de montagem</h4><label>Etapa <input id="amStep" type="range" min="0" max="0" value="0" disabled></label> <button id="amPrev" disabled>Anterior</button> <button id="amNext" disabled>Próxima</button> <button id="amManual" disabled>Exportar manual ilustrado (HTML)</button><p id="amStepInfo" class="nota" role="status"></p><label>Movimento <select id="amMotion" disabled><option value="explode">Vista explodida</option><option value="nominal">Trajetória nominal</option></select></label> <label>Progresso <input id="amProgress" type="range" min="0" max="1000" value="0" disabled></label> <button id="amPlay" disabled>Reproduzir</button> <label>Velocidade <select id="amSpeed"><option value=".5">0,5×</option><option value="1" selected>1×</option><option value="2">2×</option></select></label> <label><input id="amMarkers" type="checkbox" checked> Pontos de conexão</label><p id="amMotionInfo" class="nota" role="status"></p><p class="nota">Ciano: peça atual; verde: instalada; dourado: peça de conexão; vermelho: possível interferência/revisão. Peças futuras ocultas. Separação ilustrativa, não trajetória física.</p><p class="nota">Vista de referência da montagem na posição original dos cortes. Não altera a disposição de impressão. Cópias, mudanças de escala e reparos posteriores não são homologados pelo mapa.</p>`,()=>{cancelSequence();dispose();});
  const sel=c.querySelector('#amGroup'),slide=c.querySelector('#amExplode'),list=c.querySelector('#amList'),warn=c.querySelector('#amWarning'),cv=c.querySelector('#amCanvas');
  for(const g of groups){const opt=document.createElement('option');opt.value=g.id;opt.textContent=g.id+' · '+g.parts.length+' peças';sel.append(opt);}
  if(S.sel3d?.userData.obj.assembly)sel.value=S.sel3d.userData.obj.assembly.group;
  let rr,cam,ctl,sc,parts=[],materials=[],center=new THREE.Vector3(),size=1,observer,sequence=null;
  const baseSel=c.querySelector('#amBase'),beforeInput=c.querySelector('#amBefore'),altSel=c.querySelector('#amAlt'),planResult=c.querySelector('#amPlanResult');
  const geoBtn=c.querySelector('#amGeometry'),geoResult=c.querySelector('#amGeometryResult'),geoCancel=c.querySelector('#amCancelGeometry'),geoProgress=c.querySelector('#amGeoProgress');
  geoCancel.onclick=()=>{cancelSequence();geoCancel.disabled=true;geoProgress.hidden=true;geoBtn.disabled=!sequence?.report.alternatives.length;geoResult.textContent='Triagem cancelada. Nenhum resultado parcial publicado.';};
  const stepSlider=c.querySelector('#amStep'),stepInfo=c.querySelector('#amStepInfo'),prevStep=c.querySelector('#amPrev'),nextStep=c.querySelector('#amNext'),manualBtn=c.querySelector('#amManual');let manual=null,activeMotion=null,animation=0,markerGroup=null,markerGeo=null,markerMat=null;
  const motionMode=c.querySelector('#amMotion'),motionProgress=c.querySelector('#amProgress'),motionPlay=c.querySelector('#amPlay'),motionSpeed=c.querySelector('#amSpeed'),markerToggle=c.querySelector('#amMarkers'),motionInfo=c.querySelector('#amMotionInfo');
  const motionReasons={'base':'Peça base ou visão geral.','missing-trajectory':'Memória geométrica ausente ou divergente.','multiple-motions':'Movimentos simultâneos incompatíveis.','invalid-frame':'Referencial inválido.','copies-or-scale':'Cópias ou escala alterada.','no-view':'Prévia 3D indisponível.'};
  function stopMotion(){if(animation)cancelAnimationFrame(animation);animation=0;motionPlay.textContent='Reproduzir';}
  function syncMotion(){stopMotion();activeMotion=null;motionProgress.value='0';const s=manual?.steps[Number(stepSlider.value)-1];let reason='base';if(s&&s.placed.length){const relevant=S.objetos.filter(o=>o.assembly?.group===manual.group&&(o.assembly.part===s.part||s.placed.includes(o.assembly.part)));const current=relevant.find(o=>o.assembly.part===s.part);if(!rr)reason='no-view';else if(!current||relevant.length!==s.placed.length+1||relevant.some(o=>o.inst.length!==1||o.inst[0].scale.toArray().some(v=>Math.abs(v-1)>1e-5)))reason='copies-or-scale';else{try{const q=resolveAssemblyStepMotion(sequence.group,current.assembly,s.placed);reason=q.reason;if(!reason)activeMotion=q;}catch(e){reason='invalid-frame';}}}motionMode.disabled=!activeMotion;if(!activeMotion)motionMode.value='explode';motionInfo.textContent=activeMotion?'Trajetória nominal disponível; sem certificação física.':(motionReasons[reason]||'Trajetória indisponível.');updateMotionControls();}
  function updateMotionControls(){const enabled=!!activeMotion&&motionMode.value==='nominal';motionProgress.disabled=motionPlay.disabled=!enabled;slide.disabled=enabled;}
  function updateMarkers(){if(!markerGroup)return;markerGroup.clear();const s=manual?.steps[Number(stepSlider.value)-1];if(!s||!markerToggle.checked)return;const obj=S.objetos.find(o=>o.assembly?.group===manual.group&&o.assembly.part===s.part),p=parts.find(p=>p.id===s.part);if(!obj||!p)return;for(const l of obj.assembly.links.filter(l=>s.links.some(k=>k.id===l.id))){const dot=new THREE.Mesh(markerGeo,markerMat);dot.position.fromArray(l.anchor).applyMatrix4(p.mesh.matrix);dot.scale.setScalar(Math.max(.3,Math.min(3,size*.012)));dot.renderOrder=100;markerGroup.add(dot);}}
  motionMode.onchange=()=>{stopMotion();updateMotionControls();explode();};motionProgress.oninput=()=>{stopMotion();explode();};markerToggle.onchange=explode;
  motionPlay.onclick=()=>{if(!activeMotion||motionMode.value!=='nominal')return;if(animation){stopMotion();return;}if(Number(motionProgress.value)>=1000)motionProgress.value='0';motionPlay.textContent='Pausar';let previous=performance.now(),value=Number(motionProgress.value);const tick=now=>{value=Math.min(1000,value+(now-previous)*Number(motionSpeed.value)/4);previous=now;motionProgress.value=String(Math.round(value));explode();if(value<1000)animation=requestAnimationFrame(tick);else stopMotion();};animation=requestAnimationFrame(tick);};
  const statusNames={'base':'peça base','not-screened':'não analisada','sampled-clear':'sem cruzamento detectado nas amostras','interference':'possível interferência','inconclusive':'inconclusiva','review':'revisão necessária'};
  function clearPlan(){cancelSequence();geoCancel.disabled=true;geoProgress.hidden=true;manual=null;syncMotion();stepSlider.value='0';stepSlider.max='0';stepSlider.disabled=prevStep.disabled=nextStep.disabled=manualBtn.disabled=true;stepInfo.textContent='';explode();sequence=null;geoBtn.disabled=true;geoResult.replaceChildren();altSel.replaceChildren();altSel.disabled=true;planResult.replaceChildren();}
  function showPlan(){planResult.replaceChildren();if(!sequence)return;const q=sequence.report,append=t=>{const p=document.createElement('p');p.textContent=t;planResult.append(p);};const labels={'precedence-cycle':'Precedências circulares.','disconnected':'Componentes desconectados: '+q.components.map(x=>x.join(', ')).join(' | '),'base-conflict':'A base escolhida depende de outra peça.','budget-exhausted':'Busca interrompida pelo limite; nenhuma conclusão.','no-connected-order':'Nenhuma sequência de uma peça por vez atende às precedências e à conectividade.'};if(q.status!=='ok')append(labels[q.status]||q.status);if(q.incomplete.length)append('Vínculos incompletos: '+q.incomplete.join(', '));if(q.copyWarnings.length)append('Revisar cópias: '+q.copyWarnings.join(', '));if(q.hasCycle)append('Há ciclos de vínculos: pode ser necessário encaixe simultâneo.');if(q.limited)append('Busca parcial: limite de estados atingido.');const a=q.alternatives[Number(altSel.value)];if(!a)return;append('Ordem estrutural sugerida: '+a.order.join(' → '));for(const s of a.steps){const name=sequence.group.parts.find(p=>p.id===s.part)?.name||s.part;append(s.number+'. '+s.part+' — '+name+(s.attachedTo.length?' · unir a '+s.attachedTo.map(p=>p.part+' ('+p.links.map(l=>l.id+' '+l.type+' '+(l.side==='male'?'macho':'fêmea')).join(', ')+')').join('; '):' · peça base')+(s.requiresReview?' · revisar acesso, movimento e encaixes simultâneos':'')+'.');}append('Sugestão estrutural, sem validação geométrica ou física. Verifique os movimentos antes de imprimir.');manual=assemblyManual(sequence.group,a,sequence.screening?.reports[Number(altSel.value)]);stepSlider.max=String(manual.steps.length);stepSlider.value='1';stepSlider.disabled=manualBtn.disabled=false;showStep();}
  function render(){if(rr&&sc)rr.render(sc,cam);}
  function fit(){if(!cam)return;const d=Math.max(30,size*(1.8+Number(slide.value)/70));cam.position.copy(center).add(new THREE.Vector3(1,-1,.8).normalize().multiplyScalar(d));ctl.target.copy(center);cam.near=Math.max(.01,d/10000);cam.far=d*20;cam.updateProjectionMatrix();ctl.update();render();}
  function explode(){
    const t=Number(slide.value)/100,n=Number(stepSlider.value),states=manual?new Map(assemblyStepState(manual,n).map(s=>[s.part,s])):new Map(),pose=activeMotion&&motionMode.value==='nominal'?assemblyMotionPose(activeMotion.trajectory,activeMotion.side,Number(motionProgress.value)/1000):null;
    if(pose)motionInfo.textContent=fmt(pose.progress*100,1)+'% · '+pose.phase+' · '+pose.warning+' Alertas vermelhos correspondem à triagem da etapa, não à detecção em tempo real.';
    for(const p of parts){const s=states.get(p.id),overview=!s||s.role==='overview',active=s?.role==='active';
      p.mesh.visible=overview||s.role!=='pending';p.mesh.material.color.copy(p.color);
      if(!overview)p.mesh.material.color.set(s.obstacle?0xf05252:active?0x00cfea:s.attachment?0xe9bc4e:0x35aa78);
      const offset=p.center.clone().sub(center);if(offset.lengthSq()<1e-9)offset.set(0,0,1);
      offset.normalize().multiplyScalar((overview||active?t:0)*size*.55);
      p.mesh.matrix.copy(p.base);if(pose){if(active)p.mesh.matrix.premultiply(new THREE.Matrix4().fromArray(pose.matrix));}else p.mesh.matrix.setPosition(new THREE.Vector3().setFromMatrixPosition(p.base).add(offset));p.mesh.matrixWorldNeedsUpdate=true;
    }updateMarkers();render();
  }
  function showStep(){
    syncMotion();const n=Number(stepSlider.value);prevStep.disabled=!manual||n===0;nextStep.disabled=!manual||n>=manual.steps.length;
    if(!manual||!n)stepInfo.textContent=manual?'Visão geral · todas as peças':'';
    else{const s=manual.steps[n-1];stepInfo.textContent='Etapa '+n+'/'+manual.steps.length+' · '+s.part+' — '+s.name+' · '+(statusNames[s.status]||s.status)+' · '+(s.links.length?s.links.map(l=>l.id+' ('+l.profile+' / '+l.other+')').join(', '):'base')+(s.obstacles.length?' · revisar '+s.obstacles.map(o=>o.other).join(', '):'');}
    explode();
  }
  stepSlider.oninput=showStep;prevStep.onclick=()=>{stepSlider.value=String(Math.max(0,Number(stepSlider.value)-1));showStep();};nextStep.onclick=()=>{stepSlider.value=String(Math.min(Number(stepSlider.max),Number(stepSlider.value)+1));showStep();};
  manualBtn.onclick=()=>{
    if(!manual)return;
    const esc=v=>String(v??'').replace(/[&<>"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
    stopMotion();const oldStep=stepSlider.value,oldSlide=slide.value,oldMode=motionMode.value,oldProgress=motionProgress.value,oldPosition=cam?.position.clone(),oldTarget=ctl?.target.clone();
    let sections=[],missing=0;
    try{
      motionMode.value='explode';slide.value='35';
      for(const s of manual.steps){
        let img='';
        if(rr&&sc&&cam&&cv.width&&cv.height&&!rr.getContext().isContextLost()){
          stepSlider.value=String(s.number);explode();fit();
          try{render();const data=cv.toDataURL('image/png');if(data.startsWith('data:image/png;base64,'))img='<img alt="Vista 3D ilustrativa da etapa '+s.number+'" src="'+data+'">';}catch(e){}
        }
        if(!img)missing++;
        const connections=s.links.map(l=>esc(l.id)+' — '+esc(l.profile)+' · '+esc(l.side)+' → '+esc(l.other)+' — '+esc(l.otherName)).join('<br>');
        const obstacles=s.obstacles.map(o=>esc(o.other)+(o.crossing!==null?' · cruzamento '+esc(fmt(o.crossing*100,1))+'%':'')+(o.containment!==null?' · contenção '+esc(fmt(o.containment*100,1))+'%':'')+(o.contact?' · contato':'')+(o.indeterminate||o.incomplete?' · análise incompleta/indeterminada':'')).join('<br>');
        sections.push('<section><h2>'+s.number+'. '+esc(s.part)+' — '+esc(s.name)+'</h2><p><strong>'+esc(statusNames[s.status]||s.status)+'</strong></p>'+img+(!img?'<p>Imagem indisponível; consulte a lista de peças.</p>':'')+'<p>Já instaladas: '+esc(s.placed.join(', ')||'nenhuma')+'</p><p>Conexões: '+(connections||'peça base')+'</p><p>Restantes: '+esc(s.pending.join(', ')||'nenhuma')+'</p>'+(obstacles?'<p>Revisar:<br>'+obstacles+'</p>':'')+'</section>');
      }
    }finally{stepSlider.value=oldStep;slide.value=oldSlide;showStep();if(activeMotion){motionMode.value=oldMode;motionProgress.value=oldProgress;updateMotionControls();explode();}if(cam&&ctl&&oldPosition&&oldTarget){cam.position.copy(oldPosition);ctl.target.copy(oldTarget);ctl.update();render();}}
    const html='<!doctype html><html lang="pt-BR"><meta charset="utf-8"><title>Manual Mesa 3D</title><style>body{font:16px system-ui,sans-serif;color:#172536;max-width:850px;margin:30px auto;padding:0 20px}h1,h2{color:#153c54}img{display:block;width:100%;max-width:680px;border-radius:8px}section{break-inside:avoid;border-top:1px solid #b9c6cf;margin:24px 0;padding-top:16px}p{line-height:1.5}@media print{body{margin:0}section{break-before:page}h2{margin-top:0}}</style><body><h1>Mesa 3D — Manual de montagem</h1><p>Grupo '+esc(manual.group)+' · '+manual.steps.length+' peças</p><p>Ordem: '+esc(manual.order.join(' → '))+'</p><p><strong>Experimental.</strong> Vistas ilustrativas, não trajetórias físicas. Nenhuma certificação de ausência de colisões, resistência ou montagem. Ciano: peça atual; verde: instaladas; dourado: conexão; vermelho: revisão.</p>'+(manual.incomplete.length?'<p>Vínculos incompletos: '+esc(manual.incomplete.join(', '))+'</p>':'')+(manual.copyWarnings.length?'<p>Revisar cópias: '+esc(manual.copyWarnings.join(', '))+'</p>':'')+sections.join('')+'</body></html>';
    const url=URL.createObjectURL(new Blob([html],{type:'text/html;charset=utf-8'})),a=document.createElement('a');a.href=url;a.download='mesa3d-manual-'+manual.group+'.html';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
    if(missing)aviso('Manual exportado com '+missing+' imagem(ns) indisponível(is). Abra o HTML para imprimir.',true);else aviso('Manual exportado. Abra o HTML para imprimir ou salvar como PDF.');
  };
  function refresh(){
    const g=groups.find(x=>x.id===sel.value);if(!g)return;
    clearPlan();beforeInput.value='';baseSel.replaceChildren();const auto=document.createElement('option');auto.value='';auto.textContent='Automática';baseSel.append(auto);for(const p of g.parts){const opt=document.createElement('option');opt.value=p.id;opt.textContent=p.id+' — '+p.name;baseSel.append(opt);}list.replaceChildren();const append=t=>{const p=document.createElement('p');p.textContent=t;list.append(p);};
    for(const p of g.parts)append(p.id+' — '+p.name+(p.copies>1?' (cópias: '+p.copies+')':''));
    for(const l of g.links)append(l.id+' · '+l.ends.map(e=>e.part+' '+(e.side==='male'?'macho':'fêmea')).join(' ↔ ')+' · '+(l.complete?'par presente':'conexão incompleta')+' · '+({recorded:'trajetória registrada',legacy:'sem memória geométrica (legado)',partial:'memória parcial',mismatch:'referenciais divergentes',incomplete:'trajetória incompleta'}[l.trajectoryStatus]||'trajetória não registrada'));
    const objs=S.objetos.filter(o=>o.assembly?.group===g.id);
    const changed=objs.some(o=>o.inst.length!==1||o.inst.some(m=>m.scale.toArray().some(x=>Math.abs(x-1)>1e-5)));
    warn.textContent=(g.links.some(l=>!l.complete)?'Atenção: conexão sem par. ':'')+(changed?'Há cópias ou escala alterada; a vista usa as dimensões de corte. ':'');
    if(!rr)return;
    for(const p of parts)sc.remove(p.mesh);materials.forEach(m=>m.dispose());parts=[];materials=[];
    const box=new THREE.Box3();
    for(const [i,o] of objs.entries()){
      const material=new THREE.MeshLambertMaterial({color:new THREE.Color().setHSL((i*.19+.52)%1,.78,.52),side:THREE.DoubleSide});materials.push(material);
      const mesh=new THREE.Mesh(o.geo,material);const base=new THREE.Matrix4().fromArray(o.assembly.matrix);mesh.matrixAutoUpdate=false;mesh.matrix.copy(base);mesh.matrixWorldNeedsUpdate=true;sc.add(mesh);mesh.updateMatrixWorld(true);
      const b=new THREE.Box3().setFromObject(mesh,true);box.union(b);parts.push({id:o.assembly.part,mesh,base,color:material.color.clone(),center:b.getCenter(new THREE.Vector3())});
    }
    if(!box.isEmpty()){box.getCenter(center);size=Math.max(1,box.getSize(new THREE.Vector3()).length());}
    explode();fit();
  }
  try{
    rr=new THREE.WebGLRenderer({canvas:cv,antialias:true,preserveDrawingBuffer:true});rr.setPixelRatio(Math.min(2,devicePixelRatio));rr.setClearColor(0x0b2030);
    sc=new THREE.Scene();markerGroup=new THREE.Group();markerGeo=new THREE.SphereGeometry(1,12,8);markerMat=new THREE.MeshBasicMaterial({color:0xffed99,depthTest:false,depthWrite:false});sc.add(markerGroup);sc.add(new THREE.HemisphereLight(0xffffff,0x304050,2));const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(1,-1,2);sc.add(light);
    cam=new THREE.PerspectiveCamera(45,1,.1,10000);cam.up.set(0,0,1);ctl=new OrbitControls(cam,cv);ctl.addEventListener('change',render);
    const resize=()=>{const w=cv.clientWidth,h=cv.clientHeight;if(w&&h){rr.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();render();}};
    observer=new ResizeObserver(resize);observer.observe(cv);resize();
    dispose=()=>{stopMotion();observer.disconnect();ctl.dispose();markerGroup?.clear();markerGeo?.dispose();markerMat?.dispose();materials.forEach(m=>m.dispose());rr.dispose();rr.forceContextLoss();rr=null;};
  }catch(e){warn.textContent='Prévia 3D indisponível; mapa textual preservado.';if(rr){rr.dispose();rr=null;}}
  baseSel.onchange=clearPlan;beforeInput.oninput=clearPlan;altSel.onchange=showPlan;c.querySelector('#amPlan').onclick=()=>{clearPlan();try{const group=groups.find(g=>g.id===sel.value);const before=beforeInput.value.split(/\r?\n/).map(s=>s.trim()).filter(Boolean).map(s=>{const m=s.match(/^([A-Za-z0-9_-]+)\s*->\s*([A-Za-z0-9_-]+)$/);if(!m)throw Error('Use ID -> ID, uma precedência por linha.');return m.slice(1);});const options={base:baseSel.value||null,before};const report=planAssemblySequence(group,options);sequence={group,options,report};for(let i=0;i<report.alternatives.length;i++){const opt=document.createElement('option');opt.value=String(i);opt.textContent='Ordem '+(i+1);altSel.append(opt);}altSel.disabled=!report.alternatives.length;geoBtn.disabled=!report.alternatives.length;showPlan();}catch(e){planResult.textContent=e.message;}};
  geoBtn.onclick=async()=>{if(!sequence||sequenceTask)return;stopMotion();const owner=sequence;let task=null;geoResult.replaceChildren();const append=t=>{const p=document.createElement('p');p.textContent=t;geoResult.append(p);};try{
    const objs=S.objetos.filter(o=>o.assembly?.group===sequence.group.id);
    const rows=objs.map(o=>{
      if(!o.geo?.index||o.geo.index.count>60000)throw Error('Malha inválida ou acima de 20 mil triângulos: '+o.nome);
      const temp=new THREE.Mesh(o.geo);temp.matrixAutoUpdate=false;
      return {name:o.nome,assembly:o.assembly,copies:o.inst.length,eligible:o.inst.length===1&&o.inst[0].scale.toArray().every(v=>Math.abs(v-1)<1e-5),mesh:MA.triangulosNoMundo(temp)};
    });
    if(JSON.stringify(assemblyReport(rows)[0])!==JSON.stringify(sequence.group))throw Error('Mapa alterado; reabra a ferramenta.');
    geoBtn.disabled=true;geoCancel.disabled=false;geoProgress.hidden=false;geoProgress.value=0;geoProgress.max=1;geoResult.textContent='Preparando análise em trabalhador dedicado…';
    task=startCollisionTask('sequences',[rows,owner.report.alternatives],{onProgress:p=>{if(sequenceTask!==task)return;geoProgress.max=p.total||1;geoProgress.value=p.done;geoResult.textContent=p.done+'/'+p.total+' etapas processadas.';}});sequenceTask=task;
    const q=await task.promise;if(sequenceTask!==task||sequence!==owner)return;geoResult.replaceChildren();sequence.screening=q;const previousStep=stepSlider.value;showPlan();stepSlider.value=previousStep;showStep();
    const labels={'base':'base','sampled-clear':'sem cruzamento detectado nas amostras','interference':'possível interferência','inconclusive':'inconclusivo','review':'revisão necessária'};
    const reasons={'missing-trajectory':'memória ausente ou divergente','copies-or-scale':'cópias ou escala','multiple-motions':'movimentos simultâneos distintos','budget':'orçamento insuficiente','invalid-frame':'referencial inválido','incomplete-screening':'análise incompleta ou indeterminada','contact-or-elasticity':'contato ou elasticidade','sampled-interference':'cruzamento ou contenção'};
    append('Prioridade para revisão: '+q.ranking.map(i=>'Ordem '+(i+1)).join(' → ')+' · '+q.checks+' verificações reais · '+q.cacheHits+' pares reaproveitados · '+q.frameHits+' referenciais reaproveitados · '+q.bvhHits+' árvores BVH reutilizadas · '+q.resumedPositions+' posições adicionais por retomada. Não é certificação de montagem.');
    for(const a of q.reports){append('Ordem '+(a.index+1)+': '+a.counts.interference+' interferência(s), '+a.counts.inconclusive+' inconclusiva(s), '+a.counts.review+' revisão(ões).');for(const s of a.steps){append(s.part+' · '+labels[s.status]+(s.reason?' — '+reasons[s.reason]:''));for(const p of s.pairs)if(p.firstCrossing!==null||p.firstContainment!==null||!p.complete||p.earlyContact||p.indeterminate)append('  ↳ '+p.other+' · '+p.positions+'/'+p.requested+' posições'+(p.firstCrossing!==null?' · cruzamento '+fmt(p.firstCrossing*100,1)+'%':'')+(p.firstContainment!==null?' · contenção '+fmt(p.firstContainment*100,1)+'%':'')+(p.earlyContact?' · contato a revisar':'')+(p.indeterminate?' · indeterminado':''));}}
    append('Apenas trajetórias nominais de uma peça por etapa. Não verifica intervalos, deformação ou movimentos alternativos.');
  }catch(e){if(sequence!==owner||task&&sequenceTask!==task)return;delete sequence.screening;showPlan();geoResult.replaceChildren();append(e.message);}finally{if(task&&sequenceTask===task){sequenceTask=null;geoCancel.disabled=true;geoProgress.hidden=true;geoBtn.disabled=!sequence?.report.alternatives.length;}}};
  sel.onchange=refresh;slide.oninput=explode;c.querySelector('#amFit').onclick=fit;
  c.querySelector('#amExport').onclick=()=>{const g=groups.find(x=>x.id===sel.value);const data={schema:1,...g,transforms:S.objetos.filter(o=>o.assembly?.group===g.id).map(o=>o.assembly),...(sequence?.group.id===g.id&&sequence.report.alternatives.length?{sequence:{...sequence.options,selected:sequence.report.alternatives[Number(altSel.value)],geometricValidated:false,searchLimited:sequence.report.limited,incomplete:sequence.report.incomplete,copyWarnings:sequence.report.copyWarnings,...(sequence.screening?{sampledScreening:sequence.screening}:{})}}:{})};const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'})),a=document.createElement('a');a.href=url;a.download='mesa3d-montagem-'+g.id+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  refresh();if(!rr)warn.textContent+=' Prévia 3D indisponível neste ambiente; mapa textual disponível.';
}
function abrirConectoresEntre(){
  const options=S.objetos.filter(o=>o.inst.length===1&&o.inst[0].scale.toArray().every(x=>Math.abs(x-1)<1e-5));
  if(options.length<2)return aviso('São necessárias duas peças de grupos distintos ou independentes, com escala 100% e sem cópias.',true);
  const c=janela('Conectar peças existentes',`<p>Escolha a direção normal comum às faces de encontro de A e B na próxima janela. A ferramenta usa as faces extremas nessa direção e alinha somente por translação de referência, sem mover as peças de impressão. As bordas precisam coincidir, inclusive a subdivisão.</p><label>Peça A — macho <select id="epA"></select></label><br><label>Peça B — fêmea <select id="epB"></select></label><p class="nota">Une grupos diferentes ou acrescenta uma peça independente, preservando vínculos anteriores. Não fecha ciclos dentro do mesmo grupo. Aceita até quatro furos internos convexos em contorno externo convexo. Faces planas inclinadas são aceitas com normal manual ou sugerida automaticamente. Contornos incompatíveis são rejeitados.</p><div class="botoes"><button class="principal" id="epGo">Configurar encaixes</button></div><p id="epStatus" role="status"></p>`);
  const a=c.querySelector('#epA'),b=c.querySelector('#epB');
  for(const el of [a,b])for(const o of options){const opt=document.createElement('option');opt.value=String(o.id);opt.textContent=o.nome+(o.assembly?' · '+o.assembly.group:' · independente');el.append(opt);}
  if(options.some(o=>o.inst[0]===S.sel3d))a.value=String(S.sel3d.userData.obj.id);
  b.value=String(options.find(o=>String(o.id)!==a.value).id);
  c.querySelector('#epGo').onclick=()=>{const A=options.find(o=>String(o.id)===a.value),B=options.find(o=>String(o.id)===b.value);if(!A||!B||A===B)return c.querySelector('#epStatus').textContent='Selecione duas peças diferentes.';fecharJanela();abrirConectoresCorte({existing:true,low:A.inst[0],high:B.inst[0]});};
}
function existingMeshesOK(pair){
  for(const m of [pair.low,pair.high]){
    if(!todosMeshes().includes(m)||m.userData.obj.inst.length!==1||m.scale.toArray().some(x=>Math.abs(x-1)>=1e-5))throw Error('As peças mudaram; reabra a ferramenta.');
    const i=MA.info(m.geometry);if(i.abertas||i.demais||i.partes!==1||!(i.volume>0))throw Error('Cada peça original precisa ser uma malha fechada e única.');
    m.updateMatrixWorld(true);
  }
  if(pair.low===pair.high)throw Error('Selecione duas peças diferentes.');
  const a=validAssembly(pair.low.userData.obj.assembly),b=validAssembly(pair.high.userData.obj.assembly);if(a&&b&&a.group===b.group)throw Error('As peças já pertencem ao mesmo grupo; ciclos não suportados.');
}
function planeGroupJoin(pair,result,normal){
  const ms=[pair.low,pair.high],joint='J'+S.proxId,group='G'+S.proxId,items=result.connectors??[result];
  const selected=ms.map((m,i)=>{
    const shift=new THREE.Vector3(...(i?result.shift:[0,0,0])),ref=new THREE.Matrix4().makeTranslation(shift.x,shift.y,shift.z).multiply(m.matrixWorld),inverse=ref.clone().invert(),old=validAssembly(m.userData.obj.assembly);
    protectJoinFace(old?.links??[],p=>new THREE.Vector3(...p).applyMatrix4(ref).toArray(),result.center,normal);
    const links=items.map((t,k)=>({id:items.length===1?joint:joint+'-'+(k+1),side:i?'female':'male',type:t.type??result.type,anchor:new THREE.Vector3(...t.center).applyMatrix4(inverse).toArray(),radius:t.protectionRadius??Math.hypot(t.radius+t.gap*2+t.wall,t.depth+t.gap+t.wall),trajectory:makeLinkTrajectory(result,t,joint,inverse.toArray())}));
    for(const l of old?.links??[])for(const q of links)if(Math.hypot(...l.anchor.map((v,j)=>v-q.anchor[j]))<=l.radius+q.radius+.05)throw Error('Novo encaixe invade a proteção de um vínculo anterior.');
    return {m,ref,inverse,links};
  });
  const rows=S.objetos.map(o=>({id:'P'+o.id,assembly:o.assembly,eligible:o.inst.length===1&&o.inst[0].scale.toArray().every(v=>Math.abs(v-1)<1e-5)}));
  const metadata=planGroupJoin(rows,'P'+ms[0].userData.obj.id,'P'+ms[1].userData.obj.id,selected[0].ref.toArray(),selected[1].ref.toArray(),group,selected.map(p=>p.links));
  return {selected,metadata};
}
function aplicarConectoresEntre(pair,prepared){
  existingMeshesOK(pair);
  const {result,source}=prepared,ms=[pair.low,pair.high];
  if(ms.some((m,i)=>m.geometry!==source[i].geometry||!m.matrixWorld.equals(source[i].matrix)))throw Error('Geometria ou posição mudou; recalcule.');
  const {selected,metadata}=planeGroupJoin(pair,result,prepared.normal);
  const plans=selected.map((p,i)=>{
    const g=(i?prepared.high:prepared.low).clone();g.applyMatrix4(p.inverse);g.computeBoundingBox();g.computeBoundingSphere();g.computeVertexNormals();
    const info=MA.info(g);if(info.abertas||info.demais||info.partes!==1||!(info.volume>0))throw Error('Malha local inválida; nada foi alterado.');
    return {m:p.m,g,info};
  });
  const changes=metadata.map(p=>({o:S.objetos.find(o=>'P'+o.id===p.id),assembly:p.assembly}));if(changes.some(p=>!p.o))throw Error('Grupo alterado; recalcule.');
  guardar();S.proxId++;
  for(const p of plans){const o=p.m.userData.obj;o.geo=p.g;o.info=p.info;p.m.geometry=p.g;}
  for(const p of changes)p.o.assembly=p.assembly;
  mudouCena();aviso((result.count??1)+' par(es) criados; montagem com '+changes.length+' peças. Posições de impressão mantidas; Ctrl+Z desfaz.');
}
function abrirConectoresCorte(mode=null) {
  const pair=mode?.existing===true?mode:null,m=pair?pair.low:S.sel3d;
  if(!m)return aviso('Escolha o objeto para cortar.',true);
  if(m.userData.obj.inst.length!==1)return aviso('Separe as cópias antes de registrar um corte de montagem.',true);
  if(pair){try{existingMeshesOK(pair);}catch(e){return aviso(e.message,true);}}
  if(!pair&&(!$('#gzCima').checked||!$('#gzBaixo').checked))return aviso('Conserve as duas partes para gerar um par de conectores.',true);
  const b=caixaMundo(m),z=pair?b.max.z:+$('#gzCorteN').value;
  if(!pair&&!(z>b.min.z+.05&&z<b.max.z-.05))return aviso('Escolha uma altura dentro da peça.',true);
  let preview=null,collisionTask=null;
  function cancelCollision(){const task=collisionTask;collisionTask=null;task?.cancel();}
  const c=janela('Conectores macho e fêmea — experimental',`
    <p>${pair?'As duas peças existentes receberão os encaixes, mantendo nomes e posições de impressão.':'O corte cria uma parte inferior A (macho) e uma superior B (fêmea), com o mesmo eixo e medidas correspondentes. Pode repetir em outras seções.'}</p>
    <fieldset><legend>Plano de encontro</legend><label>Inclinação da normal (°) <input id="cxTilt" type="number" min="0" max="180" step="any" value="0"></label> <label>Azimute (°) <input id="cxAzimuth" type="number" min="-360" max="360" step="any" value="0"></label><p class="nota">0° / 0° mantém o plano horizontal. Inclinação 90° e azimute 0°: normal +X; azimute 90°: normal +Y. Os ângulos definem a direção de A para B; não giram as peças. ${pair?'As duas faces devem ser extremas, planas e opostas nessa direção.':'O plano passa pelo centro X/Y da caixa da peça, na altura de corte selecionada.'} A prévia usa o referencial do plano. ${pair?'Você pode procurar faces extremas correspondentes e escolher uma sugestão. Nenhuma peça será girada.':'Para um novo corte, indique a orientação desejada.'}</p>${pair?'<button type="button" id="cxDetectFaces">Buscar faces correspondentes</button> <label>Sugestões <select id="cxFaceCandidates" disabled><option value="">Nenhuma busca realizada</option></select></label><p id="cxDetectStatus" role="status"></p>':''}</fieldset>
    <label>Modelo <select id="cxTipo"><option value="round">Pino circular</option><option value="square">Pino quadrado antirrotação</option><option value="hex">Pino hexagonal antirrotação</option><option value="taper">Pino cônico guiado</option><option value="snap_release">Clique anular — removível (protótipo)</option><option value="snap_retained">Clique anular — retenção reforçada (protótipo)</option><option value="dovetail_slide">Cauda de andorinha — trilho lateral (protótipo)</option><option value="t_slot_slide">Trilho em T — deslizante (protótipo)</option><option value="thread">Rosca helicoidal — giro (protótipo)</option><option value="bayonet">Baioneta — inserção + 90° (protótipo)</option><option value="snap_oneway">Trava unidirecional — montagem sem rampa de retorno (protótipo)</option><option value="mixed">Composição mista — pinos axiais</option></select></label><br>
    <label>Quantidade por face <select id="cxCount" title="Distribuição automática de pinos na seção de corte"><option value="1">1 conector</option><option value="2">2 conectores</option><option value="4">4 conectores</option></select></label><p id="cxMultiNote" class="nota" hidden>Distribuição automática de pinos iguais em regiões convexas, com folga e parede entre eles. Disponível para circular, quadrado, hexagonal e cônico.</p>
    <label>Posicionamento <select id="cxPlacement" title="Escolha a distribuição automática ou coordenadas manuais"><option value="auto">Automático</option><option value="manual">Manual X/Y</option></select></label><div id="cxOffsets" hidden><p class="nota">Coordenadas em mm relativas ao centro da caixa da face de corte, nos eixos X/Y locais do plano de encontro. Para vários pinos, use pontos bem separados; as regiões de segurança podem rejeitar posições mesmo sem sobreposição aparente.</p><div id="cxOffsetRow0"><label>Conector 1 — X <input id="cxX0" type="number" step=".1" min="-100000" max="100000" value="0"></label> <label>Y <input id="cxY0" type="number" step=".1" min="-100000" max="100000" value="0"></label></div><div id="cxOffsetRow1"><label>Conector 2 — X <input id="cxX1" type="number" step=".1" min="-100000" max="100000" value="0"></label> <label>Y <input id="cxY1" type="number" step=".1" min="-100000" max="100000" value="0"></label></div><div id="cxOffsetRow2"><label>Conector 3 — X <input id="cxX2" type="number" step=".1" min="-100000" max="100000" value="0"></label> <label>Y <input id="cxY2" type="number" step=".1" min="-100000" max="100000" value="0"></label></div><div id="cxOffsetRow3"><label>Conector 4 — X <input id="cxX3" type="number" step=".1" min="-100000" max="100000" value="0"></label> <label>Y <input id="cxY3" type="number" step=".1" min="-100000" max="100000" value="0"></label></div><button type="button" id="cxUseAuto" title="Copiar os centros calculados automaticamente para edição manual">Usar posições automáticas como ponto de partida</button></div>
    <div id="cxMixed" hidden><p class="nota">Configure cada pino separadamente; todos entram no mesmo sentido axial. Folga e parede mínima são comuns. Zero propõe dimensão automática.</p><fieldset id="cxMixRow0" style="margin:8px 0"><legend>Conector 1</legend><label>Perfil <select id="cxMixType0"><option value="round" selected>Circular</option><option value="square">Quadrado</option><option value="hex">Hexagonal</option><option value="taper">Cônico</option></select></label> <label>Diâmetro <input id="cxMixDiam0" type="number" min="0" max="1000" step=".1" value="0" title="Diâmetro circunscrito em mm; 0 automático"></label> <label>Profundidade <input id="cxMixDepth0" type="number" min="0" max="1000" step=".1" value="0" title="Profundidade em mm; 0 automático"></label></fieldset><fieldset id="cxMixRow1" style="margin:8px 0"><legend>Conector 2</legend><label>Perfil <select id="cxMixType1"><option value="round">Circular</option><option value="square" selected>Quadrado</option><option value="hex">Hexagonal</option><option value="taper">Cônico</option></select></label> <label>Diâmetro <input id="cxMixDiam1" type="number" min="0" max="1000" step=".1" value="0" title="Diâmetro circunscrito em mm; 0 automático"></label> <label>Profundidade <input id="cxMixDepth1" type="number" min="0" max="1000" step=".1" value="0" title="Profundidade em mm; 0 automático"></label></fieldset><fieldset id="cxMixRow2" style="margin:8px 0"><legend>Conector 3</legend><label>Perfil <select id="cxMixType2"><option value="round">Circular</option><option value="square">Quadrado</option><option value="hex" selected>Hexagonal</option><option value="taper">Cônico</option></select></label> <label>Diâmetro <input id="cxMixDiam2" type="number" min="0" max="1000" step=".1" value="0" title="Diâmetro circunscrito em mm; 0 automático"></label> <label>Profundidade <input id="cxMixDepth2" type="number" min="0" max="1000" step=".1" value="0" title="Profundidade em mm; 0 automático"></label></fieldset><fieldset id="cxMixRow3" style="margin:8px 0"><legend>Conector 4</legend><label>Perfil <select id="cxMixType3"><option value="round">Circular</option><option value="square">Quadrado</option><option value="hex">Hexagonal</option><option value="taper" selected>Cônico</option></select></label> <label>Diâmetro <input id="cxMixDiam3" type="number" min="0" max="1000" step=".1" value="0" title="Diâmetro circunscrito em mm; 0 automático"></label> <label>Profundidade <input id="cxMixDepth3" type="number" min="0" max="1000" step=".1" value="0" title="Profundidade em mm; 0 automático"></label></fieldset></div>
    <label id="cxGlobalDiam"><span id="cxWidthLabel">Diâmetro circunscrito (mm; 0 = automático)</span> <input id="cxDiam" type="number" min="0" max="1000" value="0" step=".1"></label><br>
    <label id="cxGlobalDepth">Profundidade (mm; 0 = automática) <input id="cxProf" type="number" min="0" max="1000" value="0" step=".1"></label><br>
    <label>Folga por face (mm) <input id="cxFolga" type="number" min=".05" max="1" value=".25" step=".05"></label><br>
    <label>Parede mínima de projeto (mm) <input id="cxParede" type="number" min="1" max="100" value="1.6" step=".1"></label>
    <div id="cxSnap" hidden><label>Interferência radial do clique (mm) <input id="cxInterference" type="number" min=".05" max=".5" step=".05" value=".1"></label><p class="nota">Protótipo anular: a inserção exige deformação elástica. Retenção reforçada não significa irreversível. Faça uma amostra com o filamento escolhido; não force uma peça rígida.</p></div>
    <div id="cxSlide" hidden><label>Direção do deslizamento <select id="cxAxis" title="Eixo longitudinal do trilho no plano de encontro"><option value="y">Eixo Y</option><option value="x">Eixo X</option></select></label><p class="nota">Trilho atravessa toda a seção, aberto nos dois extremos. Somente prismas retangulares sólidos são aceitos nesta versão. Não há batente axial; confira espaço de montagem, tolerância e suportes.</p></div>
    <div id="cxThread" hidden><label>Passo da rosca (mm; 0 = automático) <input id="cxPitch" type="number" min="0" max="6" step=".1" value="0" title="Avanço axial por volta; passo manual entre 1,5 e 6 mm"></label><p class="nota">Rosca direita de uma entrada, perfil experimental, não padronizado. A profundidade deve permitir pelo menos 1,5 voltas. Revise a impressão, a folga e o espaço para girar a peça.</p></div>
    <div id="cxOneWay" hidden><p class="nota">Ombro de retenção a 90°, sem rampa de desmontagem. Destinado à montagem não reversível por projeto; não garante irreversibilidade física. A inserção exige flexibilidade, e a retirada pode danificar a peça. Valide em amostra descartável; não use em união crítica.</p></div>
    <div id="cxBayonet" hidden><p class="nota">Duas linguetas opostas. Alinhe as linguetas com as entradas, insira axialmente e gire 90° até a posição de referência. Sem batente ou trava antirretorno; pode voltar à posição de saída. Verifique espaço para girar a peça inteira. Protótipo não homologado fisicamente.</p></div>
    <p class="nota">Seções convexas: todos os modos compatíveis. Seções côncavas simples ou com até quatro furos internos convexos: um conector localizado ou 2/4 pinos axiais, inclusive mistos, se houver regiões seguras distintas. Furos exigem borda externa convexa; trilhos exigem prismas retangulares sólidos. Calibre a folga e revise orientação e suportes.</p>
    <h4>Superfície de encontro — vista normal ao plano</h4><label>Ponto ativo <select id="cxActivePoint" title="Selecione o conector a deslocar"><option value="0">1</option><option value="1">2</option><option value="2">3</option><option value="3">4</option></select></label>
    <p class="nota">No modo Manual X/Y, clique na face ou arraste um centro. Círculos mostram a envoltória aproximada; a validação final é feita pelo motor. Verde: cálculo válido. Âmbar: pontos ainda não verificados.</p>
    <svg id="cxFace" viewBox="0 0 480 260" aria-label="Contorno real da face e centros dos conectores" style="width:100%;max-height:260px;display:block;background:#0b2030;touch-action:none;border:1px solid #285469;border-radius:8px"></svg>
    <h4>Prévia 3D antes de aplicar</h4><div style="height:240px;min-width:0;background:#0b2030"><canvas id="cxMesh" aria-label="Prévia das duas malhas calculadas" style="width:100%;height:100%;display:block"></canvas></div>
    <label>Visualização <select id="cxMotionMode" disabled><option value="explode">Vista explodida</option><option value="path">Trajetória nominal de montagem</option></select></label><br><label>Separação / progresso <input id="cxSeparation" type="range" min="0" max="100" step="1" value="60" title="Na trajetória, 0 = início e 100 = posição final; na vista explodida, separação visual"></label> <button type="button" id="cxMotionPlay" disabled>Reproduzir trajetória</button> <button type="button" id="cxFitPreview">Enquadrar</button><p id="cxMotionStatus" class="nota" role="status"></p><p id="cxPreviewNote" class="nota" role="status"></p><button type="button" id="cxCollision" disabled>Verificar superfícies na trajetória</button><p id="cxCollisionStatus" class="nota" role="status"></p><button type="button" id="cxCancelCollision" disabled>Cancelar análise</button> <progress id="cxCollisionProgress" value="0" max="1" hidden></progress>${pair?'<button type="button" id="cxGroupCollision" disabled>Verificar grupos completos</button><div id="cxGroupCollisionStatus" class="nota" role="status"></div>':''}
    <p id="cxResult" role="status"></p><div class="botoes"><button id="cxCheck">Calcular e verificar</button><button id="cxApply" class="principal" disabled>${pair?'Aplicar nas duas peças':'Aplicar corte com encaixes'}</button></div>`,()=>{cancelCollision();preview?.dispose();});
  const get=id=>c.querySelector('#'+id),status=get('cxResult'),apply=get('cxApply');
  let prepared=null,lastAuto=null,lastRadius=0,lastRadii=[],collisionResult=null,collisionFrame=null;
  function collisionBusy(busy){get('cxCancelCollision').disabled=!busy;get('cxCollisionProgress').hidden=!busy;get('cxCollision').disabled=busy||!collisionResult;if(pair)get('cxGroupCollision').disabled=busy||!collisionResult;}
  get('cxCancelCollision').onclick=()=>{cancelCollision();collisionBusy(false);get('cxCollisionStatus').textContent='Triagem cancelada. Nenhum resultado parcial publicado.';if(pair)get('cxGroupCollisionStatus').replaceChildren();};
  function resetCollision(){cancelCollision();collisionResult=null;collisionBusy(false);collisionFrame=null;if(pair){get('cxGroupCollision').disabled=true;get('cxGroupCollisionStatus').replaceChildren();}get('cxCollision').disabled=true;get('cxCollisionStatus').textContent='';}
  const getManualPoints=()=>Array.from({length:Number(get('cxCount').value)},(_,i)=>{const els=['X','Y'].map(axis=>get('cx'+axis+i));return els.every(e=>e.value.trim()&&e.checkValidity())?els.map(e=>Number(e.value)):null;});
  function refreshMarkers(){const manual=get('cxPlacement').value==='manual',type=get('cxTipo').value,count=Number(get('cxCount').value),auto=lastAuto?.type===type&&lastAuto?.count===count?lastAuto.points:[];const points=type.endsWith('_slide')?[]:manual?getManualPoints():auto;const radius=type==='mixed'?Array.from({length:count},(_,i)=>Number(get('cxMixDiam'+i).value)/2||lastRadii[i]||0):Number(get('cxDiam').value)/2||lastRadius;preview?.setMarkers(points,radius,manual&&!type.endsWith('_slide'),false);}
  function invalidatePreview(message='Recalcule após alterar os parâmetros.'){prepared=null;apply.disabled=true;resetCollision();status.textContent=message;preview?.invalidate();refreshMarkers();}
  preview=mountConnectorPreview(c,{onMove:(i,p)=>{if(get('cxPlacement').value!=='manual'||i>=Number(get('cxCount').value))return;get('cxActivePoint').value=String(i);get('cxX'+i).value=String(p[0]);get('cxY'+i).value=String(p[1]);invalidatePreview('Posição alterada. Calcule e verifique antes de aplicar.');}});
  const calculate=()=>{
    prepared=null;apply.disabled=true;resetCollision();preview.invalidate();refreshMarkers();
    try{
      if(pair)existingMeshesOK(pair);else if(S.sel3d!==m||!todosMeshes().includes(m))throw Error('Seleção alterada; abra a ferramenta novamente.');
      const values=['cxDiam','cxProf','cxFolga','cxParede'].map(id=>{const el=get(id);if(el.value.trim()===''||!el.checkValidity())throw Error('Revise os valores do conector.');return Number(el.value);});
      const [diam,depth,gap,wall]=values;const type=get('cxTipo').value,isSnap=type.startsWith('snap_'),inter=get('cxInterference');if(isSnap&&(!inter.checkValidity()||!inter.value.trim()))throw Error('Revise a interferência radial.');
      const angle=id=>{const el=get(id);if(!el.value.trim()||!el.checkValidity())throw Error('Revise os ângulos do plano.');return Number(el.value);};
      const tilt=angle('cxTilt'),azimuth=angle('cxAzimuth'),inclined=tilt!==0||azimuth!==0;
      const pivot=b.getCenter(new THREE.Vector3());pivot.z=z;
      const frame=inclined?connectorFrame(pivot.toArray(),tilt,azimuth):null;
      const worldTri=MA.triangulosNoMundo(m),tri=frame?frame.localMesh(worldTri):worldTri;
      const plane=pair?extremePlane(tri):frame?0:z;
      if(!pair&&!(extremePlane(tri,false)<plane-.05&&extremePlane(tri)>plane+.05))throw Error('Plano de corte fora do interior da peça.');
      const raw=pair?null:MA.cortarZ(tri,plane);preview.setFace(null);const outline=connectorSectionOutline(pair?tri:raw.baixo,plane);preview.setFace(outline);
      const pitch=get('cxPitch');if(type==='thread'&&(!pitch.checkValidity()||!pitch.value.trim()||Number(pitch.value)>0&&Number(pitch.value)<1.5))throw Error('Passo manual da rosca entre 1,5 e 6 mm, ou 0 para automático.');
      const count=Number(get('cxCount').value),manual=get('cxPlacement').value==='manual';
      const offsets=manual?Array.from({length:count},(_,i)=>['X','Y'].map(axis=>{const el=get('cx'+axis+i);if(!el.value.trim()||!el.checkValidity())throw Error('Revise as coordenadas manuais.');return Number(el.value);})):undefined;
      const profiles=type==='mixed'?Array.from({length:count},(_,i)=>{const d=get('cxMixDiam'+i),h=get('cxMixDepth'+i);if([d,h].some(e=>!e.value.trim()||!e.checkValidity()))throw Error('Revise as dimensões do conector '+(i+1)+'.');return {type:get('cxMixType'+i).value,radius:Number(d.value)/2,depth:Number(h.value)};}):undefined;
      const opts={type,count,offsets,profiles,radius:diam/2,depth,gap,wall,interference:isSnap?Number(inter.value):undefined,axis:get('cxAxis').value,pitch:type==='thread'&&Number(pitch.value)>0?Number(pitch.value):undefined};
      const highTri=pair?MA.triangulosNoMundo(pair.high):null;
      const result=pair?connectExistingParts(tri,frame?frame.localMesh(highTri):highTri,opts):generateConnectors(raw.baixo,raw.cima,plane,opts);
      const worldResult={...(frame?frame.worldResult(result):result),motionAxes:frame?[frame.u,frame.v,frame.n]:[[1,0,0],[0,1,0],[0,0,1]]};
      const low=MA.soldar(worldResult.baixo),high=MA.soldar(worldResult.cima);
      const previewLow=frame?MA.soldar(result.baixo):low,previewHigh=frame?MA.soldar(result.cima):high;
      for(const g of [low,high]){const i=MA.info(g);if(i.abertas||i.demais||i.partes!==1||!(i.volume>0))throw Error('A malha indexada não passou na auditoria; nada alterado.');}
      if(pair){const normal=frame?frame.n:[0,0,1],join=planeGroupJoin(pair,worldResult,normal);prepared={result:worldResult,low,high,normal,groupSize:join.metadata.length,source:[pair.low,pair.high].map(m=>({geometry:m.geometry,matrix:m.matrixWorld.clone()}))};}else{
        const plan=planAssemblyCut(m,z,frame),qty=result.connectors?.length??1;
        if(Object.values(plan.links).some(links=>links.length+qty>128))throw Error('Limite de 128 vínculos por peça excedido.');
        prepared={m,z,frame,result:worldResult,low,high,type:get('cxTipo').value,virar:!inclined&&$('#gzVirar').checked,geometry:m.geometry,matrix:m.matrixWorld.clone()};
      }
      status.textContent='Malhas fechadas. '+(result.count?result.count+' conectores · ':'')+ (result.mixed?'Maior diâmetro circunscrito ':result.slide?'Largura do trilho ':'Diâmetro circunscrito ')+fmt(2*result.radius)+' mm · profundidade '+fmt(result.depth)+' mm · folga '+fmt(result.gap)+' mm. Confira o encaixe físico com uma amostra.'+(result.snap?' · Expansão radial nominal '+fmt(100*result.snap.nominalExpansion)+'% (não é teste de deformação).'+(result.snap.oneWay?' Ombro de 90°, sem rampa de saída.':''):'')+(result.slide?' · Trilho '+result.slide.axis.toUpperCase()+' de '+fmt(result.slide.length)+' mm, aberto nas duas extremidades.':'')+(result.thread?' · Rosca direita: passo '+fmt(result.thread.pitch)+' mm; '+fmt(result.thread.turns)+' voltas geométricas. Folga radial de projeto '+fmt(result.thread.radialAllowance)+' mm.':'')+(result.bayonet?' · Duas linguetas; giro de referência de 90°; retenção radial geométrica '+fmt(result.bayonet.retention)+' mm. Sem batente.':'');
      if(result.origin){const points=(result.connectors??[result]).map(t=>t.center.slice(0,2).map((v,j)=>v-result.origin[j]));status.textContent+=' · Centros relativos X/Y: '+points.map((p,i)=>(i+1)+': ('+p.map(v=>fmt(v)).join('; ')+')').join(' | ');if(!manual)lastAuto={type,count,points};}
      if(result.mixed){const labels={round:'circular',square:'quadrado',hex:'hexagonal',taper:'cônico'};status.textContent+=' · '+result.connectors.map((t,i)=>(i+1)+': '+labels[t.type]+' Ø'+fmt(2*t.radius)+' × '+fmt(t.depth)+' mm').join(' | ');}
      if(pair)status.textContent+=' · Montagem resultante: '+prepared.groupSize+' peças; vínculos anteriores preservados.';
      if(result.holes)status.textContent+=' · Furos internos preservados: '+result.holes+' · '+result.regions+' regiões de material; '+(result.count??1)+' conector(es) verificado(s).';
      if(result.concave)status.textContent+=' · Seção côncava: '+result.regions+' regiões convexas; '+(result.count??1)+' conector(es) em regiões verificadas.';
      lastRadius=result.radius;lastRadii=(result.connectors??[result]).map(t=>t.radius);const points=result.origin?(result.connectors??[result]).map(t=>t.center.slice(0,2).map((v,j)=>v-result.origin[j])):[];
      if(inclined)status.textContent+=' · Plano local: inclinação '+fmt(tilt)+'°, azimute '+fmt(azimuth)+'°.'+(!pair?' Inversão automática da metade B desativada; ajuste a orientação de impressão após aplicar.':'');
      preview.setMarkers(points,lastRadii,manual,true);preview.showMeshes(previewLow,previewHigh,result);collisionResult=result;collisionFrame=frame;if(pair)get('cxGroupCollision').disabled=false;get('cxCollision').disabled=false;apply.disabled=false;
    }catch(e){prepared=null;apply.disabled=true;preview.invalidate();refreshMarkers();status.textContent=e.message;}
  };
  c.querySelectorAll('input,select').forEach(el=>{if(!['cxSeparation','cxActivePoint','cxMotionMode'].includes(el.id))el.addEventListener('input',()=>invalidatePreview());});
  const showSnap=()=>{const type=get('cxTipo').value,slide=type.endsWith('_slide');get('cxSnap').hidden=!type.startsWith('snap_');get('cxSlide').hidden=!slide;get('cxThread').hidden=type!=='thread';get('cxBayonet').hidden=type!=='bayonet';get('cxOneWay').hidden=type!=='snap_oneway';const mixed=type==='mixed',multi=mixed||['round','square','hex','taper'].includes(type),count=get('cxCount');count.options[0].disabled=mixed;count.disabled=!multi;if(!multi)count.value='1';if(mixed&&count.value==='1')count.value='2';get('cxMultiNote').hidden=!multi||mixed;get('cxMixed').hidden=!mixed;get('cxGlobalDiam').hidden=mixed;get('cxGlobalDepth').hidden=mixed;for(let i=0;i<4;i++)get('cxMixRow'+i).hidden=i>=Number(count.value);const placement=get('cxPlacement');placement.disabled=slide;if(slide)placement.value='auto';get('cxOffsets').hidden=slide||placement.value!=='manual';for(let i=0;i<4;i++){get('cxOffsetRow'+i).hidden=i>=Number(count.value);get('cxActivePoint').options[i].disabled=i>=Number(count.value);}if(Number(get('cxActivePoint').value)>=Number(count.value))get('cxActivePoint').value='0';get('cxActivePoint').disabled=slide||placement.value!=='manual';refreshMarkers();get('cxWidthLabel').textContent=slide?'Largura máxima do trilho (mm; 0 = automático)':'Diâmetro circunscrito (mm; 0 = automático)';};for(const id of ['cxTipo','cxCount','cxPlacement'])get(id).addEventListener('change',showSnap);showSnap();
  get('cxUseAuto').onclick=()=>{const type=get('cxTipo').value,count=Number(get('cxCount').value);if(!lastAuto||lastAuto.type!==type||lastAuto.count!==count){status.textContent='Calcule primeiro uma distribuição automática para este modelo e quantidade.';return;}lastAuto.points.forEach((p,i)=>{get('cxX'+i).value=String(Math.round(p[0]*10)/10);get('cxY'+i).value=String(Math.round(p[1]*10)/10);});invalidatePreview('Posições copiadas. Ajuste os valores e recalcule.');};
  if(pair){let candidates=[];const select=get('cxFaceCandidates'),notice=get('cxDetectStatus');
    get('cxDetectFaces').onclick=()=>{invalidatePreview('Escolha uma face sugerida ou mantenha os ângulos manuais.');select.replaceChildren();select.disabled=true;candidates=[];try{existingMeshesOK(pair);candidates=suggestConnectorFaces(MA.triangulosNoMundo(pair.low),MA.triangulosNoMundo(pair.high),matchConnectorFaces);const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent=candidates.length?'Selecione a face desejada':'Nenhuma face compatível encontrada';select.append(placeholder);for(const [i,f] of candidates.entries()){const opt=document.createElement('option');opt.value=String(i);opt.textContent='Incl. '+fmt(f.tilt)+'° · az. '+fmt(f.azimuth)+'° · '+fmt(f.area,1)+' mm² · '+f.holes+' furo(s)';select.append(opt);}select.disabled=!candidates.length;notice.textContent=candidates.length?candidates.length+' sugestão(ões). Confira a orientação correta; faces simétricas podem ter várias correspondências.':'Não encontrada correspondência nas direções avaliadas. Ajuste a normal manualmente.';}catch(e){notice.textContent=e.message;}};
    select.addEventListener('change',()=>{if(select.value==='')return;const f=candidates[Number(select.value)];if(!f)return;get('cxTilt').value=String(f.tilt);get('cxAzimuth').value=String(f.azimuth);invalidatePreview('Normal sugerida selecionada. Calcule e confira a prévia.');calculate();});
  }
  get('cxCollision').onclick=async()=>{if(!collisionResult||collisionTask)return;const notice=get('cxCollisionStatus');let task=null;try{collisionBusy(true);const bar=get('cxCollisionProgress');bar.max=1;bar.value=0;notice.textContent='Preparando análise…';task=startCollisionTask('path',[collisionResult],{onProgress:p=>{if(collisionTask===task){bar.max=p.total||1;bar.value=p.done;notice.textContent=p.done+'/'+p.total+' posições avaliadas.';}}});collisionTask=task;const q=await task.promise;if(collisionTask!==task)return;notice.textContent=(q.complete?'Triagem concluída: ':'Triagem incompleta (limite de processamento): ')+q.frames.length+'/'+q.requested+' posições. '+(q.firstCrossing===null?'Nenhum cruzamento transversal detectado nas posições avaliadas.':'Possível cruzamento transversal a partir de '+fmt(q.firstCrossing*100,1)+'%.')+' '+(q.firstContainment===null?'Nenhuma contenção detectada.':'Contenção volumétrica detectada em '+fmt(q.firstContainment*100,1)+'%.')+' '+q.contained+' posições com contenção; '+q.contacts+' com possível contato; '+q.indeterminate+' indeterminadas; '+q.clear+' sem interseção ou contenção detectada. Não verifica contenção quando há contato de superfícies, intervalos entre amostras, outros membros ou deformação. Não certifica montagem.';}catch(e){if(!task||collisionTask===task)notice.textContent=e.message;}finally{if(task&&collisionTask===task){collisionTask=null;collisionBusy(false);}}};
  if(pair)get('cxGroupCollision').onclick=async()=>{
    if(!collisionResult||!prepared||collisionTask)return;let task=null;const notice=get('cxGroupCollisionStatus');notice.replaceChildren();
    const append=t=>{const p=document.createElement('p');p.textContent=t;notice.append(p);};
    try{
      existingMeshesOK(pair);
      if([pair.low,pair.high].some((m,i)=>m.geometry!==prepared.source[i].geometry||!m.matrixWorld.equals(prepared.source[i].matrix)))throw Error('As peças selecionadas mudaram; recalcule.');
      const join=planeGroupJoin(pair,prepared.result,prepared.normal),left=pair.low.userData.obj,right=pair.high.userData.obj;
      const targetA=join.metadata.find(p=>p.id==='P'+left.id);
      if(!targetA)throw Error('Referencial de grupo indisponível.');
      // Convert planned group coordinates back to the preview world frame, then the local plane.
      const rootInverse=join.selected[0].ref.clone().multiply(new THREE.Matrix4().fromArray(targetA.assembly.matrix).invert());
      const members=(selected,mesh)=>join.metadata.filter(p=>{
        const o=S.objetos.find(o=>'P'+o.id===p.id);
        return o&&(o===selected||!!selected.assembly&&o.assembly?.group===selected.assembly.group);
      }).map(p=>{
        const o=S.objetos.find(o=>'P'+o.id===p.id);
        if(o===selected)return {id:p.id,mesh};
        if(!o.geo?.index||o.geo.index.count>60000)throw Error('Malha de '+p.id+' inválida ou acima de 20 mil triângulos.');
        const ref=rootInverse.clone().multiply(new THREE.Matrix4().fromArray(p.assembly.matrix));
        // Temporary mesh, never added to the scene or saved.
        const tmp=new THREE.Mesh(o.geo);tmp.matrixAutoUpdate=false;tmp.matrix.copy(ref);tmp.matrixWorldNeedsUpdate=true;
        const buf=MA.triangulosNoMundo(tmp);return {id:p.id,mesh:collisionFrame?collisionFrame.localMesh(buf):buf};
      });
      const moving=members(left,collisionResult.baixo),fixed=members(right,collisionResult.cima);
      if(moving.length+fixed.length!==join.metadata.length)throw Error('Membros da montagem inconsistentes; recalcule.');
      collisionBusy(true);const bar=get('cxCollisionProgress');bar.max=1;bar.value=0;notice.textContent='Preparando análise…';task=startCollisionTask('groups',[collisionResult,moving,fixed],{onProgress:p=>{if(collisionTask===task){bar.max=p.total||1;bar.value=p.done;notice.textContent=p.done+'/'+p.total+' pares processados.';}}});collisionTask=task;const q=await task.promise;if(collisionTask!==task)return;notice.replaceChildren();
      append('Grupo móvel: '+moving.map(p=>p.id).join(', ')+' · Grupo fixo: '+fixed.map(p=>p.id).join(', '));
      append((q.complete?'Triagem concluída: ':'Triagem incompleta: ')+q.completed+'/'+q.requested+' pares com todas as posições avaliadas. '+q.checks+' verificações.');
      for(const p of q.pairs){
        const at=t=>t===null?'':fmt(t*100,1)+'%';
        append(p.moving+' ↔ '+p.fixed+' · '+(p.skipped?'não avaliado':p.frames.length+'/'+p.requested+' posições; '+(p.firstCrossing===null?'sem cruzamento detectado':'cruzamento em '+at(p.firstCrossing))+(p.firstContainment===null?'':'; contenção em '+at(p.firstContainment))+'; '+p.contacts+' contato(s); '+p.indeterminate+' indeterminada(s).'));
      }
      append('Somente pares entre os dois grupos. Triagem amostral, sem simulação elástica ou garantia de ausência de colisões. Não altera a mesa.');
    }catch(e){if(!task||collisionTask===task)append(e.message);}finally{if(task&&collisionTask===task){collisionTask=null;collisionBusy(false);}}
  };
  get('cxCheck').onclick=calculate;
  apply.onclick=()=>{if(!prepared)return;try{if(pair){aplicarConectoresEntre(pair,prepared);fecharJanela();return;}if(S.sel3d!==m||!todosMeshes().includes(m))throw Error('Seleção alterada.');m.updateMatrixWorld(true);if(m.geometry!==prepared.geometry||!m.matrixWorld.equals(prepared.matrix))throw Error('A geometria ou posição mudou; recalcule o corte.');cortar(prepared);fecharJanela();}catch(e){status.textContent=e.message;}};
  calculate();
}
function planAssemblyCut(m,z,frame=null){
  m.updateMatrixWorld(true);
  const a=validAssembly(m.userData.obj.assembly), w=m.matrixWorld.clone(), previous=a?new THREE.Matrix4().fromArray(a.matrix):w.clone();
  if(a&&m.userData.obj.inst.length!==1)throw Error('A montagem não pode ser cortada com instâncias duplicadas.');
  if(a&&m.scale.toArray().some(x=>Math.abs(x-1)>1e-5))throw Error('Restaure a escala da parte para 100% antes de outro corte de montagem.');
  const localToOriginal=a?previous.multiply(w.clone().invert()):new THREE.Matrix4();
  const links={low:[],high:[]};
  for(const l of a?.links||[]){
    const p=new THREE.Vector3(...l.anchor).applyMatrix4(w),radius=l.radius*Math.max(...m.scale.toArray().map(Math.abs));
    links[classifyLink(frame?frame.signedDistance(p.toArray()):p.z,radius,frame?0:z)].push({...l,anchor:p.toArray(),radius,...(l.trajectory?{trajectory:transformLinkTrajectory(l.trajectory,l.type,w.toArray())}:{})});
  }
  return {group:a?.group||'G'+S.proxId,localToOriginal,links};
}
function cortar(conector=null) {
  const m = S.sel3d; if (!m) return aviso('Escolha o objeto para cortar.');
  const z = conector?conector.z:+$('#gzCorteN').value, b = caixaMundo(m);
  if (!(z > b.min.z + 0.05 && z < b.max.z - 0.05)) return aviso('A altura do corte tem de ficar dentro da peça.', true);
  const r = conector?conector.result:MA.cortarZ(MA.triangulosNoMundo(m), z);
  const o = m.userData.obj, novos = [], pair='J'+S.proxId;
  let plan=null;
  try{if(conector||o.assembly)plan=planAssemblyCut(m,z,conector?.frame??null);}catch(e){aviso(e.message,true);return;}
  if(plan&&!conector&&(!$('#gzCima').checked||!$('#gzBaixo').checked))return aviso('Conserve as duas partes da montagem; exclua depois se necessário.',true);
  guardar();
  const fazer = (arr, nome, virar, verified=null, side=null) => {
    if (!arr.length) return;
    const g = verified||MA.soldar(arr); g.computeBoundingBox(); const c = new THREE.Vector3(); g.boundingBox.getCenter(c);
    const nr = adicionarObjeto(g, nome, c);
    nr.m.position.copy(c);
    if (virar) nr.m.rotation.x = Math.PI;
    assentar(nr.m); novos.push(nr.m);
    if(plan){
      const toPart=new THREE.Matrix4().makeTranslation(-c.x,-c.y,-c.z).toArray();
      const links=plan.links[side].map(l=>({...l,anchor:new THREE.Vector3(...l.anchor).sub(c).toArray(),...(l.trajectory?{trajectory:transformLinkTrajectory(l.trajectory,l.type,toPart)}:{})}));
      if(conector){const result=conector.result,items=result.connectors??[result];for(const [i,t] of items.entries())links.push({id:items.length===1?pair:pair+'-'+(i+1),side:side==='low'?'male':'female',type:t.type??conector.type,anchor:new THREE.Vector3(...t.center).sub(c).toArray(),radius:t.protectionRadius??Math.hypot(t.radius+t.gap*2+t.wall,t.depth+t.gap+t.wall),trajectory:makeLinkTrajectory(result,t,pair,toPart)});}
      nr.obj.assembly=validAssembly({version:1,group:plan.group,part:'P'+nr.obj.id,matrix:plan.localToOriginal.clone().multiply(new THREE.Matrix4().makeTranslation(c.x,c.y,c.z)).toArray(),links});
    }
  };
  if (conector) {
    fazer(r.baixo,o.nome+' · '+pair+'-A macho',false,conector.low,'low');
    fazer(r.cima,o.nome+' · '+pair+'-B fêmea',conector.virar,conector.high,'high');
  } else {
    if ($('#gzCima').checked) fazer(r.cima, o.nome + ' (cima)', $('#gzVirar').checked,null,'high');
    if ($('#gzBaixo').checked) fazer(r.baixo, o.nome + ' (baixo)', false,null,'low');
  }
  if (o.inst.length > 1) { o.inst = o.inst.filter(x => x !== m); grupoObjetos.remove(m); } else removerObjeto(o);
  S.sel3d = null;
  arranjar(false);
  escolherGizmo('cortar');
  aviso(conector?(r.count??1)+' par(es) de encaixes '+pair+' criado(s) com geometria real. Revise orientação e folga; Ctrl+Z desfaz.':`Cortado em ${fmt(z, 2)} mm: ${novos.length} objeto(s) novo(s).`);
}

// medir e régua
const medida = { pts: [], obj: null, secondObj:null, dist: 0, stamp:null, secondStamp:null };
function cliqueMedir(hit) {
  let p = hit ? hit.point.clone() : noPlano(new THREE.Plane(new THREE.Vector3(0, 0, 1), 0));
  if (!p) return;
  if (medida.pts.length >= 2) { medida.pts = []; medida.obj=null;medida.secondObj=null;medida.dist=0;medida.stamp=null;medida.secondStamp=null;grupoMedida.clear(); }
  medida.pts.push(p);
  if (medida.pts.length === 1){medida.obj=hit?hit.object:null;medida.stamp=medida.obj?referenceMeshStamp(medida.obj):null;medida.secondObj=null;medida.secondStamp=null;medida.dist=0;}
  else {medida.secondObj=hit?hit.object:null;medida.secondStamp=medida.secondObj?referenceMeshStamp(medida.secondObj):null;}
  const bola = new THREE.Mesh(new THREE.SphereGeometry(0.9, 16, 12), new THREE.MeshBasicMaterial({ color: 0xe8d9a8, depthTest: false }));
  bola.position.copy(p); bola.renderOrder = 12; grupoMedida.add(bola);
  if (medida.pts.length === 2) {
    const [a, b] = medida.pts;
    const linha = new THREE.Line(new THREE.BufferGeometry().setFromPoints([a, b]), new THREE.LineBasicMaterial({ color: 0xe8d9a8, depthTest: false }));
    linha.renderOrder = 12; grupoMedida.add(linha);
    // marquinhas de 1 em 1 mm (régua)
    const d = b.clone().sub(a), L = d.length(), u = d.clone().normalize();
    const lado = new THREE.Vector3().crossVectors(u, camera.position.clone().sub(a).normalize()).normalize();
    const tiques = [];
    for (let s = 0; s <= L + 1e-6 && s < 2000; s += 1) { const k = s % 10 === 0 ? 2.2 : s % 5 === 0 ? 1.4 : 0.7; const q = a.clone().add(u.clone().multiplyScalar(s)); tiques.push(q, q.clone().add(lado.clone().multiplyScalar(k))); }
    const tg = new THREE.LineSegments(new THREE.BufferGeometry().setFromPoints(tiques), new THREE.LineBasicMaterial({ color: 0xbfb28a, depthTest: false }));
    tg.renderOrder = 12; grupoMedida.add(tg);
    medida.dist = L;
    const out=$('#gzMedida');out.innerHTML=`<p><b style="font-size:15px">${fmt(L,2)} mm</b> &nbsp; X ${fmt(Math.abs(d.x),2)} · Y ${fmt(Math.abs(d.y),2)} · Z ${fmt(Math.abs(d.z),2)}</p>`;
    const note=document.createElement('p');note.textContent=medida.obj&&medida.secondObj===medida.obj?'Na peça: '+medida.obj.userData.obj.nome:'Medida geral: pontos em objetos diferentes ou na mesa; não aplica escala.';out.append(note);
  } else $('#gzMedida').innerHTML = '<p>Agora clique no segundo ponto.</p>';
  pedir();
}
function aplicarMedidaReal() {
 const m=medida.obj;
 if(medida.pts.length!==2||!m||medida.secondObj!==m||!todosMeshes().includes(m)||medida.stamp!==referenceMeshStamp(m)||medida.secondStamp!==medida.stamp)return aviso('Meça dois pontos distintos e atuais na mesma peça da bancada.',true);
 const value=$('#gzReal').value,unit=$('#gzUnit')?.value==='cm'?'cm':'mm';
 if(selecionados().length!==1||selecionado()!==m)selecionar(m);
 escalaReferencia({landmark:true,value,unit});
}

// ================================================================= teclado (atalhos do PrusaSlicer)
document.addEventListener('keydown', e => {
  if(arraste?.tipo==='cage'){if(e.key==='Escape'){e.preventDefault();finishCage(false);}else if(e.key==='Enter'){e.preventDefault();finishCage(true);}return;}
  if (!$('#modal').hidden || document.querySelector('dialog[open]')) { if (e.key === 'Escape' && !$('#modal').hidden) fecharJanela(); return; }
  if(e.key==='Escape'&&S.gizmo==='precisao'){e.preventDefault();escolherGizmo('precisao');return;}
  const t = e.target.tagName;
  if (t === 'INPUT' || t === 'SELECT' || t === 'TEXTAREA') return;
  const k = e.key.toLowerCase();
  if(k==='enter'&&S.aba==='preparar'&&selecionados().length&&t!=='BUTTON'){additiveSelection=!additiveSelection;contextSelection();e.preventDefault();return;}
  if (S.aba === 'visualizar') {
    if (k === 'arrowup' || k === 'arrowdown') { const r = $('#camAlta'); r.value = +r.value + (k === 'arrowup' ? 1 : -1); r.dispatchEvent(new Event('input')); e.preventDefault(); return; }
    if (k === 'arrowleft' || k === 'arrowright') { const r = $('#movFim'); r.value = +r.value + (k === 'arrowright' ? 1 : -1); r.dispatchEvent(new Event('input')); e.preventDefault(); return; }
  }
  if (e.ctrlKey && k === 'z') { ACOES.desfazer(); e.preventDefault(); }
  else if (e.ctrlKey && k === 'y') { ACOES.refazer(); e.preventDefault(); }
  else if (e.ctrlKey && k === 'c') ACOES.copiar();
  else if (e.ctrlKey && k === 'v') ACOES.colar();
  else if (e.ctrlKey && k === 'i') { ACOES.adicionar(); e.preventDefault(); }
  else if (e.ctrlKey && k === 'f') { ACOES.buscar(); e.preventDefault(); }
  else if (e.ctrlKey && k === 'r') { fatiar(); e.preventDefault(); }
  else if (e.ctrlKey && k === 'g') { exportar(); e.preventDefault(); }
  else if (e.ctrlKey && k === 'delete') ACOES.excluirTodos();
  else if (k === 'delete') { ACOES.excluir(); e.preventDefault(); }
  else if (e.ctrlKey) return;
  else if (k === 'a') ACOES.arranjar();
  else if (k === '+') ACOES.instMais();
  else if (k === '-') ACOES.instMenos();
  else if (k === 'tab') { trocarAba(S.aba === 'preparar' ? 'visualizar' : 'preparar'); e.preventDefault(); }
  else if (k === 'escape') { if (S.gizmo) escolherGizmo(S.gizmo); else selecionar(null); }
  else if ({ m: 'mover', s: 'escala', k: 'cage', r: 'rotacionar', f: 'face', c: 'cortar', u: 'medir' }[k] && S.aba === 'preparar') escolherGizmo({ m: 'mover', s: 'escala', k: 'cage', r: 'rotacionar', f: 'face', c: 'cortar', u: 'medir' }[k]);
  else if ('0123456'.includes(k)) vistaPadrao(['iso', 'topo', 'base', 'frente', 'tras', 'esquerda', 'direita'][+k]);
});

// ================================================================= abas
function trocarAba(aba) {
  if(arraste?.tipo==='cage')finishCage(false);
  if(aba!=='preparar'&&S.gizmo==='precisao'&&S.aba==='preparar')escolherGizmo('precisao');
  S.aba = aba;
  $$('#abas button').forEach(b => b.classList.toggle('ativa', b.dataset.aba === aba));
  const ehCfg = aba.startsWith('cfg-');
  $('#telaMesa').hidden = ehCfg; $('#telaCfg').hidden = !ehCfg;
  if (ehCfg) { desenharCfg(); return; }
  const prev = aba === 'visualizar';
  $('#barraTopo').hidden = $('#barraGizmos').hidden = $('#selectionToolbar').hidden = prev;
  $('#painelGizmo').hidden = prev || !S.gizmo;
  grupoGizmo.visible = grupoMedida.visible = !prev;
  $('#legenda').hidden = $('#reguaCamadas').hidden = $('#reguaMov').hidden = !(prev && S.vistaObj);
  $('#avisoVista').hidden = !(prev && !S.vistaObj);
  if (prev && !S.vistaObj) $('#avisoVista').textContent = S.objetos.length ? 'Ainda não fatiado: clique em “Fatiar agora” (à direita).' : 'Nada para mostrar: ponha uma peça na mesa ou abra um G-code (Extras).';
  if (S.vistaObj) S.vistaObj.grupo.visible = prev;
  grupoObjetos.visible = !prev || $('[data-mostrar=cascas]').checked;
  for (const m of todosMeshes()) { m.material.transparent = prev; m.material.opacity = prev ? 0.18 : 1; m.material.depthWrite = !prev; }
  $('#dica3d').textContent = prev ? 'Setas ↑↓ mudam a camada, ←→ andam o bico dentro da camada · direito: arrastar a vista · rodinha: aproximar'
    : 'Botão esquerdo: escolher e arrastar a peça (no vazio gira a vista) · direito: arrastar a vista · rodinha: aproximar · teclas 0–6: vistas';
  desenharManip(); desenharInfo();
  ajustarTamanho(); pedir();
}
$$('#abas button').forEach(b => (b.onclick = () => trocarAba(b.dataset.aba)));
$$('[data-ir]').forEach(b => (b.onclick = () => trocarAba(b.dataset.ir)));

// ================================================================= modos Simples / Avançado / Especialista
function escolherModo(n) {
  S.nivel = n; writeStorage('imp3d_nivel', n);
  $$('#modos button').forEach(b => b.classList.toggle('ativo', b.dataset.modo === ['', 'simples', 'avancado', 'especialista'][n]));
  if (S.aba.startsWith('cfg-')) desenharCfg();
}
$$('#modos button').forEach(b => (b.onclick = () => escolherModo({ simples: 1, avancado: 2, especialista: 3 }[b.dataset.modo])));

// ================================================================= perfis (os do PrusaSlicer da BLU-3 + os seus)
const TIPO_SEL = { impressao: '#selImpressao', filamento: '#selFilamento', impressora: '#selImpressora' };
const LISTA_PERFIS = { impressao: 'impressao', filamento: 'filamento', impressora: 'impressoras' };
function preencherCombos() {
  for (const tipo of ['impressao', 'filamento', 'impressora']) {
    const sel = $(TIPO_SEL[tipo]);
    const sis = S.perfis[LISTA_PERFIS[tipo]].map(p => `<option value="s:${p.nome}">${p.tela}</option>`).join('');
    const meus = S.meus[tipo].map((p, i) => `<option value="m:${i}">${p.nome} (meu)</option>`).join('');
    sel.innerHTML = `<optgroup label="Perfis da BLU-3 (PrusaSlicer)">${sis}</optgroup>` + (meus ? `<optgroup label="Meus perfis">${meus}</optgroup>` : '');
    sel.value = S.meuSel[tipo] !== null ? 'm:' + S.meuSel[tipo] : 's:' + S.sel[tipo];
    const temMud = CF.CHAVES[tipo].some(k => JSON.stringify(S.aj[k]) !== JSON.stringify(S.base[k]));
    sel.classList.toggle('modificado', temMud);
    const op = sel.selectedOptions[0]; if (op && temMud && !op.textContent.endsWith('(modificado)')) op.textContent += ' (modificado)';
  }
}
async function carregarBase() {
  const b = await api('/api/ajustes_perfil', { impressora: S.sel.impressora, impressao: S.sel.impressao, filamento: S.sel.filamento });
  for (const tipo of ['impressao', 'filamento', 'impressora']) if (S.meuSel[tipo] !== null) Object.assign(b, S.meus[tipo][S.meuSel[tipo]].valores);
  return b;
}
async function trocarPerfil(tipo, valor, manterMudancas = false) {
  const antes = { ...S.aj };
  if (valor.startsWith('s:')) { S.sel[tipo] = valor.slice(2); S.meuSel[tipo] = null; }
  else { const i = +valor.slice(2); S.meuSel[tipo] = i; S.sel[tipo] = S.meus[tipo][i].base; }
  S.base = await carregarBase();
  S.aj = { ...S.base };
  if (manterMudancas) for (const t of ['impressao', 'filamento', 'impressora']) if (t !== tipo) for (const k of CF.CHAVES[t]) S.aj[k] = antes[k];
  aplicarMesa();
  writeStorage('imp3d_sel', JSON.stringify({ sel: S.sel, meuSel: S.meuSel }));
  depoisDeMudarAjuste();
}
for (const tipo of ['impressao', 'filamento', 'impressora']) $(TIPO_SEL[tipo]).onchange = e => trocarPerfil(tipo, e.target.value, true).catch(er => aviso(er.message, true));
function aplicarMesa() {
  const m = S.aj.mesa || [235, 235, 280];
  if (m.join() !== MESA.join()) { MESA = m.map(Number); desenharMesa(); vistaPadrao(); mudouCena(); }
}
function depoisDeMudarAjuste() {
  preencherCombos(); atualizarFerramentasExtras(); sincronizarRapidos(); invalidarFatiado();
  if (S.aba.startsWith('cfg-')) desenharCfg();
}
// controles rápidos da lateral (Suportes / Preenchimento / Aba), iguais aos do PrusaSlicer
const DENS = [0, 5, 10, 15, 20, 25, 30, 40, 50, 60, 70, 80, 90, 100];
$('#rapPreench').innerHTML = DENS.map(d => `<option value="${d}">${d}%</option>`).join('');
function sincronizarRapidos() {
  $('#rapSuporte').value = !S.aj.suporte ? 'nenhum' : S.aj.suporte_so_mesa ? 'mesa' : 'todo';
  const p = Math.round(S.aj.preenchimento);
  if (!DENS.includes(p)) { const o = document.createElement('option'); o.value = p; o.textContent = p + '%'; $('#rapPreench').appendChild(o); }
  $('#rapPreench').value = p;
  $('#rapAba').checked = S.aj.aba > 0;
}
$('#rapSuporte').onchange = e => { const v = e.target.value; S.aj.suporte = v !== 'nenhum'; S.aj.suporte_so_mesa = v === 'mesa'; depoisDeMudarAjuste(); };
$('#rapPreench').onchange = e => { S.aj.preenchimento = +e.target.value; depoisDeMudarAjuste(); };
$('#rapAba').onchange = e => { S.aj.aba = e.target.checked ? (S.base.aba > 0 ? S.base.aba : 5) : 0; depoisDeMudarAjuste(); };

// ================================================================= páginas de configuração
function desenharCfg() {
  const def = CF.PAGINAS[S.aba], tipo = def.tipo;
  $('#cfgIcone').src = `icones/${def.icone}.svg`;
  const sel = $('#cfgPreset');
  sel.innerHTML = $(TIPO_SEL[tipo]).innerHTML; sel.value = $(TIPO_SEL[tipo]).value;
  sel.onchange = () => trocarPerfil(tipo, sel.value, true).catch(er => aviso(er.message, true));
  const mud = CF.CHAVES[tipo].filter(k => JSON.stringify(S.aj[k]) !== JSON.stringify(S.base[k])).length;
  $('#cfgEstado').textContent = mud ? `${mud} mudança(s) não salva(s) neste perfil` : '';
  const pag = S.pagina[S.aba] || def.paginas[0].nome;
  $('#cfgPaginas').innerHTML = def.paginas.map(p => `<li data-p="${p.nome}" class="${p.nome === pag ? 'ativa' : ''}"><img src="icones/${p.icone}.svg" alt="">${p.nome}</li>`).join('');
  $$('#cfgPaginas li').forEach(li => (li.onclick = () => { S.pagina[S.aba] = li.dataset.p; S.achada = null; desenharCfg(); }));
  const busca = $('#cfgBusca').value.trim();
  if (busca) return mostrarBusca(busca);
  const p = def.paginas.find(x => x.nome === pag) || def.paginas[0];
  CF.desenharPagina($('#cfgConteudo'), p, S.aj, S.base, S.nivel, (k, v) => { CF.gravar(S.aj, k, v); if (k.startsWith('mesa')) aplicarMesa(); depoisDeMudarAjuste(); }, S.achada);
  if (S.achada) document.querySelector(`.opc[data-k="${S.achada}"]`)?.scrollIntoView({ block: 'center' });
}
function mostrarBusca(txt) {
  const r = CF.buscar(txt);
  $('#cfgConteudo').innerHTML = `<fieldset class="grupo"><legend>Busca: “${txt}”</legend>${r.length ? r.map((o, i) => `<div class="opc" style="cursor:pointer" data-i="${i}"><i></i><label>${o.rot}</label><span class="unid">${{ 'cfg-impressao': 'Impressão', 'cfg-filamento': 'Filamento', 'cfg-impressora': 'Impressora' }[o.aba]} › ${o.pagina} › ${o.grupo}</span></div>`).join('') : '<p style="color:var(--texto2)">Nada achado.</p>'}</fieldset>`;
  $$('#cfgConteudo [data-i]').forEach(d => (d.onclick = () => { const o = r[+d.dataset.i]; $('#cfgBusca').value = ''; S.pagina[o.aba] = o.pagina; S.achada = o.k; trocarAba(o.aba); }));
}
$('#cfgBusca').oninput = () => desenharCfg();
$('#cfgDescartar').onclick = () => { const tipo = CF.PAGINAS[S.aba].tipo; for (const k of CF.CHAVES[tipo]) S.aj[k] = S.base[k]; aplicarMesa(); depoisDeMudarAjuste(); };
$('#cfgSalvar').onclick = () => {
  const tipo = CF.PAGINAS[S.aba].tipo;
  const c = janela('Salvar perfil', `<p>Nome do perfil (fica guardado neste computador e aparece em “Meus perfis”):</p><p><input id="nomePerfil" style="width:100%" value="${S.meuSel[tipo] !== null ? S.meus[tipo][S.meuSel[tipo]].nome : ''}"></p><div class="botoes"><button class="principal" id="okPerfil">Salvar</button></div>`);
  c.querySelector('#nomePerfil').focus();
  c.querySelector('#okPerfil').onclick = () => {
    const nome = c.querySelector('#nomePerfil').value.trim(); if (!nome) return;
    const valores = {}; for (const k of CF.CHAVES[tipo]) valores[k] = S.aj[k];
    let i = S.meus[tipo].findIndex(p => p.nome === nome);
    const reg = { nome, base: S.sel[tipo], valores };
    if (i >= 0) S.meus[tipo][i] = reg; else { S.meus[tipo].push(reg); i = S.meus[tipo].length - 1; }
    writeStorage('imp3d_meus_perfis', JSON.stringify(S.meus));
    S.meuSel[tipo] = i; for (const k of CF.CHAVES[tipo]) S.base[k] = S.aj[k];
    writeStorage('imp3d_sel', JSON.stringify({ sel: S.sel, meuSel: S.meuSel }));
    fecharJanela(); depoisDeMudarAjuste(); aviso(`Perfil “${nome}” salvo.`);
  };
};

// ================================================================= fatiar
function invalidarFatiado() {
  if (!S.fatiado || S.apenasGcode) { atualizarBotoes(); return; }
  S.fatiado = null; S.conferencia = null;
  if (S.vistaObj) { cena.remove(S.vistaObj.grupo); S.vistaObj.descartar(); S.vistaObj = null; S.dados = null; }
  $('#blocoFatiado').hidden = true;
  atualizarBotoes();
  if (S.aba === 'visualizar') trocarAba('visualizar');
}
const PROFILE_RECEIPT_KEY='mesa3d_usb_perfil_confirmado_v1';
function selectedPrinterLabel(){return String($('#selImpressora')?.selectedOptions?.[0]?.textContent||S.sel.impressora||'').trim();}
function selectedPrinterProfile(){const name=String($('#selImpressora')?.value||S.sel.impressora||'');if(!name)return '';return JSON.stringify({name,mechanism:String(S.aj.perfil||''),bico:Number(S.aj.bico||0),z:Number(S.aj.ajuste_z||0),custom:S.meuSel.impressora??null});}
function selectedMaterialProfile(){return String($('#selFilamento')?.selectedOptions?.[0]?.textContent||S.sel.filamento||'').trim();}
function expectedThermal(){return {nozzle:Number(S.aj.temp_bico),first:Number(S.aj.temp_bico_primeira),standby:Number(S.aj.temp_bico_espera||0),bed:Number(S.aj.temp_mesa)};}
function thermalLabel(f){const s=f?.thermal||{nozzle:[],bed:[]};return 'Bico: '+(s.nozzle.length?s.nozzle.join(' / ')+' °C':'—')+' · Mesa: '+(s.bed.length?s.bed.join(' / ')+' °C':'—');}
function escapePrintText(v){return String(v??'').replace(/[&<>\"']/g,ch=>({'&':'&amp;','<':'&lt;','>':'&gt;','\"':'&quot;',"'":'&#39;'}[ch]));}
async function printTextSha(text){if(!globalThis.crypto?.subtle)throw Error('Integridade SHA256 do arquivo indisponível.');const b=new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(text)));return [...b].map(v=>v.toString(16).padStart(2,'0')).join('');}
function atualizarBotoes() {
  const ok = !!S.fatiado;
  $('#botoesSaida').hidden = !ok;
  const experimental = !!S.fatiado?.texto?.includes(SIM_MARK);
  for(const id of ['#btExportar','#btCartao','#btEnviar']) $(id).disabled=experimental;
  $('#previewWarning').hidden=!experimental;
  const step=$('#sliceSendState');if(step){step.hidden=!ok;step.textContent=!ok?'':experimental?'Prévia experimental — envio bloqueado.':S.fatiado.sent?'Envio solicitado ao controlador. Acompanhe o monitor (não é prova física).':`Fatiado — pronto para enviar, ainda não imprimindo. ${selectedMaterialProfile()||'Filamento não identificado'} · ${thermalLabel(S.fatiado)}. Próximo: Enviar para a impressora.`;step.dataset.next=String(ok&&!experimental&&!S.fatiado?.sent);}
  $('#btEnviar').classList.toggle('sliceNext',ok&&!experimental&&!S.fatiado?.sent);
  $('#btFatiar').hidden = ok && !S.apenasGcode;
  $('#btFatiar').disabled = !S.objetos.length;
}
function pecasParaFatiar() {
  // cada instância vira uma peça no formato do motor do SCAN3D (Y para cima): visor = (X, Z, -Y) da mesa
  return todosMeshes().map(m => {
    m.updateMatrixWorld(true);
    const g = m.geometry, p = g.attributes.position, n = p.count, v = new THREE.Vector3(), pos = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) { v.fromBufferAttribute(p, i).applyMatrix4(m.matrixWorld); pos[i * 3] = v.x; pos[i * 3 + 1] = v.z; pos[i * 3 + 2] = -v.y; }
    const ix = new Uint32Array(g.index.array);
    // a troca Y↔Z espelha: inverte a ordem dos vértices (e de novo se a escala for negativa)
    if (m.matrixWorld.determinant() > 0) for (let i = 0; i < ix.length; i += 3) { const t = ix[i + 1]; ix[i + 1] = ix[i + 2]; ix[i + 2] = t; }
    return { nome: m.userData.obj.nome, posicoes: MA.b64(pos), indices: MA.b64(ix) };
  });
}
function maquina() { return { acel: S.aj.acel || 500, acel_viagem: S.aj.acel_viagem || 500, jerk_xy: S.aj.jerk_xy || 8, filamento: S.aj.filamento || 1.75 }; }
function ajustesSuporteLocal() {
  if ($('#motorFatiar').value !== 'avancado') return {};
  const mode = $('#supportMode').value;
  return { ...RI.settings(), ...($('#infillPattern').value === 'perfil' ? {} : { padrao_local: $('#infillPattern').value }), semente_voronoi: +$('#infillSeed').value, suporte: mode !== 'off', suporte_so_mesa: true, tipo_suporte_local: mode === 'ramificado' ? mode : 'normal',
    angulo_suporte: +$('#supportAngle').value, densidade_suporte: +$('#supportDensity').value,
    folga_xy_suporte: +$('#supportXY').value, folga_z_suporte: +$('#supportZ').value,
    interface_suporte: +$('#supportInterface').value, angulo_ramo_suporte: +$('#supportBranch').value };
}
RI.setup({mesa:()=>MESA,objects:()=>todosMeshes().map(m=>{const b=new THREE.Box3().setFromObject(m);return [b.min.x,b.min.y,b.min.z,b.max.x,b.max.y,b.max.z];}),notify:aviso});
$('#motorFatiar').addEventListener('change', () => { $('#suporteLocal').hidden = $('#infillLocal').hidden = $('#motorFatiar').value !== 'avancado'; });
async function fatiar() {
  const ms = todosMeshes();
  if (!ms.length) return aviso('Ponha uma peça na mesa primeiro.', true);
  if (!S.perfis || S.aj.altura_camada === undefined) return aviso('Os perfis da BLU-3 não foram lidos: feche e abra o programa de novo.', true);
  if (ms.some(fora)) return aviso('Um objeto está fora da área de impressão (em vermelho). Arraste para dentro da mesa ou use Arranjar (A).', true);
  const btn = $('#btFatiar'); btn.disabled = true;
  const prog = $('#progresso'); prog.hidden = false; prog.querySelector('div').style.width = '15%'; prog.querySelector('span').textContent = 'Fatiando…';
  const t0 = performance.now();
  try {
    const nome = S.objetos.length === 1 ? S.objetos[0].nome : 'mesa_' + S.objetos.length + '_objetos';
    const r = await api('/api/fatiar', { pecas: pecasParaFatiar(), ajustes: { ...S.aj, ...ajustesSuporteLocal(), manter_posicao: true }, nome, sem_previa: true, motor: document.querySelector('#motorFatiar')?.value || 'auto' });
    prog.querySelector('div').style.width = '70%'; prog.querySelector('span').textContent = 'Montando a visualização…';
    await new Promise(res => setTimeout(res, 20));
    const inf = r.resumo?.preenchimento_local;
    $('#infillReport').textContent = inf ? `Padrão efetivo: ${inf.efetivo}; nominal: ${inf.densidade_nominal}%; estimado: ${inf.densidade_estimada_pct ?? 'sem região interna'}${inf.densidade_estimada_pct == null ? '' : '%'}; camadas sem linhas: ${inf.camadas_sem_linhas}.` : '';
    const dir=r.resumo?.analise_direcional; const regs=r.resumo?.regioes_infill||[];
    if(dir) $('#infillReport').textContent += ` Alinhamento XY: ${dir.alinhamento==null?'sem linhas':(100*dir.alinhamento).toFixed(1)+'%'} (não resistência). `+regs.map(r=>`Região ${r.regiao||'global'}: ${r.padrao}, ${r.densidade}%, ${r.comprimento_mm.toFixed(1)} mm de linhas`).join(' | ');
    S.apenasGcode = false;
    mostrarGcode(r.texto_gcode, { nome, arquivo: r.gcode, resumo: r.resumo });
    prog.querySelector('div').style.width = '100%';
    trocarAba('visualizar');
    aviso(r.experimental ? 'Prévia experimental — NÃO IMPRIMIR. ' + (r.avisos || []).join(' ') : `Fatiado em ${fmt((performance.now() - t0) / 1000, 1)} s — arquivo preparado, ainda não enviado. Clique em Enviar para a impressora.`, !!r.experimental, 12000);
  } catch (e) { aviso('Não fatiou: ' + e.message, true); }
  finally { btn.disabled = false; setTimeout(() => (prog.hidden = true), 600); }
}
$('#btFatiar').onclick = fatiar;

function mostrarGcode(texto, extra) {
  if (S.vistaObj) { cena.remove(S.vistaObj.grupo); S.vistaObj.descartar(); }
  const d = GC.ler(texto, maquina());
  if (!d.ext.x0.length) throw new Error('o G-code não tem nenhum movimento que põe plástico');
  S.dados = d; S.fatiado = { texto, ...extra, thermal:thermalSummary(texto), sent:false }; S.conferencia = null;
  S.vistaObj = GC.montarVista(d);
  cena.add(S.vistaObj.grupo);
  S.visTipos = GC.TIPOS.map(() => true); S.vistaObj.tipos(S.visTipos);
  const nc = d.zs.length - 1;
  for (const id of ['#camAlta', '#camBaixa']) { $(id).max = nc; }
  $('#camAlta').value = nc; $('#camBaixa').value = 0;
  if (S.modoVista === 'conferencia') S.modoVista = 'tipo';
  $('#tipoVista').value = S.modoVista;
  aplicarMostrar(); atualizarReguas(true); desenharLegenda(); desenharFatiado(); atualizarBotoes();
}
function desenharFatiado() {
  const d = S.dados, F = S.fatiado; if (!d) return;
  const area = Math.PI * ((S.aj.filamento || 1.75) / 2) ** 2;
  const mm = F.resumo?.filamento_m ? F.resumo.filamento_m * 1000 : d.filamento_mm;
  const engine = F.resumo?.estimativas_prusa;
  const g = engine ? engine.massa_calculada_g : mm * area / 1000 * (S.aj.densidade_material || 1.24);
  const custo = engine ? engine.custo_calculado : (S.aj.custo_kg || 0) * g / 1000;
  const volume = engine && Number.isFinite(engine.volume_calculado_cm3) ? engine.volume_calculado_cm3 * 1000 : mm * area;
  const temCusto = engine ? Number.isFinite(custo) : !!S.aj.custo_kg;
  const tempoPrusa = engine && Number.isFinite(engine.tempo_normal_s) && engine.tempo_normal_s > 0 ? 'Modo normal (PrusaSlicer): '+GC.hms(engine.tempo_normal_s)+' · estimativa do perfil; não medição física' : 'Modo normal (estimativa da visualização): '+GC.hms(d.total);
  $('#blocoFatiado').hidden = false;
  $('#infoFatiado').innerHTML = `<dt>Filamento utilizado (m)</dt><dd>${fmt(mm / 1000, 2)}</dd><dt>Filamento utilizado (mm³)</dt><dd>${fmt(volume, 2)}</dd>`
    + `<dt>Filamento utilizado (g)</dt><dd>${Number.isFinite(g) ? fmt(g, 2) : '— (densidade não informada)'}</dd><dt>Custo</dt><dd>${temCusto ? 'R$ ' + fmt(custo, 2) : '— (confirme densidade e preço do kg em Config. de filamento)'}</dd>`
    + `<dt>Camadas</dt><dd>${d.zs.length} (até ${fmt(d.zs[d.zs.length - 1], 2)} mm)</dd><dt>Tempo estimado de impressão</dt><dd>${tempoPrusa}</dd>`
    + (F.arquivo ? `<dt>Arquivo</dt><dd title="${F.arquivo}">${F.arquivo.split('\\').pop()}</dd>` : '');
  const sup = F.resumo?.suportes;
  if (sup) $('#infoFatiado').innerHTML += `<dt>Camadas de suporte</dt><dd>${Number(sup.camadas_suporte)}</dd><dt>Área de balanço sem cobertura (soma por camada)</dt><dd>${fmt(Number(sup.area_sem_cobertura_mm2), 2)} mm²</dd><dt>Volume do envelope de suporte</dt><dd>${fmt(Number(sup.volume_envelope_mm3), 2)} mm³</dd>`;
  $('#conferenciaResumo').innerHTML = (S.apenasGcode || F.texto.includes(SIM_MARK)) ? '' : `<button class="bt-pequeno" id="btConferirLado">Conferir o G-code (teste de inversão)</button>`;
  const b = $('#btConferirLado'); if (b) b.onclick = conferir;
}

// ================================================================= visualização: réguas, legenda, mostrar
function atualizarReguas(inicio = false) {
  const d = S.dados; if (!d) return;
  const alta = +$('#camAlta').value, baixa = Math.min(+$('#camBaixa').value, alta);
  const mov = $('#movFim');
  const ini = d.iniCam[alta], fim = d.fimCam[alta];
  const estavaNoFim = inicio || +mov.value >= +mov.max;
  mov.min = ini; mov.max = fim;
  if (estavaNoFim || +mov.value < ini || +mov.value > fim) mov.value = fim;
  const ate = +mov.value;
  S.vistaObj.faixa(d.iniCam[baixa], ate);
  $('#rcTopo').textContent = `${fmt(d.zs[alta], 2)} (${alta + 1})`;
  $('#rcBase').textContent = `${fmt(d.zs[baixa], 2)} (${baixa + 1})`;
  const f = d.fim, i3 = ate * 3;
  S.vistaObj.cone.position.set(f[i3], f[i3 + 1], f[i3 + 2]);
  $('#movRot').textContent = `camada ${alta + 1} de ${d.zs.length} · ${fmt(d.tempoCam[alta], 1)} s nesta camada`;
  pedir();
}
$('#camAlta').oninput = () => { if (+$('#camAlta').value < +$('#camBaixa').value) $('#camBaixa').value = $('#camAlta').value; atualizarReguas(); };
$('#camBaixa').oninput = () => { if (+$('#camBaixa').value > +$('#camAlta').value) $('#camAlta').value = $('#camBaixa').value; atualizarReguas(); };
$('#movFim').oninput = () => atualizarReguas();
function desenharLegenda() {
  const d = S.dados; if (!d) return;
  const modo = S.modoVista;
  const esc = S.vistaObj.pintar(modo, S.conferencia?.por_camada);
  const el = $('#legItens');
  if (modo === 'tipo') {
    const tot = d.tempoTipo.reduce((a, b) => a + b, 0) || 1;
    const usados = GC.TIPOS.map((t, i) => ({ ...t, i, tempo: d.tempoTipo[i] })).filter(t => d.ext.tipo.includes(t.i));
    el.innerHTML = usados.map(t => `<div class="leg-item ${S.visTipos[t.i] ? '' : 'desligado'}" data-i="${t.i}" title="Clique para mostrar/esconder"><i style="background:${t.cor}"></i><span>${t.nome}</span><span class="t">${GC.hms(t.tempo)}</span><span class="p">${fmt(100 * t.tempo / tot, 1)}%</span></div>`).join('');
    $$('#legItens .leg-item').forEach(it => (it.onclick = () => { const i = +it.dataset.i; S.visTipos[i] = !S.visTipos[i]; S.vistaObj.tipos(S.visTipos); desenharLegenda(); pedir(); }));
  } else if (esc && esc.rotulos) {
    el.innerHTML = esc.rotulos.map((r, i) => `<div class="leg-grad"><i class="bola" style="width:14px;height:14px;border-radius:3px;background:${esc.cores[i]}"></i><span>${r}</span></div>`).join('');
  } else if (esc) {
    const un = { altura: 'mm', largura: 'mm', velocidade: 'mm/s', ventoinha: '%', temperatura: '°C', fluxo: 'mm³/s', tempoCamada: 's' }[modo];
    el.innerHTML = esc.cores.slice().reverse().map((c, i) => { const v = esc.max - (esc.max - esc.min) * i / (esc.cores.length - 1); return `<div class="leg-grad"><i class="bola" style="width:14px;height:14px;border-radius:3px;background:${c}"></i><span>${fmt(v, modo === 'fluxo' || modo === 'altura' || modo === 'largura' ? 2 : 0)} ${un}</span></div>`; }).join('');
  }
  $('#legTempo').innerHTML = `Tempo estimado de impressão: <b>Modo normal: ${GC.hms(d.total)}</b>`;
  pedir();
}
$('#tipoVista').onchange = e => {
  if (e.target.value === 'conferencia' && !S.conferencia) { e.target.value = S.modoVista; return conferir(); }
  S.modoVista = e.target.value; desenharLegenda();
};
function aplicarMostrar() {
  if (!S.vistaObj) return;
  const v = k => $(`[data-mostrar=${k}]`).checked;
  S.vistaObj.via.visible = v('deslocamento');
  S.vistaObj.pontos.ret.visible = v('retracoes');
  S.vistaObj.pontos.volta.visible = v('retornos');
  S.vistaObj.pontos.costura.visible = v('costuras');
  S.vistaObj.cone.visible = v('bico');
  grupoObjetos.visible = S.aba !== 'visualizar' || v('cascas');
  pedir();
}
$$('[data-mostrar]').forEach(c => (c.onchange = aplicarMostrar));

// ================================================================= exportar, cartão SD, enviar
function nomeArquivo() {
  const F = S.fatiado, base = (F?.nome || 'peca').replace(/[^\w\-]+/g, '_');
  return S.apenasGcode ? base : `${base}_${String(S.aj.altura_camada).replace('.', ',')}mm_PLA_BLU3_${GC.hms(S.dados.total).replace(/\s/g, '')}.gcode`;
}
function exportar() {
  if (!S.fatiado) return aviso('Fatie primeiro.', true);
  if(S.fatiado.texto.includes(SIM_MARK)) return aviso('Prévia experimental, exportação bloqueada.',true);
  const a = document.createElement('a');
  a.href = URL.createObjectURL(new Blob([S.fatiado.texto], { type: 'text/plain' }));
  a.download = nomeArquivo().endsWith('.gcode') ? nomeArquivo() : nomeArquivo() + '.gcode';
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000);
  aviso('G-code exportado (pasta de Downloads). Uma cópia já fica em PROGRAMA\\SAIDA.');
}
$('#btExportar').onclick = exportar;
$('#btCartao').onclick = async () => {
  if (!S.fatiado?.arquivo) return aviso('Este G-code não foi fatiado aqui: use “Exportar G-code”.', true);
  try {
    const cs = await api('/api/cartoes');
    if (!cs.length) return aviso('Nenhum cartão SD ou pendrive achado. Ponha o cartão da impressora no computador e clique de novo.', true);
    const html = `<p>Gravar <b>${nomeArquivo()}</b> no cartão?</p>` + cs.map((c, i) => `<label class="chk"><input type="radio" name="cartao" value="${i}" ${i ? '' : 'checked'}> ${c.unidade} (${c.livre_mb ?? '?'} MB livres)</label><br>`).join('');
    if (!(await confirmar('Cartão SD', html, 'Gravar'))) return;
    const i = +(document.querySelector('[name=cartao]:checked')?.value || 0);
    const r = await api('/api/gravar_cartao', { arquivo: S.fatiado.arquivo, unidade: cs[i].unidade, nome: nomeArquivo() });
    aviso('Gravado em ' + r.arquivo + '. Pode tirar o cartão e pôr na impressora.');
  } catch (e) { aviso(e.message, true); }
};
window.MESA_USB_PURGE=(mm,altura)=>{if(!Number.isFinite(mm)||mm<0||mm>.8||!Number.isFinite(altura)||altura<.05||altura>.5)throw Error('Purga fora da faixa');S.aj.purga_inicio_mm=mm;S.aj.purga_inicio_altura=altura;if(mm>0){S.aj.purga=false;S.aj.purga_extra=0}depoisDeMudarAjuste();aviso('Purga alterada. Refatie antes de imprimir.');};
window.MESA_OCTO_PROJECT=()=>({arquivo:S.fatiado?.arquivo||null,perfil:document.querySelector('#selImpressora')?.value||'',fluxo:S.aj?.fluxo_por_camada||[]});
window.MESA_OCTO_FLOW=(ranges)=>{S.aj.fluxo_por_camada=ranges;depoisDeMudarAjuste();aviso('Fluxo por camada alterado. Fatie novamente; nenhuma impressão em andamento mudou.');};
window.MESA_OCTO_Z=(perfil,z)=>{if(window.MESA_OCTO_PROJECT().perfil!==perfil||!Number.isFinite(z)||Math.abs(z)>3)throw Error('Perfil ou Z inválido');S.aj.ajuste_z=z;depoisDeMudarAjuste();aviso('Referência Z aplicada ao próximo fatiamento; confira a primeira camada.');};
$('#btEnviar').onclick = () => window.MESA_USB_DIRECT_MODE?.() ? painelImpressora() : window.MESA_OCTO_MODE?.() ? window.MESA_OCTO_OPEN?.() : painelImpressora();

// ================================================================= EXTRAS da BLU-3
$('#btExtras').onclick = e => { e.stopPropagation(); atualizarFerramentasExtras(); $('#menuExtras').hidden = !$('#menuExtras').hidden; };
let extrasInventory=null;
function atualizarFerramentasExtras(){
 const state=extraCompatibility(String(S.sel?.impressora||''),extrasInventory,!!window.MESA_PREVIEW);
 $$('#menuExtras [data-model]').forEach(b=>b.hidden=b.dataset.model==='blu3'&&!state.showBlu);
 const label=$('#extrasCompatStatus');if(label)label.textContent=state.message;
}
document.addEventListener('click', e => { if (!e.target.closest('#menuExtras')) $('#menuExtras').hidden = true; });
$$('#menuExtras [data-extra]').forEach(b => (b.onclick = () => { $('#menuExtras').hidden = true; EXTRAS[b.dataset.extra](); }));
async function abrirBibliotecaImportada(){
 let closed=false,busy=false;
 const c=janela('Biblioteca importada — PARA_IMPRESSORA',`<p class="nota">Arquivos originais preservados; duplicatas exatas agrupadas. G-code somente para visualização, sem envio ou exportação física. Amostras técnicas ainda não validadas permanecem no inventário.</p><p id="biResumo" role="status"></p><input id="biBusca" placeholder="Buscar nome ou variante" maxlength="150"><select id="biTipo"><option value="all">Todos</option><option value="modelo">Modelos 3D</option><option value="trajetoria">G-code</option><option value="amostra-tecnica">Amostras técnicas</option></select><div id="biLista" class="grade-pecas"></div><p id="biEstado" role="status"></p>`,()=>{closed=true;});
 const get=id=>c.querySelector('#'+id);
 try{
  const response=await fetch('biblioteca-importada.json');if(!response.ok)throw Error('Catálogo indisponível. Atualize o programa.');
  const cat=await response.json();if(closed)return;
  get('biResumo').textContent=cat.total_originais+' arquivos originais · '+cat.total_unicos+' conteúdos únicos · '+fmt(cat.bytes_unicos/1048576,2)+' MiB'+(window.MESA_PREVIEW?' · demonstração, arquivos disponíveis na instalação local.':'');
  async function open(item){if(closed||busy||window.MESA_PREVIEW||item.abertura==='inventario')return;busy=true;get('biEstado').textContent='Verificando e carregando '+item.nome+'…';try{
   const r=await fetch('/biblioteca-importada/'+encodeURIComponent(item.nome));if(!r.ok){let msg='Original indisponível.';try{msg=(await r.json()).erro||msg;}catch(_){}throw Error(msg);}
   if(item.abertura==='visualizacao'){
    const original=await r.text();if(closed)return;
    if(!original.trim())throw Error('G-code vazio.');
    fecharJanela();abrirGcode(SIM_MARK+'\n'+original,item.nome);return;
   }
   const bytes=await r.arrayBuffer();if(closed)return;
   fecharJanela();await abrirArquivos([new File([bytes],item.nome)]);
  }catch(e){if(!closed)get('biEstado').textContent=e.message;else aviso(e.message,true);}finally{busy=false;}}
  function render(){const list=get('biLista');list.replaceChildren();const query=get('biBusca').value.trim().toLowerCase(),type=get('biTipo').value;let count=0;
   for(const item of cat.itens){if(type!=='all'&&item.categoria!==type)continue;if(query&&![item.nome,...item.aliases].some(n=>n.toLowerCase().includes(query)))continue;count++;
    const b=document.createElement('button'),title=document.createElement('b'),small=document.createElement('small');title.textContent=item.nome;
    small.textContent=item.formato.toUpperCase()+' · '+fmt(item.bytes/1024,1)+' KiB · '+(item.abertura==='inventario'?'amostra técnica não homologada':item.abertura==='visualizacao'?'abrir somente na visualização':'carregar modelo não homologado')+(item.aliases.length?' · '+item.aliases.length+' duplicata(s) exata(s)':'')+(item.analise?.estado==='visualizador-testado'?' · '+item.analise.camadas_visualizador+' camadas no visualizador':'');
    b.append(title,document.createElement('br'),small);b.disabled=!!window.MESA_PREVIEW||item.abertura==='inventario';b.title=item.aliases.join('\n');b.onclick=()=>open(item);list.append(b);
   }if(!count)list.textContent='Nenhum arquivo corresponde à busca.';
  }
  get('biBusca').oninput=render;get('biTipo').onchange=render;render();
 }catch(e){if(!closed)get('biEstado').textContent=e.message;}
}
const EXTRAS = {
  laboratorioFatiadores:()=>openSlicerLab({janela,api,getPieces:pecasParaFatiar,preview:!!window.MESA_PREVIEW}),
  pecas: async () => {
    const lista = await api('/api/pecas_teste').catch(() => []);
    // Mesmo sem as peças originais, a biblioteca importada continua acessível.
    const SOBRE = { '1_cubo': 'medidas e paredes', '1b_cubo': 'cubo com letras', '2_teste': 'parte no ar a 37°', '3_teste': 'paredes de várias espessuras', '4_teste': 'ponte entre dois pilares', '5_torre': 'base estreita, gruda na mesa?', '6_suporte': 'peça real (suporte de celular)', 'anel': 'anel do Mickey' };
    const c = janela('Peças de teste da BLU-3', `<p class="nota">As peças da pasta “Itens para Imprimir - Testes”. Clique para pôr na mesa (pode pôr várias).</p><button id="btBibliotecaImportada">Biblioteca importada — PARA_IMPRESSORA</button><p class="nota">Modelos, trajetórias G-code e amostras técnicas catalogados separadamente.</p><div class="grade-pecas">${lista.map((p, i) => `<button data-i="${i}"><b>${p.nome.replace(/_/g, ' ')}</b><br><small>${Object.entries(SOBRE).find(([k]) => p.nome.startsWith(k))?.[1] || ''}</small></button>`).join('')}</div>`);
    c.querySelector('#btBibliotecaImportada').onclick=()=>{fecharJanela();abrirBibliotecaImportada();};
    c.querySelectorAll('[data-i]').forEach(b => (b.onclick = async () => {
      const p = lista[+b.dataset.i];
      try { const buf = await (await fetch(p.url)).arrayBuffer(); guardar(); adicionarObjeto(MA.lerSTL(buf), p.nome); arranjar(false); selecionar(S.objetos[S.objetos.length - 1].inst[0]); aviso(p.nome + ' na mesa.'); }
      catch (e) { aviso(e.message, true); }
    }));
  },
  densa: () => {
    const c = janela('Peça densa / para lixar', `<p>Muda só a configuração de impressão (fica marcada como modificada; “Descartar mudanças” volta).</p>
      <div class="botoes"><button class="principal" data-d="densa">Peça densa (100% cheia)</button><button data-d="lixar">Para lixar (casca grossa)</button><button data-d="normal">Voltar ao perfil</button></div>
      <p class="nota"><b>Densa</b>: preenchimento 100% em linhas, 4 perímetros. Para peça de uso que precisa de força, ou para substituir uma peça quebrada igual.<br>
      <b>Para lixar</b>: 6 perímetros (≈ 2,7 mm de parede), 8 camadas de topo e 6 de base, preenchimento 25%: dá para lixar sem chegar no miolo.</p>`);
    c.querySelectorAll('[data-d]').forEach(b => (b.onclick = () => {
      const d = b.dataset.d;
      if (d === 'densa') Object.assign(S.aj, { preenchimento: 100, padrao: 'linhas', paredes: 4 });
      else if (d === 'lixar') Object.assign(S.aj, { paredes: 6, camadas_topo: 8, camadas_base: 6, preenchimento: 25 });
      else for (const k of ['preenchimento', 'padrao', 'paredes', 'camadas_topo', 'camadas_base']) S.aj[k] = S.base[k];
      depoisDeMudarAjuste(); fecharJanela(); aviso('Configuração aplicada. Clique em Fatiar agora.');
    }));
  },
  // 07/12 (pedido do doug: reparo de arquivos corrompidos): conserta a malha dos objetos da mesa ou um arquivo escolhido
  reparoAvancado: () => openRepair({objects:S.sel3d?[S.sel3d.userData.obj]:S.objetos,window:janela,save:guardar,notify:aviso,apply:(o,r)=>{if(!S.objetos.includes(o))throw Error('Peça não está na mesa.');if(o.assembly)throw Error('Reparo de peça vinculada ainda não homologado; conserve o encaixe e edite o modelo original.');const g=new THREE.BufferGeometry();g.setAttribute('position',new THREE.Float32BufferAttribute(r.positions,3));g.setIndex(r.indices);g.computeVertexNormals();g.computeBoundingBox();g.computeBoundingSphere();o.geo=g;o.info=MA.info(g);for(const m of o.inst)m.geometry=g;mudouCena();}}),
  reparar: () => {
    const linha = (rot, a, d) => `<tr><td>${rot}</td><td>${a}</td><td><b>${d}</b></td></tr>`;
    const consertar = (o, extra = []) => {
      if(o.assembly)return '<p>Peça vinculada à montagem: reparo ignorado para proteger os encaixes.</p>';
      const antes = o.info || MA.info(o.geo);
      const { geo, relatorio: r } = MA.reparar(o.geo);
      const depois = MA.info(geo);
      o.geo = geo; o.info = depois;
      for (const m of o.inst) m.geometry = geo;
      const feito = [
        r.repetidos && `${r.repetidos} triângulos repetidos tirados`, r.achatados && `${r.achatados} triângulos achatados tirados`,
        r.virados && `${r.virados} faces viradas para o lado certo`, r.pedacosInvertidos && `${r.pedacosInvertidos} pedaço(s) inteiro(s) do avesso desvirado(s)`,
        r.buracos && `${r.buracos} buraco(s) tampado(s) com ${r.tampas} triângulos`, ...extra].filter(Boolean);
      return `<h4>${o.nome}</h4><table class="tabela"><tr><th></th><th>Antes</th><th>Depois</th></tr>`
        + linha('Arestas abertas (buracos)', antes.abertas, depois.abertas) + linha('Arestas com mais de 2 faces', antes.demais, depois.demais)
        + linha('Faces', antes.faces.toLocaleString('pt-BR'), depois.faces.toLocaleString('pt-BR')) + linha('Volume (mm³)', fmt(antes.volume), fmt(depois.volume))
        + `</table><p class="nota">${feito.length ? feito.join('; ') + '.' : 'Nada para consertar: a malha já estava fechada e certa.'}`
        + (depois.demais ? ' As arestas com mais de 2 faces ficam como estão (não há conserto seguro automático).' : '') + '</p>';
    };
    const alvos = S.sel3d ? [S.sel3d.userData.obj] : S.objetos;
    const c = janela('Consertar arquivo estragado', `<p>Conserta a malha: tira triângulos repetidos e achatados, vira para fora as faces do avesso e tampa os buracos. Também abre STL cortado no meio ou com números estragados (lê o que der).</p>
      <div class="botoes"><button class="principal" data-r="mesa" ${alvos.length ? '' : 'disabled'}>Consertar ${S.sel3d ? 'o objeto escolhido' : 'os objetos da mesa'}</button><button data-r="arquivo">Abrir um STL estragado…</button></div><div id="resRep"></div>`);
    c.querySelector('[data-r="mesa"]').onclick = () => {
      guardar();
      c.querySelector('#resRep').innerHTML = alvos.map(o => consertar(o)).join('');
      mudouCena(); aviso('Malha consertada (Ctrl+Z desfaz).');
    };
    c.querySelector('[data-r="arquivo"]').onclick = () => {
      const inp = document.createElement('input'); inp.type = 'file'; inp.accept = '.stl';
      inp.onchange = async () => {
        const f = inp.files[0]; if (!f) return;
        try {
          const geo = MA.lerSTL(await f.arrayBuffer()), avisosLeitura = MA.lerSTL.ultimo || [];
          guardar();
          const { obj, m } = adicionarObjeto(geo, f.name.replace(/\.[^.]+$/, ''));
          c.querySelector('#resRep').innerHTML = consertar(obj, avisosLeitura);
          assentar(m); arranjar(false); selecionar(m);
        } catch (e) { c.querySelector('#resRep').innerHTML = `<p class="erro">Não deu para ler: ${e.message}</p>`; }
      };
      inp.click();
    };
  },
  abrirgcode: () => {
    const inp = document.createElement('input'); inp.type = 'file'; inp.accept = '.gcode,.gco,.g';
    inp.onchange = async () => { const f = inp.files[0]; if (f) abrirGcode(await f.text(), f.name); };
    inp.click();
  },
  conferir: () => conferir(),
  comparar: () => comparar(),
  retomar: () => retomar(),
  nivelar: () => nivelar(),
  impressora: () => painelImpressora(),
  aprendeu: () => { internalPages.open('conhecimento.html'); },
  scan3d: () => abrirFoto3D(),
};

function abrirGcode(texto, nome) {
  try {
    const known=v=>/moldura20|molduraconectada|moldurateste|molduraeconomica|economica20|contorno20/.test(String(v||'').normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/[^a-z0-9]+/g,''));
    if(known(nome)||texto.slice(0,200000).split('\n').some(l=>l.trimStart().startsWith(';')&&known(l))){
      texto=SIM_MARK+'\n'+texto;
      aviso('Moldura importada: apenas inspeção. Gere novamente pelo cartão dedicado pós-flash.',true);
    }
    S.apenasGcode = true;
    mostrarGcode(texto, { nome: nome.replace(/\.[^.]+$/, ''), arquivo: null });
    trocarAba('visualizar');
    aviso(`${nome}: ${S.dados.zs.length} camadas, ${GC.hms(S.dados.total)}.`);return true;
  } catch (e) { S.apenasGcode = false; aviso(nome + ': ' + e.message, true);return false; }
}

// ---------------------------------------------------------------- conferir (teste de inversão do G-code)
async function conferir() {
  if (!S.fatiado || S.apenasGcode) return aviso('Fatie a mesa aqui primeiro (o teste compara o G-code com a peça).', true);
  aviso('Conferindo: refazendo cada camada a partir do G-code…', false, 20000);
  try {
    const r = await api('/api/conferir', {});
    S.conferencia = r;
    const ruins = (r.por_camada || []).filter(c => c.contorno_pct < 99).length;
    $('#conferenciaResumo').innerHTML = `<b>Conferência do G-code</b><dl><dt>Contorno bate</dt><dd class="${r.contorno_iou_pct >= 99 ? 'ok' : 'alerta'}">${fmt(r.contorno_iou_pct, 2)}%</dd><dt>Casca coberta</dt><dd>${fmt(r.cobertura_casca_pct, 2)}%</dd><dt>Plástico fora</dt><dd>${fmt(r.plastico_fora_pct, 2)}%</dd><dt>Pontes apoiadas</dt><dd>${r.ponte_ancorada_pct === null ? 'sem ponte' : fmt(r.ponte_ancorada_pct, 1) + '%'}</dd><dt>Camadas abaixo de 99%</dt><dd>${ruins}</dd></dl><p class="nota">Verde/amarelo/vermelho na vista “Conferência”.</p>`;
    S.modoVista = 'conferencia'; $('#tipoVista').value = 'conferencia';
    trocarAba('visualizar'); desenharLegenda();
    aviso(`Conferido: contorno ${fmt(r.contorno_iou_pct, 2)}%, casca ${fmt(r.cobertura_casca_pct, 2)}%.`);
  } catch (e) { aviso('Não conferiu: ' + e.message, true); }
}

// ---------------------------------------------------------------- comparar com o PrusaSlicer de verdade
async function abrirFoto3D(){
  if(window.MESA_PREVIEW){aviso('A reconstrução é executada no Mesa3D instalado.',true);return;}
  let alive=true,busy=false,stl=null,state=null,mode='foto';
  const c=janela('Foto ou vídeo para 3D — SCAN3D integrado',`<p>Selecione um arquivo do objeto e informe a altura real. A reconstrução por silhuetas é experimental; não equivale a fotogrametria métrica. Revise a malha antes de fatiar.</p><label>Origem <select id="scanMode"><option value="foto">Foto</option><option value="video">Vídeo gravado</option></select></label><label>Arquivo <input type="file" id="scanPhoto" accept="image/*"></label><label>Altura (mm) <input id="scanHeight" type="number" min="0.5" max="5000" step="0.5" value="100"></label><label id="scanRotationRow" hidden>Rotação registrada (graus) <input id="scanRotation" type="number" min="30" max="720" value="360"></label><div class="botoes"><button class="principal" id="scanBuild" disabled>Reconstruir foto</button><button id="scanAdd" disabled>Adicionar à mesa</button></div><progress id="scanProgress" hidden></progress><p id="scanStatus" role="status" aria-live="polite">Verificando o motor incorporado…</p><img id="scanPreview" alt="Prévia da reconstrução" hidden style="max-width:100%;max-height:240px;object-fit:contain"><p class="nota" id="scanHelp">O processamento é local, a partir de arquivos; não aciona a câmera.</p>`,()=>{alive=false;});
  const type=c.querySelector('#scanMode'),file=c.querySelector('#scanPhoto'),height=c.querySelector('#scanHeight'),rotation=c.querySelector('#scanRotation'),rotationRow=c.querySelector('#scanRotationRow'),build=c.querySelector('#scanBuild'),add=c.querySelector('#scanAdd'),progress=c.querySelector('#scanProgress'),status=c.querySelector('#scanStatus'),preview=c.querySelector('#scanPreview'),help=c.querySelector('#scanHelp');
  const configure=()=>{mode=type.value;const video=mode==='video';file.value='';stl=null;add.disabled=true;preview.hidden=true;rotationRow.hidden=!video;file.accept=video?'.mp4,.avi,.mkv,.mov,.webm,.m4v':'image/*';build.textContent=video?'Reconstruir vídeo':'Reconstruir foto';const ready=!!state?.[video?'scan3d_video':'scan3d_foto'];build.disabled=!ready;status.textContent=ready?'Motor incorporado pronto.':'Repare a instalação Mesa3D: motor incorporado indisponível.';help.textContent=video?'Trecho gravado de 6–600 quadros, até 20 MB. O SCAN3D analisa no máximo 48 quadros; não abre a câmera.':'Imagem de até 30 MB; processamento local sem câmera.';};
  try{state=await api('/api/estado');if(!alive)return;configure();}catch(e){if(alive)status.textContent=e.message;return;}
  type.onchange=configure;
  build.onclick=async()=>{if(busy||!alive)return;const f=file.files[0],h=Number(height.value),video=mode==='video',ext=f?.name.match(/\.[^.]+$/)?.[0].toLowerCase(),volta=Number(rotation.value);const allowed=video?['.mp4','.avi','.mkv','.mov','.webm','.m4v'].includes(ext):f?.type.startsWith('image/');if(!f||!allowed||f.size>(video?20_000_000:30_000_000)||!Number.isFinite(h)||h<.5||h>5000||(video&&(!Number.isFinite(volta)||volta<30||volta>720))){status.textContent=video?'Escolha vídeo permitido de até 20 MB, altura entre 0,5 e 5.000 mm e rotação entre 30 e 720 graus.':'Escolha uma imagem de até 30 MB e altura entre 0,5 e 5.000 mm.';return;}busy=true;stl=null;add.disabled=true;build.disabled=true;type.disabled=true;preview.hidden=true;progress.hidden=false;status.textContent=video?'Analisando quadros e reconstruindo a malha localmente. Aguarde…':'Reconstruindo a malha localmente. Aguarde…';try{const data=await new Promise((resolve,reject)=>{const fr=new FileReader();fr.onload=()=>resolve(fr.result);fr.onerror=()=>reject(Error('Não foi possível ler o arquivo.'));fr.readAsDataURL(f);});if(!alive)return;const r=await api(video?'/api/video3d':'/api/foto3d',video?{video:data,formato:ext,altura_mm:h,volta_graus:volta,res:64}:{imagem:data,altura_mm:h,res:96});if(!alive)return;const path=r.arquivos?.stl;if(typeof path!=='string'||!/^\/saida\/scan3d_(foto|video)_[a-f0-9]{32}\/[^/]+\.stl$/i.test(path))throw Error('A saída STL não corresponde ao motor local.');stl=path;if(!video&&typeof r.recorte==='string'&&r.recorte.startsWith('data:image/png;base64,')){preview.src=r.recorte;preview.hidden=false;}else if(video&&typeof r.arquivos?.preview==='string'&&/^\/saida\/scan3d_video_[a-f0-9]{32}\/[^/]+\.png$/i.test(r.arquivos.preview)){preview.src=r.arquivos.preview;preview.hidden=false;}const n=video?Number(r.relatorio?.quadros_amostrados):0;status.textContent=(n>0?`${n} quadros analisados. `:'')+'Malha experimental gerada. Confira a prévia e adicione à mesa somente quando quiser.';add.disabled=false;}catch(e){if(alive)status.textContent=e.message;}finally{busy=false;if(alive){progress.hidden=true;build.disabled=false;type.disabled=false;}}};
  add.onclick=async()=>{if(!stl||busy||!alive)return;busy=true;type.disabled=true;add.disabled=true;build.disabled=true;status.textContent='Carregando a malha…';try{const r=await fetch(stl);if(!r.ok)throw Error('STL indisponível.');const g=MA.lerSTL(await r.arrayBuffer());if(!alive)return;guardar();if(S.aba!=='preparar')trocarAba('preparar');const m=adicionarObjeto(g,mode==='video'?'Vídeo SCAN3D':'Foto SCAN3D').m;posicionarNovo(m);mudouCena();selecionar(m);fecharJanela();enquadrar();aviso('Modelo experimental adicionado. Revise a geometria.');}catch(e){if(alive){status.textContent=e.message;add.disabled=false;}}finally{busy=false;if(alive){type.disabled=false;build.disabled=false;}}};
}

async function comparar() {
  if (!S.fatiado || S.apenasGcode) return aviso('Fatie a mesa aqui primeiro.', true);
  const c = janela('Comparar com o PrusaSlicer 2.9.5', '<p>Fatiando a mesma mesa no PrusaSlicer integrado (CLI, perfil da BLU-3)…</p>');
  try {
    const r = await api('/api/comparar_prusa', { impressora: S.sel.impressora, impressao: S.sel.impressao, filamento: S.sel.filamento });
    const P = r.prusaslicer, N = r.nosso;
    let tPrusa = null;
    try { const txt = await (await fetch('/saida/' + P.gcode.split('\\').pop())).text(); tPrusa = GC.ler(txt, maquina()); S.gcodePrusa = { texto: txt, nome: P.gcode.split('\\').pop() }; } catch (_) {}
    c.innerHTML = `<table><tr><th></th><th class="num">Este programa</th><th class="num">PrusaSlicer 2.9.5</th></tr>
      <tr><td>Camadas</td><td class="num">${N.camadas}</td><td class="num">${P.camadas}</td></tr>
      <tr><td>Filamento (m)</td><td class="num">${fmt(N.filamento_m)}</td><td class="num">${fmt(P.filamento_m)}</td></tr>
      <tr><td>Filamento (g)</td><td class="num">${fmt(N.gramas, 1)}</td><td class="num">${fmt(P.filamento_g, 1)}</td></tr>
      <tr><td>Tempo (o que o PrusaSlicer escreve)</td><td class="num">—</td><td class="num">${P.tempo_texto || '—'}</td></tr>
      <tr><td>Tempo (mesma conta para os dois, nesta tela)</td><td class="num">${GC.hms(S.dados.total)}</td><td class="num">${tPrusa ? GC.hms(tPrusa.total) : '—'}</td></tr>
      <tr><td>Segundos para fatiar</td><td class="num">${fmt(N.segundos_fatiando, 1)}</td><td class="num">${fmt(P.segundos, 1)}</td></tr></table>
      <p class="nota">O PrusaSlicer usa os perfis de sistema escolhidos (sem as suas mudanças não salvas). As peças ficam no mesmo lugar da mesa.</p>
      <div class="botoes"><button id="verPrusa">Ver o G-code do PrusaSlicer aqui</button></div>`;
    c.querySelector('#verPrusa').onclick = () => { fecharJanela(); abrirGcode(S.gcodePrusa.texto, S.gcodePrusa.nome); };
  } catch (e) { c.innerHTML = `<p style="color:var(--erro)">Não deu: ${e.message}</p>`; }
}

// ---------------------------------------------------------------- continuar de onde parou
async function retomar() {
 let closed=false;
 const c=janela('Recuperação de impressão — alinhamento assistido',`<p>Após queda de energia, a posição física XYZ/E não é conhecida com certeza. Não faça homing ou descida automática sobre a peça.</p><h4>0. Central de trabalhos recuperáveis</h4><p class="nota">Histórico local de envios físicos; estado de envio não comprova impressão concluída. Selecione um trabalho ou avalie um arquivo independente.</p><div class="botoes"><input id="rcSearch" maxlength="120" placeholder="Nome, modelo, porta ou hash"><select id="rcStatus"><option value="all">Todos os envios</option><option value="unfinished">Envios não concluídos</option><option value="sending">Envio em andamento ou interrompido sem registro final</option><option value="interrupted">Interrompido</option><option value="sent">Enviado integralmente</option></select><button id="rcFind">Buscar</button></div><select id="rcJobs" size="5" style="width:100%" aria-label="Trabalhos registrados"></select><div class="botoes"><button id="rcPagePrev" disabled>Anterior</button><button id="rcPageNext" disabled>Próxima</button><button id="rcIndependent">Avaliar arquivo independente</button></div><p id="rcHistoryInfo" role="status"></p><p id="rcStorage" class="nota"></p><p id="rcCheckpoint" class="nota"></p><p id="rcDeviceIdentity" class="nota"></p><button id="rcVerify" disabled>Verificar integridade do original</button> <button id="rcLoad" disabled>Carregar original selecionado</button><p id="rcIntegrity" role="status"></p><h4>Backup e transferência de trabalhos</h4><p class="nota">Pacote JSON local, com originais e metadados verificados. Até 500 trabalhos ou 32 MiB de conteúdo canônico. Importação apenas acrescenta registros; conflitos não sobrescrevem nada.</p><div class="botoes"><button id="rcBackupAll">Exportar histórico</button><button id="rcBackupOne" disabled>Exportar trabalho</button><button id="rcOriginalFile" disabled>Baixar G-code original</button><button id="rcImport">Importar pacote</button><input id="rcImportFile" type="file" accept=".json,application/json" hidden></div><p id="rcBackupInfo" role="status"></p><h4>1. Referências de posicionamento</h4><label>Camada de referência <input id="rcBase" type="number" min="1" value="1"></label> <button id="rcPlan">Ler contornos</button><label>Contorno <select id="rcContour" disabled></select></label><p class="nota">Escolha o contorno da peça física. Use pontos sugeridos ou marque 3 ou 4 vértices reais na vista superior.</p><svg id="rcDiagram" viewBox="0 0 480 280" style="width:100%;max-height:280px;background:#0b2030;border:1px solid #285469" aria-label="Contorno nominal e referências"></svg><button id="rcAuto" disabled>Pontos sugeridos</button> <button id="rcManual" disabled>Marcar pontos manualmente</button><p id="rcRefs" role="status"></p><h4>2. Conferir posição e orientação</h4><p>Meça cada referência na origem XY verificada da mesa. Não use o bico como sensor de contato. Confirme a frente da peça, inclusive em caso de simetria.</p><div id="rcMeasures"></div><label>Tolerância XY (mm) <input id="rcTol" type="number" min=".01" max="1" step=".01" value=".25"></label><h4>3. Conferir altura e fixação</h4><label>Altura física medida (mm) <input id="rcHeight" type="number" min="0" step=".01"></label> <label>Última camada realmente completa <input id="rcLast" type="number" min="1" step="1"></label><p id="rcLayers" class="nota"></p><label>Tolerância Z (mm) <input id="rcZTol" type="number" min=".01" max=".5" step=".01" value=".1"></label><div><label><input id="rcOrigin" type="checkbox"> Origem XYZ e dimensões reais verificadas.</label></div><div><label><input id="rcOrient" type="checkbox"> Orientação e correspondência dos pontos conferidas fisicamente.</label></div><div><label><input id="rcFixed" type="checkbox"> Peça fixada à mesa; obstáculos e acessórios identificados.</label></div><div><label><input id="rcComplete" type="checkbox"> Última camada confirmada visualmente, não pelo contador do envio.</label></div><button id="rcAssess" disabled>Avaliar alinhamento</button><pre id="rcOut" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre><h4>4. Reconstrução e aproximação virtual</h4><p>Somente simulação de coordenadas nominais. Informe uma posição inicial hipotética e a envoltória aproximada do cabeçote. Nenhum comando é enviado.</p><div><label>X inicial <input id="rcSX" type="number" step="any"></label> <label>Y inicial <input id="rcSY" type="number" step="any"></label> <label>Z inicial <input id="rcSZ" type="number" step="any"></label></div><p>Meça a envoltória do cabeçote a partir da ponta, em cada sentido (mm). Inclua ventoinhas, carenagem e sensores.</p><div><label>X− <input id="rcHead0" type="number" min="0" max="100" step="any" style="width:80px"></label> <label>X+ <input id="rcHead1" type="number" min="0" max="100" step="any" style="width:80px"></label> <label>Y− <input id="rcHead2" type="number" min="0" max="100" step="any" style="width:80px"></label> <label>Y+ <input id="rcHead3" type="number" min="0" max="100" step="any" style="width:80px"></label> <label>Z− <input id="rcHead4" type="number" min="0" max="100" step="any" style="width:80px"></label> <label>Z+ <input id="rcHead5" type="number" min="0" max="100" step="any" style="width:80px"></label></div><label>Obstáculos adicionais (até 32): uma linha por caixa, Xmin Ymin Zmin Xmax Ymax Zmax em mm <textarea id="rcObstacles" rows="3" placeholder="Ex.: 10 20 0 18 30 6"></textarea></label><p class="nota">Grampos e acessórios devem ser cadastrados. O volume nominal é o da ponta, não o da carenagem.</p><button id="rcSim" disabled>Reconstruir e simular</button><svg id="rcPath" viewBox="0 0 480 280" style="width:100%;max-height:280px;background:#0b2030;border:1px solid #285469" aria-label="Simulação da aproximação"></svg><div class="botoes"><button id="rcStepPrev" disabled>Passo anterior</button><input id="rcStep" type="range" min="0" max="0" value="0" disabled><button id="rcStepNext" disabled>Próximo passo</button></div><p id="rcStepInfo" role="status"></p><pre id="rcSimOut" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre><h4>Comparação da continuação nominal</h4><p class="nota">Reexecuta matematicamente o trecho restante, a partir de um estado hipotético. Não simula a descida, nem envia comandos.</p><label>Interromper virtualmente após N movimentos (opcional) <input id="rcInterrupt" type="number" min="0" max="100000" step="1" placeholder="Completa"></label><button id="rcCompare" disabled>Comparar trajetória restante</button><pre id="rcCompareOut" style="white-space:pre-wrap;overflow-wrap:anywhere" role="status"></pre><button id="rcExport" disabled>Exportar plano JSON</button><h4>5. Laboratório de recuperação — independente da máquina conectada</h4><p>Executa cenários sintéticos em instâncias virtuais isoladas. Os cenários do planejador avançado modelam fila, aquecimento e extrusão somente em memória; falhas são injetadas. Nenhum aquecimento ou movimento físico, nem alteração do diário real.</p><label>Cenário <select id="rcLabCase"><option value="nominal">Referência nominal</option><option value="power-loss">Queda de energia / reinício</option><option value="queued-ack">Confirmação sem movimento executado</option><option value="journal-lag">Movimento sem confirmação persistida</option><option value="lost-position">Perda de posição reportada</option><option value="silent-slip">Deslocamento físico não reportado</option><option value="file-mismatch">Arquivo diferente</option><option value="device-mismatch">Instância USB diferente</option><option value="piece-shift">Fixação da peça não confirmada</option><optgroup label="Planejador virtual avançado"><option value="planner-queue">Fila: confirmação antes da execução</option><option value="planner-heat">Aquecimento e extrusão a frio</option><option value="planner-flow">Retração e falha de alimentação</option><option value="planner-power">Reinício durante movimento</option><option value="planner-acceleration">Aceleração e desaceleração (nominal)</option><option value="planner-collision">Colisão virtual e desvio elevado</option><option value="planner-axis-loss">Perda de passos e posição divergente (simulação)</option><option value="planner-runtime-collision">Colisão após perda de passos (simulação)</option><option value="planner-travel-limit">Limite físico após perda de passos (simulação)</option><option value="planner-vibration">Vibração e ressonância (modelo analítico)</option><option value="planner-motion-vibration">Vibração integrada à trajetória nominal</option><option value="planner-vibration-clearance">Folga do cabeçote sob vibração (estimativa)</option><option value="planner-deposition">Peça em crescimento: cruzamento de cordões (cápsulas XY)</option><option value="planner-cooling">Resfriamento do filamento (estimativa)</option><option value="planner-shrinkage">Contração térmica livre (estimativa)</option><option value="planner-layer-support">Suporte entre camadas (estimativa geométrica)</option><option value="planner-fan-cooling">Ventilação e resfriamento variável (estimativa)</option></optgroup></select></label><button id="rcLabRun">Executar cenário virtual</button><pre id="rcLabOut" style="white-space:pre-wrap;overflow-wrap:anywhere" role="status"></pre><p class="nota">Não gera comandos de movimento, homing, G92 ou retomada. Referências compatíveis não garantem ausência de colisões.</p>`,()=>{closed=true;});
 const get=id=>c.querySelector('#'+id);let checkpoint=null,plan=null,source=null,sourceFile=null,contours=[],landmarks=[],manualIndices=null,mapper=null,simulationEpoch=0,poseMarker=null,poseMap=null,loadedDigest=null,loadedSource=null,deviceIdentity=null,labEpoch=0,historyEpoch=0,selectionEpoch=0,historyCursor=null,nextCursor=null,backCursors=[],historyBusy=false,historyFilter={query:'',status:'all'},selectedReady=false,loadingOriginal=false,selectionPending=false,independent=false,archiveBusy=false;
 const diagram=get('rcDiagram'),measure=get('rcMeasures'),select=get('rcContour');
 function clearSimulation(){get('rcCompare').disabled=true;get('rcCompareOut').textContent='';simulationEpoch++;if(plan){delete plan.simulacao;delete plan.identidade_arquivo;}get('rcPath').replaceChildren();get('rcSimOut').textContent='';poseMarker=poseMap=null;get('rcStep').value='0';get('rcStep').max='0';get('rcStep').disabled=get('rcStepPrev').disabled=get('rcStepNext').disabled=true;get('rcStepInfo').textContent='';} function invalidate(){clearSimulation();plan=null;get('rcExport').disabled=get('rcSim').disabled=true;get('rcOut').textContent='';}
 function clearGeometry(){invalidate();source=null;sourceFile=null;contours=[];landmarks=[];manualIndices=null;mapper=null;diagram.replaceChildren();measure.replaceChildren();select.replaceChildren();select.disabled=get('rcAuto').disabled=get('rcManual').disabled=get('rcAssess').disabled=true;get('rcRefs').textContent='';get('rcLayers').textContent='';}
 function resetMeasurements(){for(const id of ['rcOrigin','rcOrient','rcFixed','rcComplete'])get(id).checked=false;get('rcHeight').value='';get('rcLast').value='';get('rcBase').value='1';}
 function currentContour(){return contours[Number(select.value)];}
 function svg(tag,attrs,text){const node=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))node.setAttribute(k,String(v));if(text!==undefined)node.textContent=text;diagram.append(node);return node;}
 function draw(){diagram.replaceChildren();const ct=currentContour();if(!ct)return;const p=ct.points,lo=[Infinity,Infinity],hi=[-Infinity,-Infinity];for(const v of p)for(let i=0;i<2;i++){lo[i]=Math.min(lo[i],v[i]);hi[i]=Math.max(hi[i],v[i]);}
  const scale=Math.min(412/Math.max(1,hi[0]-lo[0]),210/Math.max(1,hi[1]-lo[1])),cx=(lo[0]+hi[0])/2,cy=(lo[1]+hi[1])/2;mapper=([x,y])=>[240+(x-cx)*scale,140-(y-cy)*scale];
  svg('polygon',{points:p.map(v=>mapper(v).join(',')).join(' '),fill:'#153548',stroke:'#57d8ee','stroke-width':1.5});svg('text',{x:12,y:18,fill:'#c5dce5','font-size':11},'+Y ↑   +X → · vista superior');
  for(const l of landmarks){const [x,y]=mapper(l.xy);svg('circle',{cx:x,cy:y,r:5,fill:'#ffce65'});svg('text',{x:x+8,y:y-8,fill:'#ffce65','font-size':13},l.id);}
  if(manualIndices)for(const i of manualIndices){const [x,y]=mapper(p[i]);svg('circle',{cx:x,cy:y,r:4,fill:'#72ffb3'});}
 }
 function setPoints(points){invalidate();landmarks=points;measure.replaceChildren();for(const p of points){const row=document.createElement('div');row.textContent=p.id+' — nominal X '+fmt(p.xy[0],3)+' / Y '+fmt(p.xy[1],3)+' mm · medido ';for(const axis of ['X','Y']){const label=document.createElement('label'),inp=document.createElement('input');inp.type='number';inp.step='any';inp.placeholder=axis+' mm';inp.dataset.axis=axis;inp.dataset.point=p.id;inp.style.width='95px';inp.oninput=invalidate;label.textContent=axis+' ';label.append(inp);row.append(label);}measure.append(row);}get('rcRefs').textContent=points.length?points.length+' referências. Meça os pontos e fixe a base.':'Marque 3 ou 4 pontos não colineares.';get('rcAssess').disabled=points.length<3;draw();}
 function suggest(){manualIndices=null;try{setPoints(contourLandmarks(currentContour()));}catch(e){setPoints([]);get('rcRefs').textContent=e.message+' Use a seleção manual.';}}
 select.onchange=suggest;get('rcAuto').onclick=suggest;get('rcManual').onclick=()=>{manualIndices=[];setPoints([]);get('rcRefs').textContent='Clique próximo de um vértice para marcar A, B, C e D.';};
 diagram.onclick=e=>{if(!manualIndices||!mapper||!currentContour())return;const matrix=diagram.getScreenCTM();if(!matrix)return;const click=diagram.createSVGPoint();click.x=e.clientX;click.y=e.clientY;const q=click.matrixTransform(matrix.inverse());let best=-1,distance=Infinity;currentContour().points.forEach((p,i)=>{const v=mapper(p),d=Math.hypot(v[0]-q.x,v[1]-q.y);if(d<distance){best=i;distance=d;}});if(best<0||distance>16||manualIndices.includes(best)||manualIndices.length>=4)return;manualIndices.push(best);try{setPoints(contourLandmarks(currentContour(),manualIndices));}catch(e){setPoints([]);get('rcRefs').textContent=manualIndices.length+' ponto(s) marcado(s). '+e.message;}};
 get('rcPlan').onclick=()=>{clearGeometry();try{if(!S.dados||!S.fatiado||S.fatiado.texto.includes(SIM_MARK))throw Error('Abra um G-code original não experimental.');if(selectionPending||loadingOriginal||!independent&&(!checkpoint||!selectedReady||loadedSource!==S.fatiado))throw Error('Carregue o original do trabalho selecionado ou escolha arquivo independente.');source=S.dados;sourceFile=S.fatiado;contours=recoveryContours(source,Number(get('rcBase').value)-1);for(const [i,ct] of contours.entries()){const o=document.createElement('option');o.value=String(i);o.textContent='Contorno '+ct.id+' · '+fmt(ct.area,2)+' mm²';select.append(o);}select.disabled=get('rcAuto').disabled=get('rcManual').disabled=false;get('rcLast').max=String(source.zs.length);get('rcLayers').textContent=source.zs.length+' camadas disponíveis; informe a última confirmada.';suggest();}catch(e){get('rcOut').textContent=e.message;}};
 for(const id of ['rcBase','rcHeight','rcLast','rcTol','rcZTol','rcOrigin','rcOrient','rcFixed','rcComplete'])get(id).oninput=id==='rcBase'?clearGeometry:invalidate;
 get('rcAssess').onclick=()=>{invalidate();try{if(!source||source!==S.dados||sourceFile!==S.fatiado)throw Error('Arquivo alterado; leia novamente os contornos.');
  const read=id=>{const el=get(id);if(!el.value.trim()||!el.checkValidity())throw Error('Preencha valores válidos.');return Number(el.value);};
  const measured=landmarks.map(p=>['X','Y'].map(axis=>{const inp=measure.querySelector('[data-point="'+p.id+'"][data-axis="'+axis+'"]');if(!inp?.value.trim()||!Number.isFinite(Number(inp.value)))throw Error('Preencha coordenadas medidas de '+p.id+'.');return Number(inp.value);}));
  if(measured.some(p=>p.some((v,i)=>v<0||v>MESA[i]))||landmarks.some(p=>p.xy.some((v,i)=>v<0||v>MESA[i])))throw Error('Referência fora das dimensões atuais da mesa.');
  const alignment=assessRecoveryAlignment(landmarks.map(p=>p.xy),measured,{tolerance:read('rcTol')}),height=recoveryHeight(Array.from(source.zs),read('rcHeight'),read('rcLast'),MESA[2],{tolerance:read('rcZTol')});
  if(Number(get('rcBase').value)>height.camada_confirmada_operador)throw Error('A camada de referência não pode estar acima da parte já impressa.');
  const checks=Object.fromEntries(['rcOrigin','rcOrient','rcFixed','rcComplete'].map(id=>[id,get(id).checked]));
  plan={arquivo:sourceFile.nome,mesa:MESA.slice(),camada_referencia:Number(get('rcBase').value),contorno:currentContour().id,contornos_na_camada:contours.length,pontos:landmarks.map((p,i)=>({...p,medido:measured[i]})),alinhamento:alignment,altura:height,confirmacoes:checks,referencias_compativeis:alignment.alinhamento_nominal&&height.altura_compativel&&height.espaco_z_disponivel&&height.ha_camada_seguinte&&Object.values(checks).every(Boolean),trabalho_diario_id:checkpoint?.id??null,identidade_impressora:deviceIdentity,retomada_autorizada:false};
  get('rcOut').textContent=(plan.referencias_compativeis?'Referências compatíveis nas medições declaradas. Ainda não autoriza movimento.':'Revise os desvios, altura, orientação e confirmações.')+'\n'+JSON.stringify(plan,null,2);get('rcExport').disabled=false;get('rcSim').disabled=!plan.referencias_compativeis;
 }catch(e){get('rcOut').textContent=e.message;}};
 for(const id of ['rcSX','rcSY','rcSZ','rcHead0','rcHead1','rcHead2','rcHead3','rcHead4','rcHead5','rcObstacles'])get(id).oninput=clearSimulation;
 function showRecoveryStep(){const sim=plan?.simulacao?.aproximacao;if(!sim||!poseMarker||!poseMap)return;const index=Number(get('rcStep').value),p=recoveryVirtualPose(sim,index),[x,y]=poseMap(p.xyz);poseMarker.setAttribute('cx',x);poseMarker.setAttribute('cy',y);get('rcStepInfo').textContent='SIMULAÇÃO '+index+'/'+sim.incrementos_total+' · XYZ '+p.xyz.map(v=>fmt(v,3)).join(' / ')+' mm'+(p.final?' · parada acima da peça':'');get('rcStepPrev').disabled=index===0;get('rcStepNext').disabled=p.final;}
 get('rcStep').oninput=showRecoveryStep;get('rcStepPrev').onclick=()=>{get('rcStep').value=String(Math.max(0,Number(get('rcStep').value)-1));showRecoveryStep();};get('rcStepNext').onclick=()=>{get('rcStep').value=String(Math.min(Number(get('rcStep').max),Number(get('rcStep').value)+1));showRecoveryStep();};
 get('rcSim').onclick=async()=>{clearSimulation();const epoch=simulationEpoch,owner=plan;try{
  if(!plan?.referencias_compativeis||source!==S.dados||sourceFile!==S.fatiado||plan.mesa.join(',')!==MESA.join(','))throw Error('Reavalie o alinhamento.');
  const read=id=>{const e=get(id);if(!e.value.trim()||!e.checkValidity()||!Number.isFinite(Number(e.value)))throw Error('Informe parâmetros válidos da simulação.');return Number(e.value);};
  const ext=Array.from({length:6},(_,i)=>read('rcHead'+i)),start=['rcSX','rcSY','rcSZ'].map(read),obstacles=get('rcObstacles').value.split(/\r?\n/).filter(v=>v.trim()).map(v=>{const a=v.trim().split(/\s+/).map(Number);if(a.length!==6||a.some(x=>!Number.isFinite(x)))throw Error('Cada obstáculo precisa de seis valores numéricos.');return {min:a.slice(0,3),max:a.slice(3)};});
  const text=sourceFile.texto,digest=await recoveryDigest(text);if(closed||epoch!==simulationEpoch||owner!==plan||sourceFile!==S.fatiado||source!==S.dados||text!==sourceFile.texto||plan.mesa.join(',')!==MESA.join(','))return;
  const identity=recoveryIdentity(digest,checkpoint?.sha256??null);if(loadedSource===sourceFile&&loadedDigest&&digest!==loadedDigest)throw Error('O original carregado não corresponde ao hash verificado. Importe novamente.');
  plan.identidade_arquivo=identity;
  if(identity.correspondencia_diario==='divergente')throw Error('Arquivo divergente; carregue o original ou escolha arquivo independente.');
  const state=reconstructRecovery(text,plan.altura.z_nominal,MESA);
  const sim=previewRecoveryEnvelope(state,{start,mesa:MESA,height:plan.altura.altura_medida,head:{min:[-ext[0],-ext[2],-ext[4]],max:[ext[1],ext[3],ext[5]]},obstacles});
  plan.simulacao={reconstrucao:state,aproximacao:sim};get('rcCompare').disabled=!sim.triagem_nominal_sem_alertas;get('rcSimOut').textContent='SHA-256: '+digest+' · diário: '+identity.correspondencia_diario+'\n'+(sim.triagem_nominal_sem_alertas?'Trajeto virtual sem alertas das caixas declaradas; não autoriza movimento.':'Trajeto virtual com alertas.')+'\n'+JSON.stringify(plan.simulacao,null,2);
  const p=get('rcPath'),scale=Math.min(420/MESA[0],220/MESA[1]),map=([x,y])=>[30+x*scale,250-y*scale],add=(tag,attrs,label)=>{const n=document.createElementNS('http://www.w3.org/2000/svg',tag);for(const [k,v] of Object.entries(attrs))n.setAttribute(k,String(v));if(label)n.textContent=label;p.append(n);return n;};
  const [x,y]=map([0,MESA[1]]);add('rect',{x,y,width:MESA[0]*scale,height:MESA[1]*scale,fill:'#123041',stroke:'#74c6db'});
  const lo=sim.envoltoria_xy.min,hi=sim.envoltoria_xy.max,[bx,by]=map([lo[0],hi[1]]);add('rect',{x:bx,y:by,width:(hi[0]-lo[0])*scale,height:(hi[1]-lo[1])*scale,fill:'#c77d32',opacity:.45});
  for(const o of sim.obstaculos.slice(1)){const [x,y]=map([o.min[0],o.max[1]]);add('rect',{x,y,width:(o.max[0]-o.min[0])*scale,height:(o.max[1]-o.min[1])*scale,fill:'#e46363',opacity:.65});}
  add('polyline',{points:sim.pontos_simulados.map(v=>map(v).join(',')).join(' '),fill:'none',stroke:sim.triagem_nominal_sem_alertas?'#5deec9':'#ff6666','stroke-width':3});
  for(const [i,v] of sim.pontos_simulados.entries()){const [x,y]=map(v);add('circle',{cx:x,cy:y,r:4,fill:'#ffdf85'});add('text',{x:x+6,y:y-6,fill:'#fff','font-size':11},(i+1)+' / Z '+fmt(v[2],2));}
  if(sim.triagem_nominal_sem_alertas){poseMap=map;poseMarker=add('circle',{cx:0,cy:0,r:7,fill:'none',stroke:'#a4fffc','stroke-width':2});get('rcStep').max=String(sim.incrementos_total);get('rcStep').disabled=false;showRecoveryStep();}
 }catch(e){if(!closed&&epoch===simulationEpoch)get('rcSimOut').textContent=e.message;}};
 get('rcInterrupt').oninput=()=>{if(plan?.simulacao)delete plan.simulacao.continuacao;get('rcCompareOut').textContent='';};
 get('rcCompare').onclick=async()=>{const owner=plan,epoch=simulationEpoch,file=sourceFile;try{if(!owner?.simulacao?.aproximacao?.triagem_nominal_sem_alertas||file!==S.fatiado||source!==S.dados||owner.mesa.join(',')!==MESA.join(','))throw Error('Reavalie a aproximação.');delete owner.simulacao.continuacao;const input=get('rcInterrupt'),value=input.value;if(!input.checkValidity())throw Error('Limite de interrupção inválido.');const text=file.texto,digest=await recoveryDigest(text);if(closed||owner!==plan||epoch!==simulationEpoch||file!==S.fatiado||source!==S.dados||text!==file.texto||value!==input.value||owner.mesa.join(',')!==MESA.join(','))return;if(digest!==owner.identidade_arquivo?.sha256)throw Error('Arquivo alterado; reconstrua a simulação.');const q=compareRecoveryContinuation(text,owner.altura.z_nominal,MESA,{interruptAfter:value===''?null:Number(value)});owner.simulacao.continuacao=q;get('rcCompareOut').textContent=(q.comparacao_completa?'Trajetória nominal comparada. Não autoriza retomada.':q.interrupcao_virtual?'Interrupção virtual registrada; posição física desconhecida.':'Comparação incompleta ou divergente.')+'\n'+JSON.stringify(q,null,2);}catch(e){if(!closed&&owner===plan&&epoch===simulationEpoch)get('rcCompareOut').textContent=e.message;}};
 get('rcExport').onclick=async()=>{if(!plan||source!==S.dados||sourceFile!==S.fatiado||plan.mesa.join(',')!==MESA.join(','))return;const owner=plan,epoch=simulationEpoch,file=sourceFile,text=file.texto;try{const digest=await recoveryDigest(text);if(closed||epoch!==simulationEpoch||owner!==plan||file!==S.fatiado||source!==S.dados||text!==file.texto||plan.mesa.join(',')!==MESA.join(','))return;if(loadedSource===file&&loadedDigest&&digest!==loadedDigest)throw Error('O hash do original mudou; importe novamente.');if(plan.simulacao&&plan.identidade_arquivo?.sha256!==digest)throw Error('Arquivo alterado desde a simulação; reconstrua o plano.');plan.identidade_arquivo=recoveryIdentity(digest,checkpoint?.sha256??null);if(plan.identidade_arquivo.correspondencia_diario==='divergente')throw Error('Arquivo divergente do registro selecionado.');const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(plan,null,2)],{type:'application/json'}));a.href=url;a.download='mesa3d-plano-recuperacao.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}catch(e){if(!closed&&epoch===simulationEpoch)get('rcOut').textContent=e.message;}};
 get('rcLabCase').onchange=()=>{labEpoch++;get('rcLabOut').textContent='';};
 if(window.MESA_PREVIEW){get('rcLabRun').disabled=true;get('rcLabOut').textContent='Laboratório disponível no servidor local.';}
 get('rcLabRun').onclick=async()=>{if(window.MESA_PREVIEW||get('rcLabRun').disabled)return;const epoch=++labEpoch;get('rcLabRun').disabled=true;get('rcLabOut').textContent='Executando cenário isolado…';try{const q=await api('/api/recuperacao/laboratorio',{cenario:get('rcLabCase').value,mesa:MESA.slice()});if(closed||epoch!==labEpoch)return;get('rcLabOut').textContent=(typeof q.teste_aprovado==='boolean'?(q.teste_aprovado?'Teste do planejador aprovado — sem autorização física.':'Teste do planejador apresentou falha.'):q.avaliacao_virtual_sem_alertas?'Cenário nominal: verificações virtuais compatíveis.':'Cenário: recuperação bloqueada.')+'\n'+JSON.stringify(q,null,2);}catch(e){if(!closed&&epoch===labEpoch)get('rcLabOut').textContent=e.message;}finally{if(!closed)get('rcLabRun').disabled=false;}};
 const jobStatus={sending:'Envio em andamento ou sem fechamento',interrupted:'Envio interrompido',sent:'Envio integralmente confirmado'};
 function clearSelection(){selectionEpoch++;checkpoint=deviceIdentity=loadedDigest=loadedSource=null;selectedReady=false;loadingOriginal=false;selectionPending=false;independent=false;clearGeometry();resetMeasurements();get('rcLoad').disabled=get('rcVerify').disabled=get('rcBackupOne').disabled=get('rcOriginalFile').disabled=true;get('rcCheckpoint').textContent=get('rcDeviceIdentity').textContent=get('rcIntegrity').textContent='';}
 async function selectJob(id){clearSelection();const epoch=selectionEpoch;if(!id)return;selectionPending=true;get('rcCheckpoint').textContent='Consultando trabalho…';try{const result=await api('/api/recuperacao/detalhe',{id});if(closed||epoch!==selectionEpoch)return;checkpoint=result.checkpoint;deviceIdentity=result.identidade_impressora??null;if(!checkpoint||checkpoint.id!==id)throw Error('Registro não corresponde à seleção.');get('rcCheckpoint').textContent=checkpoint.nome+' · '+checkpoint.confirmadas+'/'+checkpoint.total+' comandos confirmados · '+(jobStatus[checkpoint.estado]||checkpoint.estado)+' · '+new Date(checkpoint.criado*1000).toLocaleString('pt-BR')+'; posição física desconhecida.';get('rcDeviceIdentity').textContent='Impressora registrada: '+(checkpoint.impressora?.modelo||checkpoint.impressora?.porta||'desconhecida')+' · evidência USB: '+(deviceIdentity?.estado||'insuficiente')+' · não confirma identidade física.';get('rcLoad').disabled=get('rcVerify').disabled=false;get('rcBackupOne').disabled=get('rcOriginalFile').disabled=archiveBusy;}catch(e){if(!closed&&epoch===selectionEpoch){checkpoint=null;get('rcCheckpoint').textContent=e.message;}}finally{if(!closed&&epoch===selectionEpoch)selectionPending=false;}}
 async function historyPage(cursor,mode){if(closed||historyBusy)return;historyBusy=true;const epoch=++historyEpoch;get('rcFind').disabled=get('rcPagePrev').disabled=get('rcPageNext').disabled=true;try{const result=await api('/api/recuperacao/historico',{...historyFilter,limit:20,cursor});if(closed||epoch!==historyEpoch)return;if(mode==='next')backCursors.push(historyCursor);if(mode==='prev')backCursors.pop();historyCursor=cursor;nextCursor=result.proximo;const jobs=get('rcJobs');jobs.replaceChildren();for(const job of result.trabalhos){const o=document.createElement('option');o.value=job.id;o.textContent=job.nome+' · '+(jobStatus[job.estado]||job.estado)+' · '+new Date(job.criado*1000).toLocaleString('pt-BR');jobs.append(o);}jobs.selectedIndex=-1;get('rcHistoryInfo').textContent=result.trabalhos.length+' trabalho(s) nesta página. Selecione explicitamente um registro; a seleção atual permanece até ser alterada.';}catch(e){if(!closed&&epoch===historyEpoch)get('rcHistoryInfo').textContent=e.message;}finally{historyBusy=false;if(!closed){get('rcFind').disabled=false;get('rcPagePrev').disabled=!backCursors.length;get('rcPageNext').disabled=!nextCursor;}}}
 get('rcJobs').onchange=()=>selectJob(get('rcJobs').value);
 get('rcFind').onclick=()=>{if(historyBusy)return;historyFilter={query:get('rcSearch').value,status:get('rcStatus').value};historyCursor=nextCursor=null;backCursors=[];historyPage(null,'first');};
 get('rcPageNext').onclick=()=>{if(nextCursor)historyPage(nextCursor,'next');};get('rcPagePrev').onclick=()=>{if(backCursors.length)historyPage(backCursors.at(-1),'prev');};
 get('rcIndependent').onclick=()=>{clearSelection();independent=true;get('rcJobs').selectedIndex=-1;get('rcCheckpoint').textContent='Modo independente: use o arquivo aberto no projeto; nenhum vínculo com o diário.';};
 get('rcVerify').onclick=async()=>{if(!checkpoint||get('rcVerify').disabled)return;const epoch=selectionEpoch,id=checkpoint.id;get('rcVerify').disabled=true;get('rcIntegrity').textContent='Verificando…';try{const q=await api('/api/recuperacao/verificar',{id});if(closed||epoch!==selectionEpoch)return;get('rcIntegrity').textContent=q.integridade_original&&q.sha256===checkpoint.sha256?'Original íntegro (SHA-256) · '+fmt(q.bytes_utf8/1048576,3)+' MiB. Metadados '+(q.metadados_validos?'legíveis':'inválidos')+'.':'Divergência de integridade.';}catch(e){if(!closed&&epoch===selectionEpoch)get('rcIntegrity').textContent=e.message;}finally{if(!closed&&epoch===selectionEpoch)get('rcVerify').disabled=false;}};
 function saveRecoveryFile(text,name,type){const blob=new Blob([text],{type}),url=URL.createObjectURL(blob),a=document.createElement('a');a.href=url;a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);}
 function backupButtons(){const disabled=archiveBusy||window.MESA_PREVIEW;get('rcBackupAll').disabled=get('rcImport').disabled=disabled;get('rcBackupOne').disabled=get('rcOriginalFile').disabled=disabled||!checkpoint;}
 async function archiveTask(fn){if(archiveBusy||closed||window.MESA_PREVIEW)return;archiveBusy=true;backupButtons();try{await fn();}catch(e){if(!closed)get('rcBackupInfo').textContent=e.message;}finally{archiveBusy=false;if(!closed)backupButtons();}}
 async function exportHistory(single){const id=single?checkpoint?.id:null;if(single&&!id)return;const epoch=selectionEpoch;await archiveTask(async()=>{get('rcBackupInfo').textContent='Preparando cópia consistente…';const q=await api('/api/recuperacao/exportar',id?{id}:{});if(closed||single&&epoch!==selectionEpoch)return;saveRecoveryFile(JSON.stringify(q),id?'mesa3d-trabalho-'+id+'.json':'mesa3d-historico-'+new Date().toISOString().slice(0,10)+'.json','application/json');get('rcBackupInfo').textContent=q.jobs.length+' trabalho(s) no pacote preparado para download. Preserve-o em local seguro.';});}
 get('rcBackupAll').onclick=()=>exportHistory(false);get('rcBackupOne').onclick=()=>exportHistory(true);
 get('rcOriginalFile').onclick=()=>{if(!checkpoint)return;const id=checkpoint.id,epoch=selectionEpoch,hash=checkpoint.sha256;archiveTask(async()=>{const q=await api('/api/recuperacao/original',{id});if(closed||epoch!==selectionEpoch)return;if(q.sha256!==hash)throw Error('Hash divergente do registro selecionado.');saveRecoveryFile(q.gcode,'mesa3d-original-'+id+'.gcode','text/plain;charset=utf-8');get('rcBackupInfo').textContent='Original verificado preparado para download.';});};
 get('rcImport').onclick=()=>{get('rcImportFile').value='';get('rcImportFile').click();};
 get('rcImportFile').onchange=()=>{const file=get('rcImportFile').files?.[0];if(!file)return;archiveTask(async()=>{if(file.size>34*1048576)throw Error('Arquivo excede o limite de importação.');const archive=JSON.parse(await file.text());if(closed)return;if(archive?.format!=='mesa3d-recovery-v1'||!Array.isArray(archive.jobs)||archive.jobs.length>500)throw Error('Formato de pacote inválido.');if(!confirm('Importar '+archive.jobs.length+' trabalho(s)? Registros existentes não serão sobrescritos. Nenhuma impressão será iniciada.'))return;const q=await api('/api/recuperacao/importar',{archive});if(closed)return;get('rcBackupInfo').textContent=q.importados+' importado(s), '+q.identicos+' idêntico(s), nenhum sobrescrito. Atualize a busca se necessário.';if(!historyBusy)get('rcFind').click();const storage=await api('/api/recuperacao/armazenamento');if(!closed)get('rcStorage').textContent=storage.trabalhos+' trabalhos · '+fmt(storage.bytes_total/1048576,2)+' MiB em arquivos SQLite · sem exclusão automática.';});};
 get('rcLoad').onclick=async()=>{if(!checkpoint||loadingOriginal)return;const epoch=selectionEpoch,id=checkpoint.id;clearGeometry();resetMeasurements();selectedReady=false;loadingOriginal=true;get('rcLoad').disabled=true;try{const q=await api('/api/recuperacao/original',{id});if(closed||epoch!==selectionEpoch)return;if(q.sha256!==checkpoint.sha256)throw Error('Hash do registro alterado; selecione novamente.');if(!abrirGcode(q.gcode,q.nome))throw Error('Arquivo não carregado.');loadedDigest=q.sha256;loadedSource=S.fatiado;selectedReady=true;get('rcIntegrity').textContent='Original selecionado verificado e carregado.';}catch(e){if(!closed&&epoch===selectionEpoch)get('rcIntegrity').textContent=e.message;}finally{if(!closed&&epoch===selectionEpoch){loadingOriginal=false;get('rcLoad').disabled=false;}}};
 if(window.MESA_PREVIEW){independent=true;for(const id of ['rcBackupAll','rcImport','rcFind','rcJobs','rcStatus','rcSearch'])get(id).disabled=true;get('rcHistoryInfo').textContent='Histórico disponível no servidor local. Avalie um arquivo independente.';}else{
  get('rcCheckpoint').textContent='Selecione um trabalho ou avalie um arquivo independente.';
  historyPage(null,'first');api('/api/recuperacao/armazenamento').then(q=>{if(!closed)get('rcStorage').textContent=q.trabalhos+' trabalhos · '+fmt(q.bytes_total/1048576,2)+' MiB em arquivos SQLite · sem exclusão automática.';}).catch(e=>{if(!closed)get('rcStorage').textContent='Armazenamento: '+e.message;});
 }

}

// ---------------------------------------------------------------- nivelar a mesa (BLU-3 tem nivelamento manual)
async function confirmarCompatibilidadeUSB(texto, mesa, detalhes=false) {
  const p=await api('/api/gcode/preflight',{gcode:texto,mesa});
  if(!p.aprovado_estatico)throw Error((p.alertas||[]).map(x=>x.erro).join(' | ')||'Pré-checagem reprovada.');
  const c=p.compatibilidade_usb;
  const result=token=>detalhes?{token,originalSha:c?.sha256_origem||p.sha256,normalizedSha:c?.sha256_normalizado||p.sha256,nozzle:p.pico_bico,bed:p.pico_mesa}:token;
  if(!c?.total_suprimidos)return result(null);
  const summary='M115 PROGRESS:0. '+c.total_suprimidos+' comandos M73 opcionais serão suprimidos; todos os outros bytes, depósitos e alvos térmicos foram preservados.\nSHA original: '+c.sha256_origem+'\nSHA normalizado: '+c.sha256_normalizado;
  if(!confirm(summary+'\nConfirma esta normalização da telemetria?'))throw Error('Envio não confirmado.');
  return result(c.confirmacao_sha256);
}

function nivelar() {
  return openBedCalibration({janela,api,mesa:MESA.slice(),preview:!!window.MESA_PREVIEW,openConnection:painelImpressora,
    legacyExport:async()=>{
      const r=await api('/api/nivelamento',{mesa:MESA,temp_bico:S.aj.temp_bico_primeira||S.aj.temp_bico,temp_mesa:S.aj.temp_mesa});
      const a=document.createElement('a');const url=URL.createObjectURL(new Blob([r.texto_gcode],{type:'text/plain'}));
      a.href=url;a.download='nivelamento_BLU3.gcode';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
      S.nivelArquivo=r.gcode;
      return 'Arquivo legado gerado para revisão: '+r.gcode+'. Nenhuma execução automática.';
    }});
}

// Biblioteca universal: geometrias STL reais distribuídas junto do site e do instalador.
let modeloTeste='labirinto',catalogoTeste=null;
async function abrirTestesUniversais(){
 try{
  if(!catalogoTeste){const r=await fetch('testes-universais/catalogo.json');if(!r.ok)throw Error('Biblioteca não encontrada.');catalogoTeste=await r.json();}
  let timer=null,gallery=null;
  const c=janela('Testes universais da impressora',`<p>Escolha pela prévia 3D: clique em uma peça para adicioná-la à mesa ou na moldura para configurar seu teste. Rolamento e pirâmide são protótipos móveis, não homologados.</p><div id="testGallery"></div><label>Modelo para preparar o teste, sem adicionar <select id="testModel"></select></label><p id="testDesc"></p><div class="botoes"><button class="principal" id="testLoad">Adicionar à mesa</button><button id="testSlice">Fatiar bancada</button><button id="testMazeGcode">Preparar G-code dedicado do labirinto (PLA)</button><button id="testPrusa">Fatiar com PrusaSlicer integrado</button><p id="testPrusaStatus" class="nota"></p><button id="testImport">Importar G-code revisado</button><button id="testAudit">Pré-checar G-code atual</button><button id="testUSB">Conectar USB</button></div><p id="testGcode"></p><div class="botoes"><button id="testStart" class="principal">Iniciar teste de impressão</button><button id="testPause">Pausar envio</button><button id="testResume">Continuar envio</button></div><p id="testState" class="nota"></p><label>Problema observado <select id="testSym"></select></label><label>Observação opcional <textarea id="testNote" maxlength="2000" rows="2" placeholder="Ex.: começou a falhar na primeira camada"></textarea></label><button id="testAnalyze">Analisar arquivo e impressora</button><button id="testReport" disabled>Exportar relatório</button><pre id="testOut" style="white-space:pre-wrap;overflow-wrap:anywhere"></pre><p class="nota">A pausa USB interrompe o envio após confirmação do comando atual; a máquina pode executar movimentos já enfileirados. Se houver colisão ou risco, use o controle físico da impressora. Não há retomada automática nem gravação de firmware.</p>`,()=>{clearInterval(timer);gallery?.dispose();});
  let report=null,busy=false;const sel=c.querySelector('#testModel'),sym=c.querySelector('#testSym'),out=c.querySelector('#testOut');
  for(const p of catalogoTeste){const o=document.createElement('option');o.value=p.id;o.textContent=p.nome;sel.append(o);}sel.value=modeloTeste;
  const current=()=>catalogoTeste.find(p=>p.id===sel.value);
  const updateModel=()=>{modeloTeste=sel.value;const p=current();c.querySelector('#testDesc').textContent=p.dimensoes+' · '+p.objetivo;gallery?.select(p.id);const isFrame=p.acao==='configurar-moldura';c.querySelector('#testLoad').textContent=isFrame?'Configurar teste':'Adicionar à mesa';if(isFrame)c.querySelector('#testStart').disabled=true;};sel.onchange=updateModel;updateModel();
  const safe=fn=>async()=>{if(busy)return;busy=true;try{await fn();}catch(e){out.textContent=e.message;aviso(e.message,true);}finally{busy=false;}};
  const loadSelected=safe(async()=>{const p=current();if(p.acao==='configurar-moldura'){if(typeof window.MesaFirstLayerOpen!=='function')throw Error('Configuração da moldura indisponível; repare a instalação.');fecharJanela();window.MesaFirstLayerOpen();return;}const r=await fetch('testes-universais/'+p.arquivo);if(!r.ok)throw Error('STL indisponível');const g=MA.lerSTL(await r.arrayBuffer());guardar();if(S.aba!=='preparar')trocarAba('preparar');const m=adicionarObjeto(g,p.nome).m;posicionarNovo(m);mudouCena();selecionar(m);fecharJanela();enquadrar();aviso('Modelo de teste adicionado.');});
  c.querySelector('#testLoad').onclick=loadSelected;
  gallery=mountTestGallery(c.querySelector('#testGallery'),catalogoTeste,p=>{if(busy)return;sel.value=p.id;updateModel();loadSelected();});gallery.select(sel.value);c.scrollTop=0;
  c.querySelector('#testMazeGcode').onclick=safe(async()=>{if(sel.value!=='labirinto')throw Error('Escolha a placa labirinto.');if(window.MESA_PREVIEW)throw Error('Instale o programa local.');if(!confirm('Gerar candidato para PLA, Marlin cartesiano, bico 0,4 mm e filamento 1,75 mm? Revise a máquina e o material antes do envio.'))return;const r=await api('/api/teste/labirinto-gcode',{ajustes:{...S.aj,mesa:MESA}});S.apenasGcode=true;mostrarGcode(r.texto_gcode,{nome:'Placa labirinto — candidato PLA',arquivo:r.gcode,resumo:r.resumo});trocarAba('visualizar');out.textContent=r.avisos.join(' ')+'\n'+JSON.stringify(r.preflight,null,2);await refresh();});
  c.querySelector('#testPrusa').onclick=safe(async()=>{const r=await api('/api/prusa/status');if(!r.disponivel)throw Error('Repare a instalação Mesa3D: motor PrusaSlicer incorporado indisponível.');$('#motorFatiar').value='prusa';$('#motorFatiar').dispatchEvent(new Event('change'));fecharJanela();await fatiar();await abrirTestesUniversais();});
  if(!window.MESA_PREVIEW)api('/api/prusa/status').then(r=>{c.querySelector('#testPrusaStatus').textContent=r.disponivel?'Motor PrusaSlicer incorporado pronto.':'Motor PrusaSlicer incorporado indisponível; repare o Mesa3D.';}).catch(()=>{});
  c.querySelector('#testSlice').onclick=safe(async()=>{fecharJanela();await fatiar();await abrirTestesUniversais();});
  c.querySelector('#testAudit').onclick=safe(async()=>{if(!S.fatiado?.texto)throw Error('Prepare ou importe um G-code.');const r=await api('/api/gcode/preflight',{gcode:S.fatiado.texto,mesa:MESA});out.textContent=(r.aprovado_estatico?'Pré-checagem estática OK':'Atenção: '+r.total_alertas+' alerta(s)')+'\n'+JSON.stringify(r,null,2);});
  c.querySelector('#testImport').onclick=()=>{const inp=document.createElement('input');inp.type='file';inp.accept='.gcode,.gco,.g';inp.onchange=safe(async()=>{if(!inp.files[0])return;if(!abrirGcode(await inp.files[0].text(),inp.files[0].name))throw Error('Arquivo não importado.');await refresh();});inp.click();};
  c.querySelector('#testUSB').onclick=()=>{fecharJanela();painelImpressora();};
  const local=!window.MESA_PREVIEW;
  let state={};
  async function refresh(){
   c.querySelector('#testGcode').textContent=S.fatiado?('Arquivo atual: '+(S.fatiado.nome||'G-code')+(S.fatiado.texto.includes(SIM_MARK)?' — experimental, envio bloqueado.':' — precisa de revisão.')):'Nenhum G-code preparado.';
   if(!local){c.querySelector('#testState').textContent='Modo web: somente biblioteca e preparação. Instale para analisar a impressora.';return;}
   state=await api('/api/situacao');c.querySelector('#testState').textContent=`${state.conectado?'Conectada: '+(state.info?.porta||''):'Sem conexão USB'} · ${state.arquivo||'Sem trabalho'} · ${state.linha||0}/${state.total||0} linhas · ${state.pausa_confirmada?'envio pausado':state.pausado?'pausa solicitada':state.imprimindo?'enviando':'ociosa'} · bico ${state.bico||'—'} · mesa ${state.cama||'—'}${state.erro_envio?' · '+state.erro_envio:''}${state.checkpoint_confirmadas!=null?' · diário '+state.checkpoint_confirmadas+'/'+(state.total||0):''}${state.erro_diario?' · '+state.erro_diario:''}`;
   c.querySelector('#testStart').disabled=current()?.acao==='configurar-moldura'||!state.conectado||state.imprimindo||!S.fatiado||S.fatiado.texto.includes(SIM_MARK);
   c.querySelector('#testPause').disabled=!state.imprimindo||state.pausado||!state.teste_guiado;
   c.querySelector('#testResume').disabled=!state.imprimindo||!state.pausa_confirmada||!state.teste_guiado;
   c.querySelector('#testAnalyze').disabled=!state.teste_guiado||(state.imprimindo&&!state.pausa_confirmada);
  }
  if(local){const list=await api('/api/teste/sintomas');for(const x of list){const o=document.createElement('option');o.value=x.id;o.textContent=x.nome;sym.append(o);}}
  else for(const id of ['testStart','testPause','testResume','testAnalyze','testUSB','testSlice','testMazeGcode','testPrusa','testAudit'])c.querySelector('#'+id).disabled=true;
  c.querySelector('#testStart').onclick=safe(async()=>{if(current()?.acao==='configurar-moldura')throw Error('Configure a moldura pelo cartão e exporte o arquivo revisado.');if(!S.fatiado||!confirm('Confirma que o G-code corresponde ao modelo selecionado, foi revisado para esta impressora/material, e a mesa está limpa e livre?'))return;const texto=S.fatiado.texto,mesa=MESA.slice();const compatibilidade_usb_sha256=await confirmarCompatibilidadeUSB(texto,mesa);if(S.fatiado?.texto!==texto||MESA.join(',')!==mesa.join(','))throw Error('Arquivo ou mesa alterados após pré-checagem.');await api('/api/teste/iniciar',{modelo:sel.value,gcode:texto,compatibilidade_usb_sha256,perfil:{altura_camada:Number(S.aj.altura_camada)},mesa,perfil_cartesiano_confirmado:confirm('Confirma Marlin cartesiano, dimensões reais '+MESA.join(' × ')+' mm e origem correspondente ao perfil?'),confirmado:true});await refresh();});
  c.querySelector('#testPause').onclick=safe(async()=>{await api('/api/pausar',{sim:true});await refresh();});
  c.querySelector('#testResume').onclick=safe(async()=>{if(!confirm('Confirma que a impressora e a peça estão em condições seguras para continuar?'))return;await api('/api/pausar',{sim:false});await refresh();});
  c.querySelector('#testAnalyze').onclick=safe(async()=>{report=await api('/api/teste/diagnosticar',{sintoma:sym.value,observacao:c.querySelector('#testNote').value});const m=report.trecho_enviado||{};const metrics=m.distancia_deposicao_xy_mm==null?'':'\n\nTrecho enviado (nominal, não medido):\nPercurso XY com E positivo: '+fmt(m.distancia_deposicao_xy_mm)+' mm\nPercurso sem deposição XY: '+fmt(m.distancia_sem_deposicao_mm)+' mm\nRetração comandada: '+fmt(m.retracao_comandada_mm)+' mm\nE positivo em XY descontada retração: '+fmt(m.extrusao_xy_descontada_retracao_mm)+' mm';out.textContent=report.sintoma+'\n'+report.achados.map(a=>a.origem+': '+a.descricao).join('\n\n')+metrics+'\n\n'+report.aviso;c.querySelector('#testReport').disabled=false;});
  c.querySelector('#testReport').onclick=()=>{if(!report)return;const url=URL.createObjectURL(new Blob([JSON.stringify(report,null,2)],{type:'application/json'}));const a=document.createElement('a');a.href=url;a.download='mesa3d-diagnostico-teste.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);};
  await refresh();if(local&& !$('#modal').hidden)timer=setInterval(()=>refresh().catch(e=>{c.querySelector('#testState')?.replaceChildren(document.createTextNode('Falha de comunicação: '+e.message));}),1500);
 }catch(e){aviso(e.message,true);}
}
$('#btUniversal').onclick=abrirTestesUniversais;
// ---------------------------------------------------------------- impressora pela USB
// Initial + recurring passive inventory, including a printer already plugged in.
mountDetection({root:$('#detectorImpressora'),request:requestInventory,openPanel:painelImpressora,preview:!!window.MESA_PREVIEW,onInventory:r=>{extrasInventory=r;atualizarFerramentasExtras();}});
let vigiaImp = null;
async function painelImpressora(preferredPort = '') {
  let closed=false,scanBusy=false,actionBusy=false,printBusy=false,state={},stateFresh=false,flowTested=false,monitor=null,pollEpoch=0,inventory=null,profileReady=false,materialReady=false,ownershipReady=false,profileResult={ok:false},savedReceipt=savedJSON(PROFILE_RECEIPT_KEY,null);
  const c = janela('Enviar para a impressora · USB', `${monitorMarkup()}<div id="ipOwnerBox" class="ipOwner"><strong id="ipOwnerState" role="status">Verificando controlador USB…</strong><button id="ipOwnerReview" type="button">Selecionar USB direto</button><small>É preciso confirmar o único controlador após reiniciar. Isso não conecta nem aquece a impressora.</small></div><details id="ipTools" class="ipTools"><summary>Ferramentas e informações avançadas</summary><div class="botoes"><button id="ipProcurar" title="Consulta somente a porta selecionada após autorização">Identificar firmware da porta</button><select id="ipPorta"></select><select id="ipBaud"><option value="">Selecione velocidade</option><option>115200</option><option>250000</option></select><button class="principal" id="ipConectar">Conectar</button><button id="ipDesconectar">Desconectar</button></div>
    <p id="ipEstado" class="nota">—</p><progress id="ipScanProgress" aria-label="Progresso da comunicação" hidden></progress><p id="ipScanPhase" role="status" aria-live="polite"></p><h4>Primeira conexão — assistente guiado</h4><p id="ipDetected" role="status"></p><p>1. Ligue a impressora, conecte o USB e selecione a porta detectada. A porta COM é uma evidência, não identificação do firmware. Se necessário, autorize a identificação somente da porta escolhida; abrir COM pode reiniciar a placa. A conexão não é automática: confirme o equipamento correto e o perfil.</p><p id="ipDims"></p><label><input type="checkbox" id="ipProfile"> Confirmei dimensões físicas, origem e modelo Marlin cartesiano.</label><p>2. Identifique firmware, posição e temperatura. Com mesa vazia, faça homing pelo painel da máquina e eleve o bico pelo painel até pelo menos 5 mm.</p><button id="ipIdentify">Consultar firmware e sensores</button> <button id="ipQualify">Qualificar firmware · modo leitura</button> <button id="ipPostFlash">Perfil pós-flash · medir área e centro</button><label><input type="checkbox" id="ipHomed"> Homing concluído, bico elevado, área livre.</label><div class="botoes"><button data-axis="X">Testar X (2 mm)</button><button data-axis="Y">Testar Y (2 mm)</button><button data-axis="Z">Elevar Z (2 mm)</button></div><p>3. Verifique o movimento. Pré-aqueça pelo painel da impressora conforme o filamento, mantenha o bico livre e o material inserido.</p><label><input type="checkbox" id="ipFree"> Bico livre, filamento inserido e temperatura adequada.</label><button id="ipExtrude">Testar 2 mm de alimentação</button><p>O filamento saiu?</p><button id="ipFlowYes">Sim</button> <button id="ipFlowNo">Não</button><p id="ipGuide" class="nota" role="status"></p><button id="ipTests">Abrir testes iniciais</button> <button id="ipCalibrarMesa">Calibrar mesa · 4 cantos</button> <button id="ipRecovery">Avaliar recuperação de impressão</button>
    <div class="botoes"><input id="ipCmd" placeholder="comando G-code (ex.: M105)" style="flex:1"><button id="ipEnviarCmd">Enviar</button></div>
    <div class="log" id="ipLog"></div>
    <p class="nota">Só faz algo quando você clica. Para imprimir pelo cartão SD use o botão “Cartão SD” ao lado de Exportar.</p></details>`, () => { closed=true;++pollEpoch;monitor?.dispose();clearInterval(vigiaImp); vigiaImp = null; });
  const el=id=>c.querySelector('#'+id),profile=el('ipProfile');
  monitor=mountPrintMonitor({root:c,api,canStart:()=>!!S.fatiado?.texto&&!S.fatiado.texto.includes(SIM_MARK)&&profileReady&&materialReady&&(ownershipReady||state.info?.porta==='VIRTUAL')});
  function refreshProfile(){
    profileResult=usbProfileIdentity(state,inventory,selectedPrinterProfile(),MESA);
    const checked=profileReceiptStatus(profileResult,savedReceipt),samePort=profileResult.virtual||(el('ipPorta').value===state.info?.porta&&Number(el('ipBaud').value)===state.info?.baud);profileReady=stateFresh&&checked.ok&&samePort;
    if(stateFresh&&state.conectado){if(samePort)profile.checked=profileReady;el('ipProfileStatus').textContent=samePort?checked.reason:'Porta/velocidade selecionada difere da conexão ativa. Conecte explicitamente a porta escolhida ou volte à conexão atual.';}
    else{const suggested=suggestedSavedPort(savedReceipt,inventory,selectedPrinterProfile(),MESA);el('ipProfileStatus').textContent=suggested?'Porta sugerida do último perfil. Confirme o perfil cartesiano e conecte explicitamente para validar a nova sessão.':checked.reason;}
    el('ipProfileStatus').dataset.ok=String(profileReady);
    const material=selectedMaterialProfile(),file=S.fatiado;
    const review=file?materialReview(file.thermal||thermalSummary(file.texto),material,expectedThermal(),el('ipLoadedMaterial').value):{ok:false,reason:'Prepare ou abra um G-code.'};
    materialReady=!!file&&review.ok&&el('ipConfirmMaterial').checked;
    el('ipMaterialInfo').textContent=file?'Perfil: '+(material||'—')+' · '+thermalLabel(file):'Nenhum arquivo novo preparado.';
    el('ipMaterialStatus').textContent=review.reason;el('ipMaterialStatus').dataset.ok=String(review.ok);
  }
  function saveConfirmedProfile(result){if(!result.ok||result.virtual)return;const receipt=makeProfileReceipt(result.identity);if(writeStorage(PROFILE_RECEIPT_KEY,JSON.stringify(receipt)))savedReceipt=receipt;else{savedReceipt=receipt;aviso('Confirmação nesta sessão; não foi possível persistir.',true);}}
  el('ipProfileStatus').before(el('ipOwnerBox'));c.scrollTop=0;
  el('ipOwnerReview').onclick=()=>{fecharJanela();$('#btUsbNative').click();};
  const materialLink=document.createElement('button');materialLink.type='button';materialLink.id='ipChangeMaterial';materialLink.textContent='Abrir configurações de filamento';materialLink.onclick=()=>{fecharJanela();trocarAba('cfg-filamento');};el('ipMaterialStatus').after(materialLink);
  el('ipReviewProfile').onclick=()=>{el('ipTools').open=true;profile.focus();};
  profile.onchange=()=>{if(profile.checked&&stateFresh&&state.conectado&&el('ipPorta').value===state.info?.porta&&Number(el('ipBaud').value)===state.info?.baud){const q=usbProfileIdentity(state,inventory,selectedPrinterProfile(),MESA);if(q.ok)saveConfirmedProfile(q);else aviso(q.reason,true);}else if(!profile.checked){savedReceipt=null;writeStorage(PROFILE_RECEIPT_KEY,'null');}refreshProfile();monitor.update(state,stateFresh,printBusy);};
  el('ipLoadedMaterial').onchange=()=>{el('ipConfirmMaterial').checked=false;refreshProfile();monitor.update(state,stateFresh,printBusy);};el('ipConfirmMaterial').onchange=()=>{refreshProfile();monitor.update(state,stateFresh,printBusy);};
  const syncTools=()=>{const locked=!stateFresh||!!state.imprimindo||scanBusy||actionBusy||printBusy;const unsafe=!!state.erro_stream_serial||state.stream_sincronizado===false||['erro','parada_nao_confirmada','emergencia_solicitada','cancelamento_solicitado'].includes(state.fase_usb)||(!state.imprimindo&&(!Number.isInteger(state.total)||!Number.isInteger(state.linha)||state.linha<0||state.total<0||state.linha>state.total||(state.total>0&&state.linha!==state.total&&state.fase_usb!=='cancelado')||state.fase_usb==='cancelado'&&state.cancelamento_termico?.confirmado!==true));for(const id of ['ipProcurar','ipPorta','ipBaud','ipConectar','ipDesconectar','ipProfile','ipIdentify','ipQualify','ipRecovery'])el(id).disabled=locked;for(const id of ['ipHomed','ipFree','ipPostFlash','ipExtrude','ipFlowYes','ipFlowNo','ipTests','ipCalibrarMesa','ipCmd','ipEnviarCmd'])el(id).disabled=locked||unsafe;c.querySelectorAll('[data-axis]').forEach(b=>b.disabled=locked||unsafe);el('ipProcurar').disabled=locked||!ownershipReady;el('ipConectar').disabled=locked||(!ownershipReady&&el('ipPorta').value!=='VIRTUAL');el('ipOwnerBox').hidden=ownershipReady;el('ipOwnerReview').hidden=ownershipReady;el('ipOwnerReview').disabled=locked||!!state.conectado;el('ipChangeMaterial').disabled=!!state.imprimindo||printBusy;el('ipLoadedMaterial').disabled=!!state.imprimindo||printBusy;el('ipConfirmMaterial').disabled=!!state.imprimindo||printBusy;};
  refreshProfile();monitor.update(state,false);syncTools();
  const scanProgress=el('ipScanProgress'),scanPhase=el('ipScanPhase');
  const phase=(message,done=null)=>{
    if(closed)return;
    scanPhase.textContent=message;
    if(done===null){scanProgress.removeAttribute('value');scanProgress.hidden=false;}
    else if(done===false){scanProgress.hidden=true;scanProgress.removeAttribute('value');}
    else{scanProgress.max=1;scanProgress.value=done;scanProgress.hidden=false;}
  };
  const portas = async (procurar, target='') => {
    if(closed||scanBusy||actionBusy||printBusy)return;scanBusy=true;el('ipProcurar').disabled=true;el('ipConectar').disabled=true;
    if(procurar)phase('Identificando firmware da porta '+target+'… Aguarde.');
    try{
      const r=procurar?await api('/api/procurar',{rede:false,porta:target,confirmado:true}):await requestInventory('/api/impressoras');if(closed)return;
      const found=new Map((r.serial||[]).map(p=>[p.porta,p])),ports=r.portas_sistema??r.serial??[],select=el('ipPorta'),previous=select.value;
      inventory={ports:r.portas_sistema??r.serial??[],at:Date.now()};
      const options=ports.map(p=>({...p,...found.get(p.porta)})),signature=JSON.stringify(options.map(p=>[p.porta,p.firmware,p.nome,p.descricao,p.baud]));
      if(select.dataset.signature!==signature||!select.options.length){
        select.dataset.signature=signature;select.replaceChildren();
        const placeholder=document.createElement('option');placeholder.value='';placeholder.textContent='Selecione uma porta';select.append(placeholder);
        for(const p of options){const o=document.createElement('option');o.value=p.porta;o.textContent=p.porta+' · '+(p.firmware||p.nome||p.descricao||p.fabricante||'porta detectada; firmware não confirmado');o.dataset.baud=String(p.baud||'');select.append(o);}
        const virtual=document.createElement('option');virtual.value='VIRTUAL';virtual.textContent='Impressora virtual (simulação)';select.append(virtual);
        const suggested=suggestedSavedPort(savedReceipt,inventory,selectedPrinterProfile(),MESA),requested=preferredPort||r.conectado?.porta||previous||suggested;preferredPort='';
        select.value=[...select.options].some(o=>o.value===requested)?requested:'';
        const baud=r.conectado?.porta===select.value?r.conectado?.baud:suggested===select.value?savedReceipt?.identity?.baud:null;if(Number.isInteger(baud)&&baud>0){const b=el('ipBaud');if(![...b.options].some(o=>o.value===String(baud)))b.add(new Option(String(baud),String(baud)));b.value=String(baud);}
        if(previous!==select.value){profile.checked=false;el('ipHomed').checked=false;el('ipFree').checked=false;flowTested=false;}
      }
      const detectedBaud=select.selectedOptions[0]?.dataset.baud;if(detectedBaud&&procurar)el('ipBaud').value=detectedBaud;
      el('ipDetected').textContent=options.length?options.length+' porta(s) física(s) no sistema; uma porta COM não confirma impressora.':'Nenhuma porta física detectada. Ligue a impressora e confira cabo/driver.';
      el('ipDims').textContent='Perfil atual: '+MESA.join(' × ')+' mm. Compare com a área real, não só o tamanho externo.';
      refreshProfile();monitor.update(state,stateFresh,printBusy);
      if(procurar){const f=found.get(target);phase(f?.firmware?'Identificação concluída: '+f.firmware+' · '+(f.modelo||'modelo não confirmado'):('Sondagem concluída sem identificação: '+(f?.erro||'firmware não respondeu.')),1);}
    }catch(error){if(!closed){if(procurar)phase('Falha na identificação: '+error.message,false);throw error;}}finally{scanBusy=false;if(!closed)syncTools();}
  };
  el('ipPorta').onchange=()=>{const b=el('ipPorta').selectedOptions[0]?.dataset.baud;el('ipBaud').value=b||'';profile.checked=false;el('ipHomed').checked=false;el('ipFree').checked=false;flowTested=false;refreshProfile();monitor.update(state,stateFresh,printBusy);syncTools();};
  el('ipBaud').onchange=()=>{profile.checked=false;refreshProfile();monitor.update(state,stateFresh,printBusy);};
  const atualizar = async () => {
    const ticket=++pollEpoch;
    try {
      const [s,owner]=await Promise.all([api('/api/situacao'),api('/api/usb-direto/status').catch(()=>null)]);if(closed||ticket!==pollEpoch)return;if(!s||typeof s.conectado!=='boolean')throw Error('Estado não confirmado');state=s;stateFresh=true;ownershipReady=owner?.ativo===true;el('ipOwnerState').textContent=ownershipReady?'Mesa3D é o controlador USB selecionado.':owner?.ativo===false?'USB direto não selecionado nesta sessão. Confirme o controlador antes de abrir a porta.':'Proprietário USB não confirmado. Conexão bloqueada.';
      c.querySelector('#ipEstado').textContent = (s.conectado ? `Conectada: ${s.info?.porta||'—'} ${s.info?.firmware || ''} · bico ${s.bico || '?'} °C · mesa ${s.cama || '?'} °C` : 'Nenhuma impressora conectada.')+` · ${s.linha??'—'}/${s.total??'—'} ACK · ${s.fase_usb||'—'} · ${s.erro_stream_serial||s.erro_envio||''} · ${s.erro_diario||''} · ${s.cancelamento_termico?.detalhe||'Confirmação térmica indisponível'}`;
      c.querySelector('#ipLog').textContent = (s.log || []).join('\n'); c.querySelector('#ipLog').scrollTop = 1e9;
      refreshProfile();monitor.update(s,true,printBusy);syncTools();
    } catch (_) {if(!closed&&ticket===pollEpoch){stateFresh=false;ownershipReady=false;el('ipOwnerState').textContent='Proprietário USB não confirmado. Conexão bloqueada.';refreshProfile();monitor.update({},false,printBusy);el('ipEstado').textContent='Sem resposta confiável; confira a impressora.';syncTools();}}
  };
  const faz = f => async () => { try { await f(); } catch (e) { aviso(e.message, true); } atualizar(); };
  c.querySelector('#ipProcurar').onclick = faz(async()=>{
    const target=el('ipPorta').value;
    if(!ownershipReady)throw Error('Selecione Mesa3D como controlador USB antes da identificação.');
    if(!/^COM[1-9]\d*$/i.test(target))throw Error('Selecione a porta COM física.');
    if(!confirm('Autoriza abrir somente '+target+' e consultar o firmware? A placa pode reiniciar. Confirme que a impressora está ociosa.'))return;
    await portas(true,target);
  });
  c.querySelector('#ipConectar').onclick = faz(async()=>{
    if(closed||scanBusy||actionBusy||printBusy||!stateFresh||state.imprimindo)return;
    const target=el('ipPorta').value;
    if(!target)throw Error('Selecione a porta física ou a simulação virtual.');
    if(target!=='VIRTUAL'&&!ownershipReady)throw Error('Selecione Mesa3D como controlador USB antes de conectar.');
    if(target!=='VIRTUAL'&&!Number(el('ipBaud').value))throw Error('Selecione a velocidade previamente confirmada ou identifique o firmware.');
    if(target!=='VIRTUAL'&&!profile.checked)throw Error('Confirme o perfil e as dimensões reais da impressora.');
    if(target!=='VIRTUAL'&&!confirm('Conectar exclusivamente '+target+'? A placa pode reiniciar; confirme que está ociosa, com perfil e área real revisados.'))return;
    actionBusy=true;el('ipProcurar').disabled=true;el('ipConectar').disabled=true;
    try{
      phase('Conectando '+target+' e aguardando resposta do firmware…');
      const intent=profile.checked,chosenProfile=selectedPrinterProfile(),installedMesa=MESA.slice();
      const info=await api('/api/conectar',{porta:target,baud:+el('ipBaud').value,mesa:MESA,confirmado:true});
      const r=await requestInventory('/api/impressoras'),s=await api('/api/situacao');
      if(!closed){inventory={ports:r.portas_sistema??r.serial??[],at:Date.now()};state=s;stateFresh=true;
        if(intent&&target===s.info?.porta&&chosenProfile===selectedPrinterProfile()&&installedMesa.join(',')===MESA.join(','))saveConfirmedProfile(usbProfileIdentity(s,inventory,chosenProfile,installedMesa));refreshProfile();}
      phase('Comunicação estabelecida: '+(info.firmware||'firmware não identificado')+'. Verificações físicas ainda pendentes.',1);
      flowTested=false;el('ipHomed').checked=false;el('ipFree').checked=false;
    }catch(error){phase('Falha de conexão: '+error.message,false);throw error;}finally{actionBusy=false;if(!closed)syncTools();}
  });
  const setup=async(action,extra={})=>{if(actionBusy||closed||printBusy||!stateFresh||state.imprimindo)return;actionBusy=true;const port=el('ipPorta').value,verified=profile.checked,mesa=MESA.slice();try{phase('Assistente: executando etapa '+action+'…');const s=await api('/api/situacao');if(closed||port!==el('ipPorta').value||verified!==profile.checked||mesa.join(',')!==MESA.join(','))throw Error('Seleção alterada. Confirme novamente.');if(!s.conectado||s.info?.porta!==port)throw Error('Conecte a porta selecionada antes de iniciar o teste.');const q=await api('/api/assistente/acao',{acao:action,porta:port,mesa,cartesiana:verified,confirmado:verified,...extra});if(!closed){el('ipGuide').textContent=(q.simulacao?'SIMULAÇÃO — ':'')+(q.resposta||[]).join(' | ')+(q.verificacao_movimento?' | '+q.verificacao_movimento.aviso+' Desvio XYZ: '+q.verificacao_movimento.desvio_mm.map(v=>fmt(v,3)).join(' / ')+' mm.':'');if(action==='extrusao')flowTested=port===el('ipPorta').value;phase('Etapa concluída. Revise a resposta e observe a máquina quando aplicável.',1);}}catch(e){if(!closed){el('ipGuide').textContent=e.message;phase('Falha na etapa: '+e.message,false);}}finally{actionBusy=false;}};
  el('ipQualify').onclick=()=>openQualification({janela,api,preview:!!window.MESA_PREVIEW});
  el('ipPostFlash').onclick=abrirPosFlash;
  el('ipIdentify').onclick=()=>{if(confirm('Consultar firmware e sensores da porta já conectada, sem comandar movimento ou aquecimento?'))setup('identificar');};c.querySelectorAll('[data-axis]').forEach(b=>b.onclick=()=>{if(el('ipHomed').checked&&confirm('Confirma área livre e teste de 2 mm? Acompanhe a máquina.'))setup('movimento',{eixo:b.dataset.axis,homing_confirmado:true});});
  el('ipExtrude').onclick=()=>{flowTested=false;if(el('ipFree').checked&&confirm('Confirma bico livre, material compatível e teste supervisionado de 2 mm de alimentação?'))setup('extrusao',{bico_livre:true});};
  el('ipFlowYes').onclick=()=>{el('ipGuide').textContent=flowTested?'Fluxo observado pelo operador. Desligue o aquecimento pelo painel se não for imprimir. Abra os testes iniciais ou prepare o seu arquivo.':'Execute primeiro o teste de alimentação.';};
  el('ipFlowNo').onclick=()=>{el('ipGuide').textContent='Não repita automaticamente. Verifique rolo, alimentação, posição do filamento, engrenagem e obstrução. Desligue o aquecimento se não estiver trabalhando; siga o manual do fabricante.';};
  el('ipTests').onclick=()=>{fecharJanela();abrirTestesUniversais();};el('ipCalibrarMesa').onclick=()=>{fecharJanela();nivelar();};el('ipRecovery').onclick=()=>{fecharJanela();retomar();};
  c.querySelector('#ipDesconectar').onclick = faz(() => api('/api/desconectar', {}));
  const printAction=f=>async()=>{if(printBusy||closed)return;printBusy=true;monitor.update(state,stateFresh,true);syncTools();try{const s=await api('/api/situacao');if(closed)return;await f(s);}catch(e){aviso(e.message,true);}finally{printBusy=false;await atualizar();}};
  const stopping=s=>['cancelamento_solicitado','emergencia_solicitada'].includes(s.fase_usb);
  c.querySelector('#ipPausar').onclick = printAction(async s=>{if(!s.conectado||!s.imprimindo||s.pausado||stopping(s))return;await api('/api/pausar',{sim:true});});
  c.querySelector('#ipContinuar').onclick = printAction(async s=>{if(!s.conectado||!s.imprimindo||!s.pausa_confirmada||stopping(s))return;if(!confirm('Confirma que a impressora e a peça estão em condições seguras para continuar?'))return;await api('/api/pausar',{sim:false});});
  c.querySelector('#ipCancelar').onclick = printAction(async s=>{if(!s.conectado||!s.imprimindo||stopping(s))return;if(!confirm('Parar o envio? Movimentos já enfileirados podem continuar. Confira a parada e temperatura no painel físico.'))return;
    const q=await api('/api/cancelar', {});const d=q.cancelamento_termico;
    if(!d?.confirmado)throw new Error(d?.detalhe||'Alvos térmicos não confirmados; confira o painel físico.');
    el('ipGuide').textContent=d.detalhe;aviso(d.detalhe);
  });
  c.querySelector('#ipEmerg').onclick = faz(() => api('/api/emergencia', {}));
  c.querySelector('#ipEnviarCmd').onclick = faz(() => api('/api/comando', { linha: c.querySelector('#ipCmd').value }));
  c.querySelector('#ipImprimir').onclick = async () => {
    if(printBusy||closed||!S.fatiado?.texto||S.fatiado.texto.includes(SIM_MARK))return;
    printBusy=true;monitor.update(state,stateFresh,true);syncTools();
    const f=S.fatiado,texto=f.texto,nome=nomeArquivo(),mesa=MESA.slice(),printerProfile=selectedPrinterProfile(),printerLabel=selectedPrinterLabel(),material=selectedMaterialProfile(),thermalProfile=expectedThermal(),loaded=el('ipLoadedMaterial').value,confirmedMaterial=el('ipConfirmMaterial').checked;
    const checkFile=()=>{if(S.fatiado!==f||S.fatiado.texto!==texto||MESA.join(',')!==mesa.join(',')||printerProfile!==selectedPrinterProfile()||material!==selectedMaterialProfile()||JSON.stringify(thermalProfile)!==JSON.stringify(expectedThermal()))throw Error('Arquivo, perfil, mesa ou temperatura mudaram após confirmação. Revise novamente.');const m=materialReview(f.thermal||thermalSummary(texto),material,thermalProfile,loaded);if(!confirmedMaterial||!m.ok)throw Error(m.reason);};
    const readConfirmed=async()=>{const r=await requestInventory('/api/impressoras'),s=await api('/api/situacao');const inv={ports:r.portas_sistema??r.serial??[],at:Date.now()};const q=usbProfileIdentity(s,inv,printerProfile,mesa),status=profileReceiptStatus(q,savedReceipt);if(!status.ok)throw Error(status.reason);if(!printMonitorState(s,true,{canStart:true}).start)throw Error('Impressora ainda não está ociosa e segura. Confira estado e diagnóstico.');return {s,q};};
    let shown=false;
    try{
      checkFile();const before=await readConfirmed();const expected=before.q.identity,sha=await printTextSha(texto);
      if(!before.q.virtual&&(!expected||!savedReceipt))throw Error('Confirme o perfil cartesiano nesta sessão em Ferramentas.');
      const pre=await confirmarCompatibilidadeUSB(texto,mesa,true);checkFile();
      if(pre.originalSha!==sha||!/^([a-f0-9]{64})$/i.test(pre.normalizedSha||'')||!Number.isFinite(pre.nozzle)||!Number.isFinite(pre.bed))throw Error('O recibo de pré-checagem não corresponde ao arquivo.');
      if (!(await confirmar('Confirmar envio', `<p>Mandar <b>${escapePrintText(nome)}</b> para <b>${escapePrintText(before.s.info?.porta)}</b>?</p><p>Perfil: ${escapePrintText(printerLabel)} · ${mesa.join(' × ')} mm<br>Filamento informado: ${escapePrintText(loaded)} · perfil selecionado: ${escapePrintText(material)}<br>${escapePrintText(thermalLabel(f))}<br>Pré-checagem estática: bico até ${pre.nozzle} °C · mesa até ${pre.bed} °C · SHA ${sha.slice(0,12)}…</p><p>Confirme que o material físico é o informado, a área está livre, íntegra e nivelada e que você supervisionará a primeira camada. A ação inicia o envio real.</p>`, 'Imprimir'))) {painelImpressora();return;}
      shown=true;checkFile();const compatibilidade_usb_sha256=pre.token;const after=await readConfirmed();
      if(profileKey(after.q.identity)!==profileKey(expected)||after.q.identity?.conexao_confirmada_em!==expected?.conexao_confirmada_em)throw Error('A conexão mudou desde a confirmação. Revise novamente.');
      if(await printTextSha(texto)!==sha)throw Error('Integridade do arquivo não confirmada.');
      const payload={gcode:texto,compatibilidade_usb_sha256,nome,mesa,perfil_cartesiano_confirmado:true,area_livre:true,perfil_confirmado:true,supervisao:true};
      if(!before.q.virtual){payload.identidade_esperada=expected;payload.sha256_arquivo_confirmado=sha;}
      const sent=await api('/api/imprimir',payload);
      const receipt=acceptedSendReceipt(sent,{nome,porta:before.s.info?.porta,priorStart:before.s.inicio,sha,normalizedSha:pre.normalizedSha});
      if(receipt){f.sent=true;f.sentReceipt=receipt;atualizarBotoes();aviso('Envio solicitado ao controlador. Acompanhe o monitor.');}
      else aviso('O controlador não confirmou início. Confira o monitor antes de repetir.',true);
    }catch(e){aviso(e.message,true);}finally{printBusy=false;if(!closed)await atualizar();}
    if(shown||closed)painelImpressora();
  };
  await portas(false).catch(() => {});
  if(closed)return;
  atualizar(); clearInterval(vigiaImp); vigiaImp = setInterval(()=>{if(!closed){atualizar();if(stateFresh&&!state.imprimindo)portas(false).catch(()=>{});}}, 2000);
}

// ================================================================= biblioteca interna de instalação, sem navegação externa
function abrirPosFlash(){return openPostFlash({janela,api,preview:!!window.MESA_PREVIEW,openFrame:()=>{fecharJanela();window.MesaFirstLayerOpen?.();}});}
window.MesaPostFlashOpen=abrirPosFlash;
window.MesaPrinterReview=()=>painelImpressora();
function abrirInstalacao(){
  return openFirmwareLibrary({janela,closeWindow:fecharJanela,api,reviewConnection:()=>painelImpressora(),
    preview:!!window.MESA_PREVIEW,profile:String(S.sel?.impressora||''),openCatalog:()=>openFirmwareCatalog({janela,api,preview:!!window.MESA_PREVIEW,returnToLibrary:abrirInstalacao})});
}
$('#installLocal').onclick=abrirInstalacao;
// Links locais antigos agora voltam à bancada e abrem o mesmo modal.
if(!window.MESA_PREVIEW&&new URLSearchParams(location.search).get('instalacao')==='1')setTimeout(abrirInstalacao,0);

// ================================================================= manual e passo a passo
// Manual and tool pages use the persistent internal-page overlay.
function registrarTour() {
  if (!window.Tour) return;
  const prep = () => trocarAba('preparar');
  Tour.registrar({ nome: 'principal', titulo: 'Passo a passo: detectar, preparar e imprimir', passos: [
    { alvo: '#mdDetectScan', titulo: '0. Detecte a impressora', texto: 'A busca inicial é passiva: Windows lista portas. Se nada aparecer e a impressora estiver ligada, escolha busca profunda PnP. Confirme a porta e revise o perfil antes de conectar. Nenhum movimento é automático.', antes: prep },
    { alvo: '#abas', titulo: 'As abas, iguais às do PrusaSlicer', texto: 'Preparar (pôr as peças na mesa), Visualização (ver o que saiu do fatiador, camada por camada) e as três páginas de configuração: impressão, filamento e impressora.', antes: prep },
    { alvo: '#blocoPerfis', titulo: '1. Os perfis da sua BLU-3', texto: 'Os perfis iniciais da BLU-3 são referências (extrusora direta, 0,20 mm QUALITY, PLA). Confirme as dimensões, a origem, o material e o equipamento antes de usar.', antes: prep },
    { alvo: '#barraTopo', titulo: '2. Ponha a peça na mesa', texto: 'O primeiro botão (Adicionar) abre STL, OBJ ou 3MF. Também dá para arrastar o arquivo para a mesa. Ao lado: deletar, arranjar, copiar e colar, instâncias, dividir em objetos, desfazer.', antes: prep },
    { alvo: '#btUniversal', titulo: 'Ou use uma peça de teste', texto: 'Testes universais oferece labirinto, rolamento, pirâmide e cúpula. O labirinto tem G-code dedicado candidato; os demais exigem fatiamento ou arquivo revisado.', antes: prep },
    { alvo: '#barraGizmos', titulo: '3. Ajuste a peça', texto: 'Mover, escala, rotacionar, colocar em uma face (deita a face clicada na mesa), cortar numa altura (ou gerar encaixes macho/fêmea experimentais com Cortar + conectores), e a régua: mede dois pontos e deixa a peça do tamanho da peça de verdade.', antes: prep },
    { alvo: '#blocoObjetos', titulo: 'Lista de objetos', texto: 'Cada peça da mesa. Clique para escolher, duas vezes para renomear. Peça fora da mesa fica vermelha.', antes: prep },
    { alvo: '#btFatiar', titulo: '4. Fatiar agora', texto: 'Gera a visualização com o motor selecionado. Prévia experimental não é arquivo para impressão física; use G-code revisado e faça a pré-checagem.', antes: prep },
    { alvo: '#legenda', titulo: '5. Visualização', texto: 'A legenda mostra cada tipo de linha com o tempo e a porcentagem (clique num tipo para esconder). Troque “Tipo de recurso” por altura, velocidade, ventoinha, temperatura...', antes: () => trocarAba('visualizar'), semAlvo: 'A legenda aparece depois de fatiar.' },
    { alvo: '#reguaCamadas', titulo: 'Camada por camada', texto: 'A régua da direita escolhe as camadas (setas ↑↓); a de baixo anda o bico dentro da camada (setas ←→).', antes: () => trocarAba('visualizar'), semAlvo: 'A régua aparece depois de fatiar.' },
    { alvo: '#blocoBotoes', titulo: '6. Mandar para a impressora', texto: 'Antes do envio USB, abra Enviar para a impressora: detecte e conecte a porta correta, confirme o perfil, consulte os sensores, faça homing e elevação pelo painel físico, teste os eixos e alimentação. Consulte Primeira conexão no Manual.', antes: () => trocarAba('visualizar') },
    { alvo: '#btUniversal', titulo: 'Teste e diagnóstico', texto: 'Escolha o modelo, prepare e pré-cheque o G-code. Acompanhe a primeira camada. Se ocorrer falha, pause o envio e escolha o sintoma para análise. O diagnóstico não confirma fluxo físico sem sua observação.', antes: prep },
    { alvo: '#btExtras', titulo: 'Ferramentas extras', texto: 'Nivelar a mesa, impressora pela USB, conferir o G-code (refaz a peça a partir do G-code), comparar com o PrusaSlicer de verdade, avaliação virtual de recuperação (sem retomada física automática) e peça densa ou para lixar.', antes: prep },
    { alvo: '#modos', titulo: 'Simples, Avançado, Especializado', texto: 'Quantas opções aparecem nas configurações. No app Windows, os modos ficam no topo, ao lado dos controles da janela.', antes: prep },
  ] });
}
$('#btTour').onclick = () => window.Tour?.iniciar('principal');

// ================================================================= começo
async function iniciar() {
  desenharMesa(); ajustarTamanho(); vistaPadrao(); renderizarAgora(); window.MESA3D_READY=true; $('#falha3d').hidden=true; escolherModo(S.nivel); desenharLista(); atualizarBotoes();
  try {
    for (let tent = 0; ; tent++) {               // o servidor pode estar acabando de abrir (o atalho abre os dois juntos)
      try { S.perfis = await api('/api/perfis'); break; } catch (e) { if (tent >= 30) throw e; await new Promise(r => setTimeout(r, 1000)); }
    }
    const salvo = savedJSON('imp3d_sel',null);
    S.sel = { ...S.perfis.padrao };
    if (salvo) {
      for (const t of ['impressora', 'impressao', 'filamento']) if (S.perfis[LISTA_PERFIS[t]].some(p => p.nome === salvo.sel?.[t])) S.sel[t] = salvo.sel?.[t];
      for (const t of ['impressora', 'impressao', 'filamento']) if (salvo.meuSel?.[t] !== null && S.meus[t][salvo.meuSel?.[t]]) S.meuSel[t] = salvo.meuSel[t];
    }
    S.base = await carregarBase(); S.aj = { ...S.base };
    aplicarMesa(); preencherCombos(); sincronizarRapidos();
  } catch (e) { aviso('Não li os perfis da BLU-3: ' + e.message, true, 15000); }
  setTimeout(registrarTour, 300);
  if (!readStorage('imp3d_tour_visto')) { writeStorage('imp3d_tour_visto', '1'); setTimeout(() => window.Tour?.iniciar('principal'), 900); }
}
iniciar();
mountToolRailHints();
window.IMP3D = { S, abrirArquivos, fatiar, trocarAba, escolherGizmo, ACOES, EXTRAS, mostrarGcode, GC, camera, controles, pedir, selecionar, todosMeshes };

// V3.0A: checkpoints on disk, explicit save/restore. No physical machine state.
const encSession=()=>({schema:1,objetos:snapshot().map(o=>({id:o.id,nome:o.nome,pos:MA.b64(new Float32Array(o.geo.attributes.position.array)),ix:MA.b64(new Uint32Array(o.geo.index.array)),inst:o.inst,assembly:o.assembly}))});
const typed=(s,T)=>new T(Uint8Array.from(atob(s),c=>c.charCodeAt(0)).buffer);
async function restoreSession(route){
 const d=await api(route);if(!d.salvo||d.schema!==1||!Array.isArray(d.objetos))throw new Error('Nenhum ponto salvo válido.');
 if(S.objetos.length&&!confirm('Substituir a bancada atual pelo ponto de recuperação?'))return false;
 const snap=d.objetos.map(o=>{const p=typed(o.pos,Float32Array),ix=typed(o.ix,Uint32Array);if(!p.length||p.length%3||ix.length%3||p.some(x=>!Number.isFinite(x))||ix.some(i=>i>=p.length/3)||!o.inst.every(t=>[t.p,t.q,t.s].every((a,i)=>Array.isArray(a)&&a.length===(i===1?4:3)&&a.every(Number.isFinite))))throw new Error('Geometria ou transformação inválida.');const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.BufferAttribute(p,3));geo.setIndex(new THREE.BufferAttribute(ix,1));geo.computeVertexNormals();return {id:o.id,nome:o.nome,geo,info:null,inst:o.inst,assembly:validAssembly(o.assembly)};});
 guardar();restaurar(snap);S.proxId=Math.max(S.proxId,...snap.map(o=>o.id+1),1);aviso('Bancada recuperada.');return true;
}
// Session menu: opt-in autosave; manually restore actual checkpoints only.
if(window.MESA_PREVIEW){document.getElementById('sessionControl').hidden=true;document.getElementById('managerLink').hidden=true;}
else import('./session-menu.mjs').then(({mountSessionMenu})=>mountSessionMenu({api,encode:encSession,restore:restoreSession,notice:aviso})).catch(e=>aviso('Sessão: '+e.message,true));
