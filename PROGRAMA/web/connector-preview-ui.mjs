// Real preview of the audited triangle meshes; no scene mutations or printer actions.
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {sectionViewport,snapPoint,nearestMarker,svgPoint} from './connector-preview.mjs';
import {connectorMotion} from './connector-motion.mjs';
export function mountConnectorPreview(root,{onMove}){
 const svg=root.querySelector('#cxFace'),cv=root.querySelector('#cxMesh'),note=root.querySelector('#cxPreviewNote'),separation=root.querySelector('#cxSeparation'),active=root.querySelector('#cxActivePoint');
 const ns='http://www.w3.org/2000/svg',node=(tag,attrs)=>{const el=document.createElementNS(ns,tag);for(const [k,v] of Object.entries(attrs))el.setAttribute(k,String(v));return el;};
 const motionMode=root.querySelector('#cxMotionMode'),play=root.querySelector('#cxMotionPlay'),motionNote=root.querySelector('#cxMotionStatus');
 let motionResult=null,raf=0;
 function stop(){if(raf)cancelAnimationFrame(raf);raf=0;play.textContent='Reproduzir trajetória';}
 let outline=null,view=null,markers=[],editable=false,selected=0,drag=null,radius=0,verified=false;
 let rr=null,cam=null,ctl=null,scene=null,observer=null,meshes=[],materials=[],size=1,center=new THREE.Vector3(),frameSize=1;
 function paint(){
  svg.replaceChildren();if(!view||!outline)return;
  const point=p=>view.toScreen(p);
  const pathData=[outline.points,...(outline.holes??[])].map(loop=>'M '+loop.map(p=>point(p).join(',')).join(' L ')+' Z').join(' ');
  const poly=node('path',{d:pathData,fill:'#12384b','fill-rule':'evenodd',stroke:'#5adfff','stroke-width':1.5});svg.append(poly);
  const [x,y]=point([0,0]);
  svg.append(node('path',{d:'M '+(x-7)+' '+y+' h14 M '+x+' '+(y-7)+' v14',stroke:'#8aafbd','stroke-width':1}));
  for(const [i,p] of markers.entries()){
   if(!p||!p.every(Number.isFinite))continue;
   const [cx,cy]=point(p),r=Math.max(4,(Array.isArray(radius)?radius[i]??0:radius)*view.scale),color=verified?'#38ff9c':'#ffc66b';
   svg.append(node('circle',{cx,cy,r,fill:color,'fill-opacity':.13,stroke:color,'stroke-width':selected===i?2.7:1.4,'stroke-dasharray':verified?'none':'5 3'}));
   svg.append(node('circle',{cx,cy,r:4,fill:color}));
   const label=node('text',{x:cx+7,y:cy-8,fill:'#fff','font-size':12,'pointer-events':'none'});label.textContent=String(i+1);svg.append(label);
  }
 }
 function setFace(data){outline=data;view=data?sectionViewport(data.points):null;paint();}
 function setMarkers(points,r,manual,ok=false){markers=points.map(p=>p?.slice()??null);radius=Array.isArray(r)?r.map(v=>Number.isFinite(v)?Math.max(0,v):0):Number.isFinite(r)?Math.max(0,r):0;editable=manual;verified=ok;selected=Math.max(0,Math.min(Number(active.value)||0,Math.max(0,markers.length-1)));svg.style.cursor=editable?'crosshair':'default';paint();}
 function move(e){const p=snapPoint(view.toModel(svgPoint(svg,e.clientX,e.clientY)));onMove(selected,p);}
 svg.addEventListener('pointerdown',e=>{
  if(!view||!editable||!markers.length||e.button!==0)return;
  e.preventDefault();const p=svgPoint(svg,e.clientX,e.clientY),i=nearestMarker(p,markers.map(m=>m?view.toScreen(m):null),20);
  if(i>=0){selected=i;active.value=String(i);}
  drag=e.pointerId;svg.setPointerCapture(drag);move(e);
 });
 svg.addEventListener('pointermove',e=>{if(drag===e.pointerId&&editable&&view)move(e);});
 const end=e=>{if(drag===e.pointerId){drag=null;}};svg.addEventListener('pointerup',end);svg.addEventListener('pointercancel',end);svg.addEventListener('lostpointercapture',end);
 active.addEventListener('change',e=>{selected=Math.max(0,Math.min(Number(e.target.value)||0,Math.max(0,markers.length-1)));paint();});
 function render(){if(rr&&scene&&cam)rr.render(scene,cam);}
 function clear(){stop();motionResult=null;play.disabled=true;motionMode.disabled=true;motionNote.textContent='';const hadMeshes=meshes.length>0;for(const m of meshes)scene?.remove(m);for(const m of materials)m.dispose();meshes=[];materials=[];if(hadMeshes)try{render();}catch(e){/* renderer may have lost its context */}}
 function resize(){if(!rr)return;const w=cv.clientWidth,h=cv.clientHeight;if(w>0&&h>0){rr.setSize(w,h,false);cam.aspect=w/h;cam.updateProjectionMatrix();render();}}
 function fit(){if(!cam||!meshes.length)return;const d=Math.max(10,frameSize*1.65);cam.position.copy(center).add(new THREE.Vector3(1,-1,.8).normalize().multiplyScalar(d));ctl.target.copy(center);cam.near=Math.max(.01,d/10000);cam.far=d*20;cam.updateProjectionMatrix();ctl.update();render();}
 function separate(){
  if(meshes.length!==2)return;
  for(const mesh of meshes){mesh.position.set(0,0,0);mesh.rotation.set(0,0,0);}
  const value=Number(separation.value)/100;
  if(motionMode.value==='path'&&motionResult){
   const p=connectorMotion(motionResult,value);meshes[0].position.set(...p.translation);meshes[0].rotation.z=p.angle;
   motionNote.textContent=p.phase+' · '+Math.round(value*100)+'% · '+p.warning;
  }else{const offset=value*size*.55;meshes[0].position.z=-offset/2;meshes[1].position.z=offset/2;motionNote.textContent='Vista explodida ilustrativa.';}
  render();
 }
 function init(){
  if(rr)return true;
  try{rr=new THREE.WebGLRenderer({canvas:cv,antialias:true});rr.setPixelRatio(Math.min(2,globalThis.devicePixelRatio||1));rr.setClearColor(0x0b2030);scene=new THREE.Scene();scene.add(new THREE.HemisphereLight(0xffffff,0x304050,2));const light=new THREE.DirectionalLight(0xffffff,2);light.position.set(1,-1,2);scene.add(light);cam=new THREE.PerspectiveCamera(45,1,.1,10000);cam.up.set(0,0,1);ctl=new OrbitControls(cam,cv);ctl.addEventListener('change',render);observer=new ResizeObserver(resize);observer.observe(cv);resize();return true;}
  catch(e){disposeRenderer();note.textContent='Prévia WebGL indisponível neste ambiente. O editor da face e a verificação geométrica continuam disponíveis.';return false;}
 }
 function showMeshes(low,high,result){
  clear();if(!init())return;
  try{const box=new THREE.Box3();for(const [i,g] of [low,high].entries()){
   const mat=new THREE.MeshLambertMaterial({color:i?0x38ff9c:0x20c9ff,side:THREE.DoubleSide});materials.push(mat);
   const mesh=new THREE.Mesh(g,mat);scene.add(mesh);mesh.updateMatrixWorld(true);box.union(new THREE.Box3().setFromObject(mesh,true));meshes.push(mesh);
  }
  box.getCenter(center);size=Math.max(1,box.getSize(new THREE.Vector3()).length());frameSize=size*2;motionResult=result;connectorMotion(result,0);motionMode.disabled=false;play.disabled=motionMode.value!=='path';separate();fit();
  note.textContent='Malhas reais calculadas: macho em ciano, fêmea em verde. Vista explodida ilustrativa; não comprova ausência de colisão durante a montagem.';}catch(e){disposeRenderer();note.textContent='Não foi possível renderizar a prévia 3D. A auditoria das malhas e o editor 2D continuam disponíveis.';}
 }
 function invalidate(){clear();note.textContent='Prévia 3D desatualizada. Calcule novamente para visualizar as malhas reais.';}
 function disposeRenderer(){observer?.disconnect();ctl?.dispose();clear();if(rr){rr.dispose();rr.forceContextLoss();}rr=null;scene=null;cam=null;ctl=null;observer=null;}
 separation.addEventListener('input',()=>{stop();separate();});
 motionMode.addEventListener('change',()=>{stop();play.disabled=!motionResult||motionMode.value!=='path';separation.value=motionMode.value==='path'?'0':'60';separate();});
 play.addEventListener('click',()=>{
  if(raf){stop();return;}if(!motionResult||motionMode.value!=='path')return;
  let start=null;const initial=Number(separation.value)>=100?0:Number(separation.value);play.textContent='Pausar';
  const tick=now=>{if(start===null)start=now;const value=Math.min(100,initial+(now-start)/40);separation.value=String(value);separate();if(value<100)raf=requestAnimationFrame(tick);else stop();};
  raf=requestAnimationFrame(tick);
 });
 root.querySelector('#cxFitPreview').addEventListener('click',fit);
 return {setFace,setMarkers,showMeshes,invalidate,dispose:disposeRenderer};
}
