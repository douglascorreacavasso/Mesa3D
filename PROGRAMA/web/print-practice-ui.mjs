import {MATERIALS,SURFACES,SOURCES,evaluate,inspectGcode} from './print-practice-core.mjs';
const q=id=>document.getElementById(id);
function mount(){
 const dialog=q('mesaPracticeDialog'); if(!dialog)return;
 const mat=q('mpMaterial'),surface=q('mpSurface'),limitN=q('mpNozzleLimit'),limitB=q('mpBedLimit');
 for(const k of Object.keys(MATERIALS))mat.add(new Option(k==='PA'?'PA / Nylon':k,k));
 for(const [k,v] of Object.entries(SURFACES))surface.add(new Option({pei:'PEI',glass:'Vidro próprio',kapton:'Kapton alta temperatura',painter:'Fita de pintura',damaged:'Tapete rasgado / danificado',paper:'Papel comum / PVC',unknown:'Não identificada'}[k],k));
 surface.value='unknown';
 function update(){const d=evaluate({material:mat.value,surface:surface.value,nozzleLimit:limitN.value,bedLimit:limitB.value});const nodes=[];
 const put=(tag,t)=>{const el=document.createElement(tag);el.textContent=t;nodes.push(el);};
 put('h3',d.material?'Orientação para '+mat.value:'Identifique o material antes de escolher temperatura');
 if(d.material){put('p','Referência genérica: bico '+d.material.nozzle.join('–')+' °C; mesa '+d.material.bed.join('–')+' °C. A etiqueta e os limites reais prevalecem.');if(d.nozzle&&d.bed)put('p','Interseção com os limites informados: bico '+d.nozzle.join('–')+' °C, mesa '+d.bed.join('–')+' °C. Não é uma recomendação automática.');put('p','Preferencial: '+d.material.preferred+'. Alternativas: '+d.material.alternate);put('p',d.material.risk)}
 put('p',d.surface);for(const a of d.alerts)put('p','Atenção: '+a);put('small',d.scope);q('mpResult').replaceChildren(...nodes);}
 for(const el of [mat,surface,limitN,limitB])el.addEventListener('input',update);update();
 for(const id of ['practiceGuide','practiceQuick','practiceGuideConfig'])q(id)?.addEventListener('click',()=>{if(!dialog.open)dialog.showModal()});
 q('mpClose').onclick=()=>dialog.close();
 for(const [name,url] of SOURCES){const a=document.createElement('a');a.href=url;a.target='_blank';a.rel='noopener noreferrer';a.textContent=name;const li=document.createElement('li');li.append(a);q('mpSources').append(li)}
 q('mpGcode').addEventListener('change',async e=>{const f=e.target.files?.[0];if(!f)return;const out=q('mpGcodeResult');try{if(f.size>8e6)throw Error('Limite de 8 MB');const r=inspectGcode(await f.text());out.textContent=['Primeira deposição XY (pode ser purga): '+(r.firstDeposition?.z??'indeterminada')+' mm','Primeira deposição após marcador de camada: '+(r.firstModelLayer?.z??'indeterminada')+' mm','Última deposição: '+(r.lastDeposition?.z??'indeterminada')+' mm','Z final: '+(r.finalZ??'indeterminado')+' mm','Subida após deposição: '+(r.lift??'indeterminada')+' mm','Extrusão parada antes da primeira linha: '+r.primeBeforeFirst+' mm de filamento','Aquecimento final: bico '+(r.heatOff.nozzle?'desligado':'não comprovado')+'; mesa '+(r.heatOff.bed?'desligada':'não comprovado'),r.unknownCommands?'Comandos não interpretados: '+r.unknownCommands:'',r.scope].filter(Boolean).join('\n')}catch(err){out.textContent=err.message}});
 const toggle=q('practiceMore');const modes=q('modos');let expanded=false;
 function mode(){const simple=!!modes?.querySelector('[data-modo="simples"].ativo');document.body.classList.toggle('practice-compact',simple&&!expanded);toggle.hidden=!simple;toggle.setAttribute('aria-expanded',String(!simple||expanded));toggle.textContent=expanded?'Menos ferramentas':'Mais ferramentas';}
 toggle.onclick=()=>{expanded=!expanded;mode()};new MutationObserver(mode).observe(modes,{attributes:true,subtree:true,attributeFilter:['class']});mode();
}
if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',mount,{once:true});else mount();
