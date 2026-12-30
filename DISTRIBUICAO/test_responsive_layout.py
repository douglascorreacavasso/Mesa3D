"""Responsive Mesa3D markup regression, using a real browser and zero hardware/API.
The fixture serves only repository web assets; application scripts are not run.
The continuity script is run because the former ResizeObserver shifted main twice.
Run: python DISTRIBUICAO/test_responsive_layout.py
"""
from pathlib import Path
import json
import mimetypes
import os
import re
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1] / 'PROGRAMA' / 'web'
VIEWPORTS = ((900, 600), (1100, 700), (1180, 666), (1384, 772),
             (1400, 866), (1920, 1046), (1920, 1200), (640, 720))

GEOMETRY = r"""
() => {
  const q = s => document.querySelector(s);
  const bounds = e => e.getBoundingClientRect();
  const inside = (e, box) => {
    const a = bounds(e), b = bounds(box);
    return a.width > 0 && a.height > 0 && a.x >= b.x - 1 &&
      a.y >= b.y - 1 && a.right <= b.right + 1 && a.bottom <= b.bottom + 1;
  };
  const reachable = (e, parent) => {
    e.scrollIntoView({block:'nearest',inline:'nearest'});
    if (!inside(e, parent) || !inside(e, document.body)) return false;
    const r = bounds(e), target = document.elementFromPoint(r.x + r.width / 2, r.y + r.height / 2);
    return !!target && (target === e || e.contains(target));
  };
  const visible = e => e.getClientRects().length > 0;
  const name = e => e.id || e.title || e.getAttribute('aria-label') || e.textContent.trim();
  const toolbar = [];
  for (const selector of ['#abas button','#modos button','#topoDir>*',
                          '#barraTopo button','#barraGizmos button','#barraVista button']) {
    for (const e of document.querySelectorAll(selector)) {
      if (!visible(e)) continue;
      const parent = e.closest('#abas,#modos,#topoDir,.barra');
      toolbar.push({id:name(e),initial:inside(e,parent)&&inside(e,document.body),
                    reachable:reachable(e,parent)});
    }
  }
  const side=q('#lateral'), m=q('#motorFatiar'), f=q('#btFatiar'), topo=q('#topo'), main=q('main');
  const detector=q('#detectorImpressora');
  const headerEnd=bounds(topo).bottom;
  const detectorIntegrated=!!detector&&detector.parentElement?.id==='topoDir'&&inside(detector,topo)&&q('#mdDetectPopover')?.hidden;
  const result={toolbar,detectorIntegrated, headerHeight:bounds(topo).height, viewHeight:bounds(q('#vista')).height,
    gap:bounds(main).top-headerEnd, headerTop:bounds(topo).top,
    motorInitial:inside(m,side), fatiarInitial:inside(f,side),
    upperToolbarBottom:bounds(q('#barraTopo')).bottom,
    leftToolbarTop:bounds(q('#barraGizmos')).top};
  // Stress the complete scroll path, including advanced expandable blocks.
  for (const id of ['#blocoManip','#blocoInfo','#blocoFatiado','#infillLocal','#suporteLocal']) {
    const node=q(id); node.hidden=false; if (node.tagName === 'DETAILS') node.open=true;
  }
  const tbody=q('#listaObj tbody');
  for(let i=0;i<25;i++){
    const tr=document.createElement('tr');
    const td=document.createElement('td');td.textContent='Objeto longo '+i;
    const actions=document.createElement('td'), btn=document.createElement('button');
    btn.textContent='Editar';actions.append(btn);tr.append(td,actions);tbody.append(tr);
  }
  const controls=[...side.querySelectorAll('button,select,input')].filter(visible);
  result.sideControlCount=controls.length;
  result.sideUnreachable=controls.filter(e=>!reachable(e,side)).map(name);
  result.sideScroll=side.scrollTop;
  result.rootScroll=[document.documentElement.scrollTop,document.body.scrollTop];
  result.headerAfter=bounds(topo).top;
  return result;
}
"""

def run(root=ROOT, *, css_override=None, html_override=None, continuity_override=None, screenshots=None):
    root=Path(root).resolve()
    html=html_override if html_override is not None else (root/'index.html').read_text(encoding='utf-8')
    css=css_override if css_override is not None else (root/'estilo.css').read_text(encoding='utf-8')
    continuity=continuity_override if continuity_override is not None else (root/'continuidade.js').read_text(encoding='utf-8')
    # No external script executes, no server listens to a real port, no print actions.
    html=re.sub(r'<script\b[^>]*>.*?</script\s*>','',html,flags=re.S|re.I)

    if screenshots:
        Path(screenshots).mkdir(parents=True,exist_ok=True)
    with sync_playwright() as pw:
        b=pw.chromium.launch(headless=True,args=['--disable-gpu','--disable-background-networking','--disable-extensions'])
        try:
            for w,h in VIEWPORTS:
                for extra_strip in (False,True):
                    fixture=html
                    # Exercise the compact connected-status badge without adding a row.
                    if extra_strip:
                        fixture=fixture.replace('<body>','<body data-native-modes="1">',1)
                        fixture=fixture.replace('<span id="mdDetectBadge" aria-hidden="true" hidden></span>','<span id="mdDetectBadge" aria-hidden="true">COM7</span>',1)
                    page=b.new_page(viewport={'width':w,'height':h},device_scale_factor=1)
                    def handler(route):
                        parsed=urlparse(route.request.url)
                        if parsed.netloc != 'mesa-layout.test':
                            return route.fulfill(status=403,body='')
                        name=parsed.path.lstrip('/')
                        if name in ('','index.html'):
                            return route.fulfill(status=200,content_type='text/html',body=fixture)
                        if name=='estilo.css':
                            return route.fulfill(status=200,content_type='text/css',body=css)
                        f=(root/name).resolve()
                        if f.is_relative_to(root) and f.is_file() and f.suffix.lower() not in ('.js','.mjs'):
                            return route.fulfill(status=200,content_type=mimetypes.guess_type(f.name)[0] or 'application/octet-stream',body=f.read_bytes())
                        return route.fulfill(status=404,body='')
                    page.route('**/*',handler)
                    try:
                        page.goto('http://mesa-layout.test/',wait_until='domcontentloaded')
                        page.add_script_tag(content=continuity)
                        page.evaluate("() => new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(done)))")
                        if screenshots and not extra_strip:
                            page.screenshot(path=Path(screenshots)/f'layout-{w}x{h}.png')
                        result=page.evaluate(GEOMETRY)
                        assert page.locator('#modos').is_visible() != extra_strip
                        toggle=page.locator('#btPainel')
                        assert toggle.is_visible() and toggle.inner_text()=='←'
                        toggle.click(); assert toggle.inner_text()=='→' and not page.locator('#lateral').is_visible()
                        toggle.click(); assert toggle.inner_text()=='←' and page.locator('#lateral').is_visible()
                        if screenshots and not extra_strip:
                            page.screenshot(path=Path(screenshots)/f'layout-{w}x{h}-fim.png')
                        tag=f'{w}x{h} connected_badge={extra_strip}'
                        missing=[t['id'] for t in result['toolbar'] if not t['reachable']]
                        clipped=[t['id'] for t in result['toolbar'] if not t['initial']]
                        assert result['detectorIntegrated'], (tag,'detecção fora da barra ou popover aberto')
                        assert abs(result['gap']) <= 1, (tag, 'espaco indevido topo/main',result['gap'])
                        assert result['headerTop']==0 and result['headerAfter']==0 and result['rootScroll']==[0,0], (tag,'scroll raiz',result)
                        assert not missing, (tag,'ferramenta inalcançável',missing)
                        assert not result['sideUnreachable'], (tag,'controle lateral inalcançável',result['sideUnreachable'])
                        assert result['sideScroll']>0, (tag,'fixture nao provocou scroll lateral')
                        assert result['motorInitial'], (tag,'motor oculto na entrada')
                        if w>=900:
                            assert result['fatiarInitial'], (tag,'fatiar oculto na entrada')
                            assert not clipped, (tag,'ferramentas cortadas',clipped)
                        assert result['upperToolbarBottom'] <= result['leftToolbarTop']+1, (tag,'barras sobrepostas')
                        print(json.dumps({'viewport':tag,'headerH':result['headerHeight'],'viewH':result['viewHeight'],
                            'toolbar':len(result['toolbar']),'clipped':len(clipped),'sideControls':result['sideControlCount'],
                            'sideScroll':result['sideScroll'],'gap':result['gap'],'motorInitial':result['motorInitial']},ensure_ascii=False),flush=True)
                    finally:
                        page.close()
        finally:
            b.close()

if __name__=='__main__':
    run(screenshots=os.environ.get('MESA_LAYOUT_SHOTS'))
