// Galeria leve: as malhas STL do catálogo, uma única cena/renderer,
// sem rede externa, sem movimentação ou comunicação com a impressora.
import * as THREE from 'three';
import {lerSTL} from './malha.js';

const W=192,H=132,FPS=12;
const SHEET='mesa3d-test-gallery-style';
function ensureStyles(){
  if(document.getElementById(SHEET))return;
  const l=document.createElement('link');l.id=SHEET;l.rel='stylesheet';
  l.href=new URL('./test-gallery.css',import.meta.url).href;document.head.append(l);
}
function elt(tag,cls,text){
  const e=document.createElement(tag);if(cls)e.className=cls;
  if(text!=null)e.textContent=text;return e;
}
function buildCard(p,choose){
  const b=elt('button','test-gallery-card');b.type='button';b.dataset.testModel=p.id;
  const configurar=p.acao==='configurar-moldura';
  b.setAttribute('aria-label',configurar?'Configurar '+p.nome:'Adicionar '+p.nome+' à mesa');
  const picture=elt('span','test-gallery-picture');
  const c=elt('canvas','test-gallery-canvas');c.width=W;c.height=H;c.setAttribute('aria-hidden','true');
  const status=elt('span','test-gallery-status','Carregando prévia 3D…');status.setAttribute('role','status');
  picture.append(c,status);
  b.append(picture,elt('strong','test-gallery-name',p.nome),elt('small','test-gallery-dim',p.dimensoes),elt('span','test-gallery-cta',configurar?'Configurar teste ›':'Adicionar à mesa +'));
  b.title=p.objetivo;b.addEventListener('click',()=>choose(p));return {p,b,c,status,visible:false,dirty:true,mesh:null,pose:null};
}
export function mountTestGallery(host,catalog,choose){
  ensureStyles();
  host.classList.add('test-gallery');host.setAttribute('aria-label','Modelos de teste com prévias 3D');
  const entries=catalog.map(p=>buildCard(p,choose));
  host.replaceChildren(...entries.map(e=>e.b));
  const ctl=new AbortController();
  const motion=window.matchMedia('(prefers-reduced-motion: reduce)');
  let disposed=false,raf=0,last=0,observer=null,renderer=null;
  const scene=new THREE.Scene(), camera=new THREE.OrthographicCamera(-1.8,1.8,1.24,-1.24,0.1,20);
  camera.up.set(0,0,1);camera.position.set(2.8,-4,3.1);camera.lookAt(0,0,0);
  scene.add(new THREE.HemisphereLight(0xd9fcff,0x1d354b,2.3));
  const key=new THREE.DirectionalLight(0xf1ffff,2.4);key.position.set(-3,-4,6);scene.add(key);
  const rim=new THREE.DirectionalLight(0x38ffb1,1.0);rim.position.set(4,2,3);scene.add(rim);
  const mat=new THREE.MeshStandardMaterial({color:0x48dba8,roughness:.46,metalness:.18,side:THREE.DoubleSide});
  function error(e){e.b.dataset.preview='unavailable';e.status.textContent='Prévia indisponível';e.status.hidden=false;e.c.hidden=true;}
  try{
    renderer=new THREE.WebGLRenderer({alpha:true,antialias:true,powerPreference:'low-power'});
    renderer.setPixelRatio(1);renderer.setSize(W,H,false);renderer.setClearColor(0x000000,0);
  }catch(_){for(const e of entries)error(e);}
  function schedule(){
    if(!disposed&&!raf&&renderer&&!document.hidden&&entries.some(e=>e.visible&&e.mesh&&(e.dirty||!motion.matches)))
      raf=requestAnimationFrame(frame);
  }
  function frame(t){
    raf=0;if(disposed||!renderer||document.hidden)return;
    if(!motion.matches&&last&&t-last<1000/FPS){schedule();return;}
    last=t;
    for(const e of entries){
      if(!e.visible||!e.mesh||(!e.dirty&&motion.matches))continue;
      // Ângulo absoluto mantém o looping contínuo, sem depender da taxa de quadros.
      const a=motion.matches?0.58:0.58+t/5000*2*Math.PI;
      e.pose.rotation.z=a;e.pose.position.z=motion.matches?0:Math.sin(t/2500*Math.PI)*.055;
      scene.add(e.pose);renderer.render(scene,camera);scene.remove(e.pose);
      const ctx=e.c.getContext('2d');if(!ctx){error(e);continue;}
      ctx.clearRect(0,0,W,H);ctx.drawImage(renderer.domElement,0,0,W,H);
      e.c.dataset.frames=String(Number(e.c.dataset.frames||0)+1);
      e.status.hidden=true;e.c.hidden=false;e.b.dataset.preview='ready';e.dirty=false;
    }
    schedule();
  }
  const visibility=()=>{last=0;schedule();};
  const motionChanged=()=>{for(const e of entries)e.dirty=true;last=0;schedule();};
  document.addEventListener('visibilitychange',visibility);
  motion.addEventListener?.('change',motionChanged);
  if(renderer){
    if(typeof IntersectionObserver==='function'){
      observer=new IntersectionObserver(changes=>{
        for(const change of changes){
          const e=entries.find(x=>x.b===change.target);if(e){e.visible=change.isIntersecting;if(e.visible)e.dirty=true;}
        }
        schedule();
      },{threshold:0.05});
      for(const e of entries)observer.observe(e.b);
    }else for(const e of entries)e.visible=true;
    for(const e of entries){
      // STL distribuído: a moldura representa a trajetória nominal do perfil de referência.
      fetch('testes-universais/'+e.p.arquivo,{signal:ctl.signal}).then(r=>{
        if(!r.ok)throw Error('STL indisponível');return r.arrayBuffer();
      }).then(b=>{
        if(disposed)return;const g=lerSTL(b);g.computeBoundingSphere();
        const s=g.boundingSphere,r=s?.radius;
        if(!(r>0&&Number.isFinite(r))){g.dispose();throw Error('Malha vazia');}
        const m=new THREE.Mesh(g,mat);m.scale.setScalar(1/r);
        m.position.copy(s.center).multiplyScalar(-1/r);
        e.mesh=m;e.pose=new THREE.Group();e.pose.add(m);
        e.b.dataset.triangles=String(g.index?g.index.count/3:g.getAttribute('position').count/3);
        schedule();
      }).catch(()=>{if(!disposed)error(e);});
    }
  }
  function select(id){for(const e of entries){
    const selected=e.p.id===id;
    e.b.classList.toggle('test-gallery-selected',selected);
    e.b.setAttribute('aria-pressed',String(selected));
  }}
  function dispose(){
    if(disposed)return;disposed=true;ctl.abort();if(raf)cancelAnimationFrame(raf);
    observer?.disconnect();document.removeEventListener('visibilitychange',visibility);
    motion.removeEventListener?.('change',motionChanged);
    for(const e of entries)e.mesh?.geometry.dispose();
    mat.dispose();renderer?.dispose();renderer?.forceContextLoss();renderer=null;
  }
  return {select,dispose};
}
