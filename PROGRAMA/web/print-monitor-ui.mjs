import * as THREE from 'three';
import {printMonitorState,hmsEstimate,identityKey,validateProjection,frameAt} from './print-monitor-core.mjs';

export function monitorMarkup(){return `<section class="ipMonitor" aria-label="Acompanhamento da impressão">
 <div class="ipHero"><div><span class="ipKicker">IMPRESSORA · ACOMPANHAMENTO</span><h2 id="ipMainState" role="status">Consultando…</h2><p id="ipMainNote">Aguardando leitura do controlador.</p></div><div class="ipFraction"><strong id="ipPercent">—</strong><small>progresso estimado por ACK</small></div></div>
 <progress id="ipMainProgress" max="100" aria-label="Progresso estimado por comandos confirmados"></progress>
 <div class="ipMetrics"><div><small>Arquivo</small><b id="ipMainFile">—</b></div><div><small>Tempo restante estimado</small><b id="ipETA">—</b></div><div><small>Tempo decorrido aproximado</small><b id="ipElapsed">—</b></div></div>
 <div class="ipReady" id="ipProfileStatus" role="status">Verificando perfil e conexão…</div><button id="ipReviewProfile" type="button" title="Revisar identidade da impressora, porta e dimensões">Revisar conexão / perfil</button>
 <div class="ipMaterial"><b id="ipMaterialInfo">Nenhum arquivo preparado.</b><label>Filamento realmente inserido (informado por você) <select id="ipLoadedMaterial"><option value="">Selecionar</option><option>PLA</option><option>ABS</option><option>PETG</option><option>ASA</option><option>TPU</option><option>PA</option><option>PC</option><option>Outro</option></select></label><label><input id="ipConfirmMaterial" type="checkbox"> Confirmo o material físico e os alvos deste arquivo.</label><p id="ipMaterialStatus" role="status">Revise o arquivo.</p></div>
 <div class="ipView"><canvas id="ipMonitorCanvas" aria-label="Simulação tridimensional do percurso nominal" hidden></canvas><div id="ipViewPlaceholder">Trajetória disponível apenas quando o arquivo enviado é identificado.</div><div class="ipViewTag">SIMULAÇÃO 3D · NÃO É CÂMERA</div></div>
 <p id="ipViewNote" class="nota">O desenho segue ACK de comandos, não confirma posição real ou deposição.</p>
 <div id="ipWarnings" role="alert" class="ipWarnings" hidden></div>
 <div class="ipControls" role="group" aria-label="Controle nativo da impressão">
 <button class="principal" id="ipImprimir" title="Iniciar novo envio após confirmação" disabled>▶ Imprimir</button>
 <button id="ipPausar" title="Solicitar pausa após comandos enfileirados" disabled>Ⅱ Pausar</button>
 <button id="ipContinuar" title="Continuar somente após pausa confirmada e revisão de segurança" disabled>▶ Continuar</button>
 <button id="ipCancelar" class="perigo" title="Parar o envio; confirme parada no painel físico" disabled>■ Parar</button>
 <button class="perigo" id="ipEmerg" title="Solicitar parada de emergência; acompanhe o painel físico">Emergência</button></div>
 <p class="nota">Se houver risco ou perda de comunicação, use também o controle físico da impressora.</p>
 </section>`;}

function buildView(root){
 const canvas=root.querySelector('#ipMonitorCanvas'),placeholder=root.querySelector('#ipViewPlaceholder');
 let renderer=null,scene=null,camera=null,group=null,deposits=null,travels=null,marker=null,observer=null,disposed=false;
 function releaseGroup(){if(group){group.traverse(o=>{o.geometry?.dispose();if(o.material)o.material.dispose();});scene.remove(group);group=null;}}
 function render(){if(!renderer||!camera||disposed||canvas.hidden)return;const r=canvas.getBoundingClientRect();if(r.width<1||r.height<1)return;renderer.setSize(r.width,r.height,false);const ratio=r.width/r.height,half=camera.userData.half;camera.left=-half*ratio;camera.right=half*ratio;camera.top=half;camera.bottom=-half;camera.updateProjectionMatrix();renderer.render(scene,camera);}
 function clear(reason='Trajetória indisponível.'){releaseGroup();canvas.hidden=true;placeholder.hidden=false;placeholder.textContent=reason;}
 function install(d){
  try{
   if(!renderer){renderer=new THREE.WebGLRenderer({canvas,antialias:true,alpha:false});renderer.setPixelRatio(Math.min(2,window.devicePixelRatio||1));renderer.setClearColor(0x0b1825);scene=new THREE.Scene();camera=new THREE.OrthographicCamera(-1,1,1,-1,.01,100000);scene.add(new THREE.HemisphereLight(0xffffff,0x34445c,2.3));observer=new ResizeObserver(render);observer.observe(canvas);}
   releaseGroup();group=new THREE.Group();scene.add(group);
   const pos=p=>[p[0],p[2],-p[1]],ds=[],ts=[],box=new THREE.Box3();
   for(const r of d.segments){if(r[7]>1)continue;const a=pos(r.slice(1,4)),b=pos(r.slice(4,7));(r[7]===1?ds:ts).push(...a,...b);box.expandByPoint(new THREE.Vector3(...a));box.expandByPoint(new THREE.Vector3(...b));}
   if(box.isEmpty()){clear('Sem movimento interpretável no arquivo.');return false;}
   const make=(a,color,opacity)=>{const geo=new THREE.BufferGeometry();geo.setAttribute('position',new THREE.Float32BufferAttribute(a,3));geo.setDrawRange(0,0);const line=new THREE.LineSegments(geo,new THREE.LineBasicMaterial({color,transparent:opacity<1,opacity}));group.add(line);return line;};
   deposits=make(ds,0x55e7bc,1);travels=make(ts,0x6e9ccc,.24);
   const c=box.getCenter(new THREE.Vector3()),sz=box.getSize(new THREE.Vector3()),span=Math.max(sz.x,sz.y,sz.z,4);
   const grid=new THREE.GridHelper(span*1.3,12,0x4783a6,0x283d51);grid.position.set(c.x,Math.min(0,box.min.y)-.06,c.z);group.add(grid);
   marker=new THREE.Mesh(new THREE.ConeGeometry(span*.018,span*.075,16),new THREE.MeshStandardMaterial({color:0xffbe65,emissive:0x49260a}));marker.rotation.z=Math.PI;group.add(marker);marker.visible=false;marker.userData.height=span*.0375;
   camera.userData.half=span*.82;camera.position.set(c.x+span*1.6,c.y+span*1.35,c.z+span*1.7);camera.lookAt(c);
   canvas.hidden=false;placeholder.hidden=true;render();return true;
  }catch(_){clear('Visualização 3D indisponível neste computador. Controles nativos permanecem disponíveis.');return false;}
 }
 function apply(frame){if(canvas.hidden||!group)return;deposits.geometry.setDrawRange(0,frame.deposits*2);travels.geometry.setDrawRange(0,frame.travels*2);marker.visible=!!frame.marker;if(frame.marker){marker.position.set(frame.marker[0],frame.marker[2]+marker.userData.height,-frame.marker[1]);}canvas.dataset.ackOrdinal=String(frame.ordinal??'');canvas.dataset.deposits=String(frame.deposits);render();}
 return {install,apply,clear,dispose(){disposed=true;observer?.disconnect();releaseGroup();renderer?.dispose();}};
}
export function mountPrintMonitor({root,api,canStart=()=>false}){
 const el=id=>root.querySelector('#'+id),view=buildView(root);
 let alive=true,key='',projection=null,request=null,lastTry=0,installed=false,lastState=null;
 function clear(reason){projection=null;installed=false;view.clear(reason);}
 function drawPath(m){
  const active=['printing','paused','pause_pending','completed','stopping'].includes(m.phase),wanted=active?identityKey(m.identity):'';
  if(wanted!==key){key=wanted;lastTry=0;clear(wanted?'Verificando o arquivo do trabalho…':'Trajetória não disponível para este estado.');el('ipViewNote').textContent='O desenho segue ACK de comandos, não confirma posição real ou deposição.';}
  if(!wanted)return;
  if(projection){const f=frameAt(projection,m.ack);if(installed)view.apply(f);el('ipViewNote').textContent=(projection.sampled?'Percurso amostrado. ':'')+'Trajetória nominal até ACK '+(m.ack??'—')+(f.ordinal!==null?' · marcador no movimento '+f.ordinal:'')+'. Não é posição medida nem prova de extrusão.';return;}
  if(request||Date.now()-lastTry<8000)return;lastTry=Date.now();const token=wanted;
  request=Promise.resolve().then(()=>api('/api/impressao/visualizacao')).then(data=>{if(!alive||key!==token)return;const q=validateProjection(data,m.identity);if(!q){clear(data?.reason||'O arquivo atual não foi confirmado.');return;}projection=q;installed=view.install(q);if(lastState)drawPath(lastState);}).catch(()=>{if(alive&&key===token)clear('Não foi possível verificar o arquivo atual.');}).finally(()=>{request=null;});
 }
 function update(s,fresh=true,busy=false){
  if(!alive)return;const m=printMonitorState(s,fresh,{canStart:canStart()});lastState=m;
  const running=['printing','paused','pause_pending','stopping'].includes(m.phase);for(const id of ['ipProfileStatus','ipReviewProfile'])el(id).hidden=running;root.querySelector('.ipMaterial').hidden=running;
  el('ipMainState').textContent=m.label;el('ipMonitorCanvas').setAttribute('aria-label','Simulação 3D nominal, não posição física');
  el('ipMainNote').textContent=m.note;el('ipMainState').dataset.phase=m.phase;
  el('ipMainFile').textContent=m.identity?.arquivo||'—';el('ipPercent').textContent=m.percent===null?'—':m.percent.toLocaleString('pt-BR',{maximumFractionDigits:1})+'%';
  if(m.percent===null)el('ipMainProgress').removeAttribute('value');else el('ipMainProgress').value=m.percent;
  el('ipETA').textContent=m.eta===null?'—':'~ '+hmsEstimate(m.eta);el('ipElapsed').textContent=m.elapsed===null?'—':'~ '+hmsEstimate(m.elapsed);
  const warnings=[m.error,m.journalWarning,m.thermal&&(m.phase==='error'||m.phase==='cancelled'||m.phase==='completed'||m.phase==='stopping')?m.thermal:null].filter(Boolean);
  el('ipWarnings').textContent=warnings.join(' • ');el('ipWarnings').hidden=!warnings.length;
  for(const [id,enabled] of [['ipImprimir',m.start],['ipPausar',m.pause],['ipContinuar',m.resume],['ipCancelar',m.stop]])el(id).disabled=busy||!enabled;
  // Emergency remains accessible for a connected or uncertain controller; no auto-command.
  el('ipEmerg').disabled=!m.emergency;
  drawPath(m);
  return m;
 }
 return {update,dispose(){alive=false;key='';view.dispose();}};
}
