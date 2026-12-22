// Mesa 3D · tela das ferramentas de G-code (usa gcode-ferramentas.mjs)
import * as G from './gcode-ferramentas.mjs';
const $ = id => document.getElementById(id);
const el = (t, txt, cls) => { const e = document.createElement(t); if (txt != null) e.textContent = txt; if (cls) e.className = cls; return e; };
const hms = s => { if (s == null) return '—'; s = Math.round(s); return Math.floor(s / 3600) + 'h ' + String(Math.floor(s % 3600 / 60)).padStart(2, '0') + 'm ' + String(s % 60).padStart(2, '0') + 's'; };
const cfg = () => ({ diametro: +$('diam').value || 1.75, densidade: +$('dens').value || 1.24, rapido: +$('rapido').value || 5000, limite: +$('limite').value || 15 });
let texto = '', nome = 'arquivo.gcode';
// arquivos acima de 2 MB: análise num Web Worker (a tela não trava); se o navegador não deixar, roda aqui mesmo
let trabalhador = null, seq = 0;
function analisar(texto, c) {
  const local = () => ({ s: G.estatisticas(texto, c), est: G.estimativaFatiador(texto), id: G.identificar(texto), fl: G.picoFluxo(texto, c), es: G.estrutura(texto), v: G.validar(texto), mins: G.miniaturas(texto) });
  if (texto.length < 2e6 || typeof Worker === 'undefined') return Promise.resolve(local());
  try { trabalhador = trabalhador || new Worker(new URL('./gcode-ferramentas-worker.mjs', import.meta.url), { type: 'module' }); } catch { return Promise.resolve(local()); }
  const id = ++seq;
  return new Promise((ok, no) => { const f = e => { if (e.data.id !== id) return; trabalhador.removeEventListener('message', f); e.data.ok ? ok(e.data.r) : no(new Error(e.data.erro)); }; trabalhador.addEventListener('message', f); trabalhador.postMessage({ id, texto, cfg: c }); });
}

function baixar(conteudo, nomeArq, tipo = 'text/plain') { const a = el('a'); a.href = URL.createObjectURL(new Blob([conteudo], { type: tipo })); a.download = nomeArq; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 5000); }
function cartao(host, rotulo, valor) { const k = el('div', null, 'k'); k.append(el('small', rotulo), el('b', valor == null || valor === '' ? '—' : String(valor))); host.append(k); }
async function lerArquivo(f) {
  if (/\.3mf$/i.test(f.name)) {
    const r = await G.ler3MF(await f.arrayBuffer());
    if (!r.gcodes.length) throw new Error('Este 3MF não tem G-code fatiado (exporte "plate sliced file" no fatiador).');
    return { texto: r.gcodes[0].texto, extra: r };
  }
  return { texto: await f.text(), extra: null };
}
$('arquivo').onchange = async () => {
  const f = $('arquivo').files[0]; if (!f) return;
  $('estado').textContent = 'Lendo ' + f.name + '…';
  try { const r = await lerArquivo(f); texto = r.texto; nome = f.name.replace(/\.3mf$/i, '.gcode'); $('nomeArq').textContent = f.name + (r.extra ? ' · 3MF com ' + r.extra.gcodes.length + ' placa(s)' : ''); const pl = $('placa'); pl.replaceChildren(); pl.hidden = !(r.extra && r.extra.gcodes.length > 1); if (r.extra) r.extra.gcodes.forEach((g, i) => pl.append(Object.assign(el('option', 'Placa ' + (i + 1) + ' · ' + g.nome.split('/').pop()), { value: i }))); placas = r.extra; $('estado').textContent = texto.length >= 2e6 ? 'Analisando ' + (texto.length / 1048576).toFixed(1) + ' MB fora da tela…' : ''; await tudo(r.extra); $('estado').textContent = ''; }
  catch (e) { $('estado').textContent = '✖ ' + e.message; }
};
for (const id of ['diam', 'dens', 'rapido', 'limite']) $(id).onchange = () => texto && tudo(null);
// placas de um 3MF (equivalente ao seletor de placa do 3MF G-code Preview)
let placas = null; $('placa').onchange = async () => { if (!placas) return; texto = placas.gcodes[+$('placa').value].texto; await tudo(placas); };
// retomar da camada (equivalente ao "Resume from a layer" do Zovo)
$('bRetomar').onclick = () => { if (!texto) return; try { const r = G.retomarDaCamada(texto, +$('rZ').value, { levantar: +$('rLev').value || 5 }); baixar(r.texto, nome.replace(/\.\w+$/, '') + '_retomar_Z' + r.z + '.gcode'); $('rInfo').textContent = '✔ Começa na linha ' + r.linha + ' do original (Z ' + r.z + '). ' + r.avisos.join(' ') + ' Confira antes: o Z não faz home; a peça precisa estar presa na mesa.'; } catch (e) { $('rInfo').textContent = '✖ ' + e.message; } };
async function tudo(extra) {
  const c = cfg();
  const A = await analisar(texto, c);
  for (const s of ['secId', 'secStats', 'secVista', 'secRetomar', 'secFluxo', 'secEstr', 'secEdit']) $(s).hidden = false;
  // identificação
  const id = A.id, est = A.est, host = $('ident'); host.replaceChildren();
  cartao(host, 'Programa', id.fatiador ? id.fatiador + (id.versao ? ' ' + id.versao : '') : 'não identificado');
  cartao(host, 'Máquina', id.maquina); cartao(host, 'Firmware / flavor', id.firmware); cartao(host, 'Sinais', id.sinais.join(' · ') || '—');
  // estatísticas
  const s = A.s, st = $('stats'); st.replaceChildren();
  let acel = null;
  if (id.maquina.startsWith('impressão') && texto.length < 60e6) { try { const V = await import('./gcode.js'); acel = V.ler(texto).total; } catch { acel = null; } }
  cartao(st, 'Tempo com aceleração (planejador do Mesa 3D)', acel != null ? hms(acel) : '—');
  cartao(st, 'Tempo só pelo avanço F', hms(s.tempo_s)); cartao(st, 'Estimativa do fatiador', est ? hms(est.segundos) + ' (' + est.origem + ')' : '—');
  cartao(st, 'Camadas', s.camadas); cartao(st, 'Filamento', s.filamento_m + ' m · ' + s.filamento_g + ' g');
  cartao(st, 'Tamanho X×Y×Z (mm)', s.tamanho.map(v => v ?? '—').join(' × ')); cartao(st, 'Movimentos / arcos', s.movimentos + ' / ' + s.arcos);
  cartao(st, 'Corte/plástico (mm)', s.corte_mm); cartao(st, 'Deslocamento (mm)', s.viagem_mm || s.rapidos_mm); cartao(st, 'Retrações', s.retracoes);
  cartao(st, 'Avanço F (mm/min)', s.feed.every(v => v == null) ? '—' : s.feed.join('–')); cartao(st, 'Fuso S (rpm)', s.fuso.every(v => v == null) ? '—' : s.fuso.join('–'));
  cartao(st, 'Bico / mesa (°C)', (Math.max(0, ...s.bico) || '—') + ' / ' + (Math.max(0, ...s.mesa) || '—')); cartao(st, 'Ciclos de furação', s.ciclos);
  const fe = $('ferr'); fe.replaceChildren();
  if (Object.keys(s.ferramentas).length) { const tb = el('table'); tb.append(el('tr')); tb.firstChild.append(el('th', 'Ferramenta'), el('th', 'Descrição')); for (const [k, v] of Object.entries(s.ferramentas)) { const tr = el('tr'); tr.append(el('td', k), el('td', v || '—')); tb.append(tr); } fe.append(el('h3', 'Tabela de ferramentas'), tb); }
  // miniaturas (G-code e 3MF)
  const th = $('thumbs'); th.replaceChildren(); const mins = A.mins;
  for (const m of mins) { const img = el('img'); img.src = 'data:image/' + (m.formato === 'jpg' ? 'jpeg' : m.formato === 'qoi' ? 'qoi' : 'png') + ';base64,' + m.base64; img.title = m.largura + '×' + m.altura + ' ' + m.formato.toUpperCase() + (m.ok ? '' : ' (tamanho não confere)'); th.append(img); }
  if (extra) for (const m of extra.miniaturas) { const img = el('img'); img.src = URL.createObjectURL(new Blob([m.bytes])); img.title = m.nome; th.append(img); }
  $('secThumb').hidden = !th.childElementCount;
  // fluxo
  const fl = A.fl, fh = $('fluxo'); fh.replaceChildren();
  fh.append(el('p', 'Pico: ' + fl.pico.toFixed(1) + ' mm³/s (limite ' + fl.limite + ')', fl.pico > fl.limite ? 'ruim' : 'bom'));
  const tt = el('table'); tt.append(el('tr')); tt.firstChild.append(el('th', 'Tipo'), el('th', 'Pico mm³/s'));
  for (const [k, v] of Object.entries(fl.porTipo).sort((a, b) => b[1] - a[1])) { const tr = el('tr'); tr.append(el('td', k), el('td', v, v > fl.limite ? 'ruim' : '')); tt.append(tr); }
  fh.append(tt); if (fl.acima.length) fh.append(el('pre', fl.acima.slice(0, 20).map(a => 'linha ' + a.linha + ' · camada ' + a.camada + ' · ' + a.tipo + ' · ' + a.fluxo + ' mm³/s').join('\n')));
  // estrutura
  const es = A.es, eh = $('estr'); eh.replaceChildren();
  const rot = { programa: 'programa(s)', ferramenta: 'ferramenta(s)', operacao: 'operação(ões) CAM', camada: 'camada(s)' };
  const resumo = Object.keys(rot).map(k => es.filter(x => x.tipo === k).length + ' ' + rot[k]).join(' · ');
  eh.append(el('p', resumo), el('pre', es.filter(x => x.tipo !== 'camada').concat(es.filter(x => x.tipo === 'camada').slice(0, 5)).slice(0, 200).map(x => 'linha ' + x.linha + ' · ' + x.nome).join('\n') || '—'));
  // validação
  const v = A.v, vh = $('valid'); vh.replaceChildren();
  const porTipo = {}; for (const p of v) porTipo[p.msg] = (porTipo[p.msg] || 0) + 1;
  vh.append(el('p', v.length ? v.length + ' problema(s): ' + Object.entries(porTipo).map(([k, n]) => k + ' (' + n + ')').join(' · ') : '✔ Nenhum problema de escrita encontrado.', v.length ? 'ruim' : 'bom'));
  desenhar(s);
}
// vista de cima simples (canvas 2D) com arcos expandidos e régua de camadas
let camadasZ = [];
function desenhar() {
  const g = G.expandirArcos(texto, 0.5, true), cv = $('vista'), ctx = cv.getContext('2d');
  const segs = [], autoCnc = !/^\s*G0?1\b[^;\n]*\bE-?[\d.]/m.test(g), cnc = $('vLer').value === 'cnc' ? true : $('vLer').value === 'impressora' ? false : autoCnc; let x = 0, y = 0, z = 0, e = 0, rel = false, eRel = false, orig = 0, f = 0, ferr = 0;
  for (const l of g.split('\n')) {
    const mk = /;@L(\d+)/.exec(l); orig = mk ? +mk[1] : orig + 1;
    const c = l.split(';')[0].replace(/\([^)]*\)/g, '').toUpperCase(); if (!c.trim()) continue;
    if (/\bG91\b/.test(c)) rel = true; if (/\bG90\b/.test(c)) rel = false; if (/\bM83\b/.test(c)) eRel = true; if (/\bM82\b/.test(c)) eRel = false;
    if (/\bG92\b/.test(c)) { const m = /E(-?[\d.]+)/.exec(c); if (m) e = +m[1]; continue; }
    { const mt = /\bT(\d+)/.exec(c); if (mt) ferr = +mt[1]; const mf = /\bF([\d.]+)/.exec(c); if (mf) f = +mf[1]; }
    if (!/\bG0?[01]\b/.test(c)) continue;
    const v = k => { const m = new RegExp(k + '(-?[\\d.]+)').exec(c); return m ? +m[1] : null; };
    const nx = v('X') != null ? (rel ? x + v('X') : v('X')) : x, ny = v('Y') != null ? (rel ? y + v('Y') : v('Y')) : y, nz = v('Z') != null ? (rel ? z + v('Z') : v('Z')) : z;
    let de = 0; if (v('E') != null) { de = eRel ? v('E') : v('E') - e; e = eRel ? e + v('E') : v('E'); }
    if (nx !== x || ny !== y) segs.push([x, y, nx, ny, nz, cnc ? /\bG0?1\b/.test(c) : de > 0, orig, f, ferr]);
    x = nx; y = ny; z = nz;
  }
  camadasZ = [...new Set(segs.filter(s => s[5]).map(s => Math.round(s[4] * 1000) / 1000))].sort((a, b) => a - b);
  const r = $('camada'); r.max = Math.max(0, camadasZ.length - 1); if (+r.value > +r.max || +r.value === 0) r.value = r.max;
  vista = { segs, ate: null, escala: null };
  const pinta = () => {
    const ate = camadasZ[+r.value] ?? Infinity; $('camadaTxt').textContent = camadasZ.length ? (+r.value + 1) + '/' + camadasZ.length + ' (Z ' + ate + ')' : '';
    const limite = tocando || pausadoNoMeio ? passoAtual : segs.length;
    const so = $('vSo').checked, desl = $('vDesl').checked;
    const vis = segs.slice(0, limite).filter(s => (so ? Math.abs(s[4] - ate) < 1e-6 : s[4] <= ate + 1e-6) && (desl || s[5])); if (!vis.length) { ctx.clearRect(0, 0, cv.width, cv.height); return; }
    let a = Infinity, b = Infinity, c2 = -Infinity, d = -Infinity; for (const s of segs) { a = Math.min(a, s[0], s[2]); b = Math.min(b, s[1], s[3]); c2 = Math.max(c2, s[0], s[2]); d = Math.max(d, s[1], s[3]); }
    const k = Math.min((cv.width - 40) / Math.max(c2 - a, 1e-6), (cv.height - 40) / Math.max(d - b, 1e-6)) * zoomV, X = v => 20 + (v - a) * k + panV[0], Y = v => cv.height - 20 - (v - b) * k + panV[1];
    let fMax = 1, zMax = 1e-6; for (const s of segs) { if ((s[7] || 0) > fMax) fMax = s[7]; if (s[4] > zMax) zMax = s[4]; } const modo = $('vCor').value;
    vista.escala = { a, b, k, h: cv.height, ate, pan: panV.slice() };
    ctx.clearRect(0, 0, cv.width, cv.height); ctx.lineWidth = 1;
    for (const s of vis) {
      const i = camadasZ.indexOf(Math.round(s[4] * 1000) / 1000), atual = Math.abs(s[4] - ate) < 1e-6;
      ctx.setLineDash(s[5] ? [] : [3, 4]);
      const corCamada = atual ? '#38ff9c' : 'hsl(' + (200 - 160 * (i / Math.max(1, camadasZ.length - 1))) + ',80%,' + (atual ? 60 : 38) + '%)';
      const cor = modo === 'velocidade' ? 'hsl(' + (240 - 240 * Math.min(1, (s[7] || 0) / fMax)) + ',90%,55%)' : modo === 'altura' ? 'hsl(' + (240 - 240 * s[4] / zMax) + ',85%,55%)' : modo === 'ferramenta' ? ['#38ff9c', '#ff9f43', '#54a0ff', '#ff6b81', '#feca57', '#c56cf0'][s[8] % 6] : modo === 'tipo' ? (s[5] ? '#ffb22e' : '#7f8fa6') : corCamada;
      ctx.strokeStyle = s[5] ? cor : 'rgba(150,170,190,.35)';
      ctx.beginPath(); ctx.moveTo(X(s[0]), Y(s[1])); ctx.lineTo(X(s[2]), Y(s[3])); ctx.stroke();
    }
    ctx.setLineDash([]);
    if (marcado) { ctx.strokeStyle = '#ffffff'; ctx.lineWidth = 3; ctx.beginPath(); ctx.moveTo(X(marcado[0]), Y(marcado[1])); ctx.lineTo(X(marcado[2]), Y(marcado[3])); ctx.stroke(); ctx.lineWidth = 1; }
    if (tocando && vis.length) { const s = vis[vis.length - 1]; ctx.fillStyle = '#ff5c5c'; ctx.beginPath(); ctx.arc(X(s[2]), Y(s[3]), 4, 0, 7); ctx.fill(); }
  };
  repintar = pinta;
  r.oninput = pinta; pinta();
}
// ações da vista (mimetizadas das extensões: reproduzir a impressão, captura de tela, clicar no movimento → linha do G-code)
let vista = null, repintar = () => {}, tocando = false, passoAtual = 0, timer = null, marcado = null;
let zoomV = 1, panV = [0, 0], pausadoNoMeio = false;
for (const id of ['vCor', 'vSo', 'vDesl']) $(id).onchange = () => repintar();
$('vLer').onchange = () => { if (texto) desenhar(); };
$('vZoomMais').onclick = () => { zoomV = Math.min(40, zoomV * 1.4); repintar(); };
$('vZoomMenos').onclick = () => { zoomV = Math.max(0.2, zoomV / 1.4); repintar(); };
$('vAjustar').onclick = () => { zoomV = 1; panV = [0, 0]; repintar(); };
$('vista').addEventListener('wheel', ev => { ev.preventDefault(); zoomV = Math.min(40, Math.max(0.2, zoomV * (ev.deltaY < 0 ? 1.15 : 1 / 1.15))); repintar(); }, { passive: false });
{ let arr = null; $('vista').addEventListener('mousedown', ev => { if (ev.button === 1 || ev.shiftKey) arr = [ev.clientX, ev.clientY]; }); addEventListener('mousemove', ev => { if (!arr) return; panV[0] += ev.clientX - arr[0]; panV[1] += ev.clientY - arr[1]; arr = [ev.clientX, ev.clientY]; repintar(); }); addEventListener('mouseup', () => { arr = null; }); $('vista').addEventListener('dblclick', () => $('vAjustar').click()); }
$('vBusca').oninput = () => { if (!vista) return; pausadoNoMeio = true; if (tocando) $('vPlay').click(); passoAtual = Math.round(+$('vBusca').value / 1000 * vista.segs.length); const s = vista.segs[Math.max(0, passoAtual - 1)]; $('vInfo').textContent = s ? 'linha ' + s[6] + ' · Z ' + s[4] + ' · ' + Math.round(100 * passoAtual / vista.segs.length) + '%' : ''; repintar(); };
$('vRelatorio').onclick = () => { if (!texto) return; baixar('\ufeff' + G.resumoCSV([{ nome, texto }], cfg()), nome.replace(/\.\w+$/, '') + '_relatorio.csv', 'text/csv'); };
$('vRecarregar').onclick = () => { const i = $('arquivo'); if (i && i.files && i.files[0]) i.dispatchEvent(new Event('change')); };
$('vPlay').onclick = () => {
  if (!vista) return;
  if (tocando) { tocando = false; clearInterval(timer); $('vPlay').textContent = '▶ Reproduzir'; repintar(); return; }
  tocando = true; if (!pausadoNoMeio || passoAtual >= vista.segs.length) passoAtual = 0; pausadoNoMeio = false; $('camada').value = $('camada').max; $('vPlay').textContent = '⏸ Pausar';
  const vel = () => Math.max(1, Math.round(vista.segs.length / (40 * (+$('vVel').value || 1) ** -1 * 25)));
  timer = setInterval(() => { passoAtual += vel(); if (passoAtual >= vista.segs.length) { passoAtual = vista.segs.length; tocando = false; clearInterval(timer); $('vPlay').textContent = '▶ Reproduzir'; } const s = vista.segs[Math.max(0, passoAtual - 1)]; $('vInfo').textContent = s ? 'linha ' + s[6] + ' · Z ' + s[4] + ' · ' + Math.round(100 * passoAtual / vista.segs.length) + '%' : ''; $('vBusca').value = Math.round(1000 * passoAtual / vista.segs.length); repintar(); }, 40);
};
$('vFoto').onclick = () => { const a = el('a'); a.href = $('vista').toDataURL('image/png'); a.download = nome.replace(/\.\w+$/, '') + '_vista.png'; a.click(); };
$('vista').onclick = ev => {
  if (!vista || !vista.escala) return;
  const cv = $('vista'), rc = cv.getBoundingClientRect(), px = (ev.clientX - rc.left) * cv.width / rc.width, py = (ev.clientY - rc.top) * cv.height / rc.height;
  const { a, b, k, h, ate } = vista.escala, mx = (px - 20) / k + a, my = (h - 20 - py) / k + b;
  let best = null, bd = Infinity;
  for (const s of vista.segs) { if (s[4] > ate + 1e-6) continue; const dx = s[2] - s[0], dy = s[3] - s[1], L = dx * dx + dy * dy || 1e-9, t = Math.max(0, Math.min(1, ((mx - s[0]) * dx + (my - s[1]) * dy) / L)), d = Math.hypot(s[0] + t * dx - mx, s[1] + t * dy - my); if (d < bd) { bd = d; best = s; } }
  if (!best || bd * k > 12) { marcado = null; $('vInfo').textContent = 'Clique perto de um movimento.'; repintar(); return; }
  marcado = best; const linha = texto.split('\n')[best[6] - 1] || '', ex = G.explicar(linha);
  $('vInfo').textContent = 'linha ' + best[6] + ': ' + linha.trim() + '  →  ' + ex.comandos.map(c => c.codigo + ' — ' + c.texto).join(' | ');
  repintar();
};
// edição
const salvar = (novo, sufixo, info) => { baixar(novo, nome.replace(/(\.\w+)?$/, '_' + sufixo + '$1'), 'text/plain'); $('editInfo').textContent = info + ' Arquivo salvo como cópia (o original não muda).'; };
$('bCorrigir').onclick = () => { const antes = G.validar(texto).length, novo = G.corrigir(texto); salvar(novo, 'corrigido', antes + ' problema(s) → ' + G.validar(novo).length + '.'); };
$('bFormatar').onclick = () => salvar(G.formatarSeguro(texto), 'formatado', 'Formatado (maiúsculas e um espaço entre palavras).');
$('bRenum').onclick = () => salvar(G.renumerar(texto, 10, 10), 'renumerado', 'Linhas renumeradas N10, N20…');
$('bSemN').onclick = () => salvar(G.removerN(texto), 'semN', 'Números de linha removidos.');
$('bTransf').onclick = () => salvar(G.transformar(texto, { dx: +$('tx').value, dy: +$('ty').value, dz: +$('tz').value, escala: +$('te').value || 1, graus: +$('tg').value, espelharX: $('mx').checked, espelharY: $('my').checked }), 'transformado', 'Transformação aplicada (absoluto; arcos acompanham).');
$('bArcos').onclick = () => salvar(G.expandirArcos(texto), 'sem_arcos', 'Arcos G2/G3 trocados por segmentos G1 de 0,5 mm.');
// explicar
$('linha').oninput = () => { const r = G.explicar($('linha').value), h = $('explica'); h.replaceChildren(); for (const c of r.comandos) h.append(el('p', c.codigo + ' — ' + c.texto)); const ps = Object.entries(r.parametros).map(([k, v]) => k + '=' + v).join(' '); if (ps) h.append(el('small', 'Parâmetros: ' + ps)); };
// comparar
async function cmp() {
  const a = $('cmpA').files[0], b = $('cmpB').files[0]; if (!a || !b) return;
  const [ta, tb] = [(await lerArquivo(a)).texto, (await lerArquivo(b)).texto], r = G.comparar(ta, tb, cfg()), h = $('cmp'); h.replaceChildren();
  h.append(el('p', 'Hash A ' + r.hashA + ' · B ' + r.hashB + ' · comandos ' + (r.comandosIguais ? 'IGUAIS (só comentários mudam)' : 'diferentes') + ' · ' + (r.fatiadorA || '?') + ' × ' + (r.fatiadorB || '?')));
  const tbl = el('table'); tbl.append(el('tr')); tbl.firstChild.append(el('th', 'Campo'), el('th', a.name), el('th', b.name), el('th', 'Diferença'));
  for (const d of r.diferencas) { const tr = el('tr'); tr.append(el('td', d.campo), el('td', d.a), el('td', d.b), el('td', d.delta)); tbl.append(tr); }
  h.append(tbl);
  if (r.configuracoes.length) h.append(el('pre', 'Configurações diferentes do fatiador:\n' + r.configuracoes.map(c => c.chave + ': ' + c.a + ' → ' + c.b).join('\n')));
}
$('cmpA').onchange = cmp; $('cmpB').onchange = cmp;
// CSV
$('varios').onchange = async () => {
  const fs = [...$('varios').files]; if (!fs.length) return;
  const arquivos = []; for (const f of fs) arquivos.push({ nome: f.name, texto: await f.text() });
  baixar('\ufeff' + G.resumoCSV(arquivos, cfg()), 'resumo_gcode.csv', 'text/csv'); $('csvInfo').textContent = fs.length + ' arquivo(s) resumidos em resumo_gcode.csv (abre no Excel).';
};
