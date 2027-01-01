const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path'),http=require('node:http');
const {chromium}=require('playwright');
const root=path.resolve(process.env.MESA_CAGE_WEB||path.join(__dirname,'../PROGRAMA/web'));
const MIME={'.html':'text/html','.js':'text/javascript','.mjs':'text/javascript','.css':'text/css','.json':'application/json','.svg':'image/svg+xml','.png':'image/png','.woff2':'font/woff2'};
const server=http.createServer((req,res)=>{
 try{const u=new URL(req.url,'http://127.0.0.1'),f=path.resolve(root,'.'+decodeURIComponent(u.pathname));const real=fs.realpathSync(f);if(!real.startsWith(root+path.sep)||!fs.statSync(real).isFile()||u.pathname.startsWith('/api/'))throw Error('only static fixture');
 res.writeHead(200,{'Content-Type':MIME[path.extname(real)]||'application/octet-stream'});res.end(fs.readFileSync(real));}catch(e){res.writeHead(404);res.end('not found');}
});
const obj='v 0 0 0\nv 20 0 0\nv 20 10 0\nv 0 10 0\nv 0 0 4\nv 20 0 4\nv 20 10 4\nv 0 10 4\nf 1 4 3 2\nf 5 6 7 8\nf 1 2 6 5\nf 2 3 7 6\nf 3 4 8 7\nf 4 1 5 8\n';
const near=(a,b,t=.25)=>assert.ok(Math.abs(a-b)<=t,a+' != '+b);
(async()=>{
 await new Promise(r=>server.listen(0,'127.0.0.1',r));const origin='http://127.0.0.1:'+server.address().port;
 let browser;const errors=[],external=[],checks=[];
 try{
  browser=await chromium.launch({...(process.env.CHROMIUM_PATH?{executablePath:process.env.CHROMIUM_PATH}:{}),headless:true,args:['--no-sandbox','--disable-dev-shm-usage','--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader']});
  const page=await browser.newPage({viewport:{width:1440,height:950}});
  await page.route('**/*',r=>{if(!r.request().url().startsWith(origin+'/')){external.push(r.request().url());return r.abort();}if(new URL(r.request().url()).pathname.startsWith('/api/')){external.push('unexpected API network');return r.abort();}return r.continue();});
  page.on('pageerror',e=>errors.push(String(e)));
  await page.addInitScript(()=>localStorage.setItem('imp3d_tour_visto','1'));
  await page.goto(origin+'/index.html?preview=1');
  await page.waitForFunction(()=>window.MESA3D_READY&&window.IMP3D,{timeout:20000});
  await page.locator('#arquivoEntrada').setInputFiles({name:'synthetic-box.obj',mimeType:'text/plain',buffer:Buffer.from(obj)});
  await page.waitForFunction(()=>IMP3D.S.sel3d&&IMP3D.todosMeshes().length===1);
  await page.locator('[data-gizmo=cage]').click();
  await page.waitForFunction(()=>document.querySelector('#cageReadout')?.textContent.includes('mm'));
  const state=()=>page.evaluate(async()=>{const T=await import('three'),c=await import('./scale-cage.mjs'),m=IMP3D.S.sel3d||IMP3D.todosMeshes()[0];const C=c.captureCage(m,T,document.querySelector('#cageFrame')?.value||'local');return {size:C.size.toArray(),min:C.box.min.toArray(),max:C.box.max.toArray(),pose:m.position.toArray(),indices:[...m.geometry.index.array],verts:[...m.geometry.attributes.position.array],undo:IMP3D.S.desfazer.length,redo:IMP3D.S.refazer.length,readout:document.querySelector('#cageReadout')?.textContent};});
  async function orient(){await page.evaluate(async()=>{const T=await import('three'),m=IMP3D.S.sel3d||IMP3D.todosMeshes()[0],c=new T.Box3().setFromObject(m,true).getCenter(new T.Vector3());IMP3D.camera.position.copy(c).add(new T.Vector3(37,-47,33));IMP3D.controles.target.copy(c);IMP3D.controles.update();IMP3D.pedir();});await page.waitForTimeout(120);}
  async function coords(axis,side,delta){
    return page.evaluate(async({axis,side,delta})=>{const T=await import('three'),c=await import('./scale-cage.mjs'),C=c.captureCage(IMP3D.S.sel3d,T,document.querySelector('#cageFrame').value),H=c.handleDescriptor(C,axis,side),box=document.querySelector('#tela3d').getBoundingClientRect(),camera=IMP3D.camera;
      const screen=p=>{const q=p.clone().project(camera);return{x:box.left+(q.x+1)*box.width/2,y:box.top+(1-q.y)*box.height/2};};return [screen(H.point),screen(H.point.clone().addScaledVector(H.direction,delta))];
    },{axis,side,delta});
  }
  async function drag(axis,side,delta,cancel=false){
    const [a,b]=await coords(axis,side,delta);
    // Ensure DOM overlay not covering the handle location.
    const hit=await page.evaluate(({x,y})=>document.elementFromPoint(x,y)?.id,a);assert.equal(hit,'tela3d');
    await page.mouse.move(a.x,a.y);await page.mouse.down();await page.mouse.move(b.x,b.y,{steps:8});
    if(cancel)await page.keyboard.press('Escape');
    await page.mouse.up();await page.waitForTimeout(100);
  }
  await orient();let before=await state();
  near(before.size[0],20,.001);near(before.size[1],4,.001);near(before.size[2],10,.001);checks.push('native OBJ import + six-face cage activated');
  await drag('x',1,3);let after=await state();near(after.size[0],23);near(after.size[1],before.size[1]);near(after.min[0],before.min[0],.05);assert.equal(after.undo,before.undo+1);assert.deepEqual(after.indices,before.indices);assert.deepEqual(after.verts,before.verts);assert.match(after.readout,/Δ/);checks.push('native pointer drag +X mm/opposite fixed/one undo/topology');
  before=after;await drag('y',-1,2,true);after=await state();assert.deepEqual(after.size,before.size);assert.deepEqual(after.pose,before.pose);assert.equal(after.undo,before.undo);checks.push('native Escape cancels preview without undo');
  // Second side using local axis; independent motion.
  await drag('y',-1,2);after=await state();near(after.size[1],before.size[1]+2);near(after.max[1],before.max[1],.05);near(after.size[0],before.size[0]);checks.push('native negative face anchored');
  const committed=after;await page.keyboard.press('Control+z');await page.waitForTimeout(80);after=await state();near(after.size[1],before.size[1],.01);assert.equal(await page.evaluate(()=>!!IMP3D.S.sel3d),true);checks.push('native undo restores prior dimensions and selection');
  await page.keyboard.press('Control+y');await page.waitForTimeout(80);after=await state();near(after.size[1],committed.size[1],.01);assert.equal(await page.evaluate(()=>!!IMP3D.S.sel3d),true);checks.push('native redo restores committed dimensions and selection');
  await page.evaluate(()=>IMP3D.selecionar(IMP3D.todosMeshes()[0]));await orient();
  await page.locator('#cageUniform').check();before=await state();await drag('x',1,2);after=await state();
  const f=after.size[0]/before.size[0];near(after.size[1],before.size[1]*f,.1);near(after.size[2],before.size[2]*f,.1);checks.push('native uniform toggle preserves proportions');
  await page.locator('#cageUniform').uncheck();await page.locator('#cageFrame').selectOption('world');
  // Rotate with native numeric control; mesh remains on bed via existing path.
  const rz=page.locator('[data-m=rz]');await rz.fill('37');await rz.press('Enter');await page.waitForTimeout(80);await orient();
  before=await state();await drag('x',1,2);after=await state();near(after.size[0],before.size[0]+2);near(after.size[1],before.size[1]);near(after.min[0],before.min[0],.05);assert.deepEqual(after.indices,before.indices);checks.push('world independent axis rotated native UI and topology');
  assert.deepEqual(external,[]);assert.deepEqual(errors,[]);checks.push('no external or hardware requests, no page errors');
  if(process.env.CAGE_SCREENSHOT)await page.screenshot({path:process.env.CAGE_SCREENSHOT,fullPage:true});
  console.log(JSON.stringify({checks,passed:checks.length,last:after,fixtureOnly:true}));
 }finally{if(browser)await browser.close();server.close();}
})().catch(e=>{console.error(e);process.exitCode=1;server.close();});
