// Impressora 3D · malha.js (Claude, 07/12/2026): ler STL/OBJ, informações da peça (volume, faces, erros), dividir em objetos e cortar.
// Tudo em mm, Z para cima (como a mesa da impressora e o PrusaSlicer).
import * as THREE from 'three';

// ---------------------------------------------------------------- leitura
// 07/12: aceita arquivo estragado (pedido do doug: "reparo de arquivos corrompidos"): STL binário cortado no meio ou com a
// contagem errada lê os triângulos inteiros que existirem; números inválidos (NaN, infinito, absurdos) são descartados.
// O que foi achado fica em lerSTL.ultimo (o painel de reparo mostra).
export function lerSTL(buf) {
  const dv = new DataView(buf);
  const n = buf.byteLength >= 84 ? dv.getUint32(80, true) : 0;
  const cabe = buf.byteLength >= 84 ? Math.floor((buf.byteLength - 84) / 50) : 0;
  const cabeca = new TextDecoder().decode(new Uint8Array(buf, 0, Math.min(buf.byteLength, 512)));
  const pareceTexto = /^\s*solid/.test(cabeca) && /facet|vertex/.test(cabeca);
  const binario = !pareceTexto && cabe > 0;
  const aviso = [];
  let pos;
  if (binario) {
    const usar = Math.min(n || cabe, cabe);
    if (n !== cabe) aviso.push(`o arquivo diz ${n} triângulos, mas cabem ${cabe}: li ${usar}`);
    const lista = [];
    let ruins = 0;
    for (let i = 0; i < usar; i++) {
      const o = 84 + i * 50 + 12, t = [];
      for (let k = 0; k < 9; k++) t.push(dv.getFloat32(o + k * 4, true));
      if (t.every(x => Number.isFinite(x) && Math.abs(x) < 1e5)) lista.push(...t); else ruins++;
    }
    if (ruins) aviso.push(`${ruins} triângulos com números estragados foram tirados`);
    pos = new Float32Array(lista);
  } else {
    const txt = new TextDecoder().decode(buf);
    const nums = [];
    const re = /vertex\s+([-+\d.eE]+)\s+([-+\d.eE]+)\s+([-+\d.eE]+)/g;
    let m;
    while ((m = re.exec(txt))) nums.push(+m[1], +m[2], +m[3]);
    const inteiros = nums.length - (nums.length % 9);
    if (inteiros < nums.length) aviso.push('o texto acaba no meio de um triângulo: o pedaço solto foi tirado');
    const lista = [];
    let ruins = 0;
    for (let i = 0; i < inteiros; i += 9) {
      const t = nums.slice(i, i + 9);
      if (t.every(x => Number.isFinite(x) && Math.abs(x) < 1e5)) lista.push(...t); else ruins++;
    }
    if (ruins) aviso.push(`${ruins} triângulos com números estragados foram tirados`);
    pos = new Float32Array(lista);
  }
  if (!pos.length) throw new Error('STL sem nenhum triângulo que dê para ler');
  lerSTL.ultimo = aviso;
  return soldar(pos);
}

export function lerOBJ(txt) {
  const vs = [], tri = [];
  for (const linha of txt.split(/\r?\n/)) {
    const p = linha.trim().split(/\s+/);
    if (p[0] === 'v') vs.push([+p[1], +p[2], +p[3]]);
    else if (p[0] === 'f') {
      const id = p.slice(1).map(s => { const k = parseInt(s.split('/')[0], 10); return k < 0 ? vs.length + k : k - 1; });
      for (let i = 1; i + 1 < id.length; i++) tri.push(id[0], id[i], id[i + 1]);
    }
  }
  if (!tri.length) throw new Error('OBJ sem faces');
  // OBJ costuma vir com Y para cima: deita para Z para cima (igual ao PrusaSlicer faz ao importar)
  const pos = new Float32Array(tri.length * 3);
  tri.forEach((k, i) => { const v = vs[k]; pos[i * 3] = v[0]; pos[i * 3 + 1] = -v[2]; pos[i * 3 + 2] = v[1]; });
  return soldar(pos);
}

export function deTriangulos(lista) {           // [x,y,z, x,y,z, ...] por triângulo (3MF vindo do servidor)
  return soldar(new Float32Array(lista));
}

// junta vértices iguais (o STL repete cada vértice em cada triângulo): dá a malha indexada, base para tudo o mais
export function soldar(pos) {
  const mapa = new Map(), v = [], idx = new Uint32Array(pos.length / 3);
  for (let i = 0; i < pos.length; i += 3) {
    const ch = Math.round(pos[i] * 1e4) + ',' + Math.round(pos[i + 1] * 1e4) + ',' + Math.round(pos[i + 2] * 1e4);
    let k = mapa.get(ch);
    if (k === undefined) { k = v.length / 3; mapa.set(ch, k); v.push(pos[i], pos[i + 1], pos[i + 2]); }
    idx[i / 3] = k;
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(v, 3));
  g.setIndex(new THREE.BufferAttribute(idx, 1));
  // tira triângulos degenerados (dois vértices iguais)
  const a = g.index.array, bons = [];
  for (let i = 0; i < a.length; i += 3) if (a[i] !== a[i + 1] && a[i + 1] !== a[i + 2] && a[i] !== a[i + 2]) bons.push(a[i], a[i + 1], a[i + 2]);
  g.setIndex(bons);
  g.computeVertexNormals();
  return g;
}

// põe a origem no centro da caixa (X, Y) e na base (Z) — como o PrusaSlicer, a peça gira em volta do próprio centro
export function centrar(g) {
  g.computeBoundingBox();
  const b = g.boundingBox, c = new THREE.Vector3();
  b.getCenter(c);
  g.translate(-c.x, -c.y, -c.z);
  g.computeBoundingBox();
  g.computeBoundingSphere();
  return c;
}

// ---------------------------------------------------------------- informações (painel "Informação")
export function info(g, escala = new THREE.Vector3(1, 1, 1)) {
  const p = g.attributes.position.array, ix = g.index.array;
  let vol = 0;
  const arestas = new Map();
  for (let i = 0; i < ix.length; i += 3) {
    const a = ix[i] * 3, b = ix[i + 1] * 3, c = ix[i + 2] * 3;
    const ax = p[a] * escala.x, ay = p[a + 1] * escala.y, az = p[a + 2] * escala.z;
    const bx = p[b] * escala.x, by = p[b + 1] * escala.y, bz = p[b + 2] * escala.z;
    const cx = p[c] * escala.x, cy = p[c + 1] * escala.y, cz = p[c + 2] * escala.z;
    vol += (ax * (by * cz - bz * cy) - ay * (bx * cz - bz * cx) + az * (bx * cy - by * cx)) / 6;
    for (const [u, w] of [[ix[i], ix[i + 1]], [ix[i + 1], ix[i + 2]], [ix[i + 2], ix[i]]]) {
      const ch = u < w ? u + '_' + w : w + '_' + u;
      arestas.set(ch, (arestas.get(ch) || 0) + 1);
    }
  }
  let abertas = 0, demais = 0;
  for (const n of arestas.values()) { if (n === 1) abertas++; else if (n > 2) demais++; }
  return { faces: ix.length / 3, volume: Math.abs(vol), abertas, demais, partes: componentes(g).length };
}

// ---------------------------------------------------------------- consertar a malha (extra "Consertar arquivo", 07/12)
// O que faz, nesta ordem: tira triângulos repetidos e achatados (área zero), vira para o mesmo lado os triângulos que estavam
// ao contrário (cada pedaço fica com as faces para fora), e tampa os buracos (cada laço de arestas abertas ganha um ponto no
// meio e um leque de triângulos). Arestas com mais de 2 faces (malha "colada" errada) não têm conserto seguro aqui: só conta.
export function reparar(g, volta = 0) {
  const p = g.attributes.position.array;
  let ix = Array.from(g.index.array);
  const r = { repetidos: 0, achatados: 0, virados: 0, buracos: 0, tampas: 0, pedacosInvertidos: 0 };
  // 1) repetidos e achatados
  const vistos = new Set(), bons = [];
  const area2 = (a, b, c) => {
    const ux = p[b * 3] - p[a * 3], uy = p[b * 3 + 1] - p[a * 3 + 1], uz = p[b * 3 + 2] - p[a * 3 + 2];
    const vx = p[c * 3] - p[a * 3], vy = p[c * 3 + 1] - p[a * 3 + 1], vz = p[c * 3 + 2] - p[a * 3 + 2];
    return Math.hypot(uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx);
  };
  for (let i = 0; i < ix.length; i += 3) {
    const a = ix[i], b = ix[i + 1], c = ix[i + 2];
    const ch = [a, b, c].sort((x, y) => x - y).join('_');
    if (vistos.has(ch)) { r.repetidos++; continue; }
    if (area2(a, b, c) < 1e-9) { r.achatados++; continue; }
    vistos.add(ch); bons.push(a, b, c);
  }
  ix = bons;
  // 2) mesmo lado: passeia pelos vizinhos; vizinho bom usa a aresta comum no sentido contrário
  const nt = ix.length / 3;
  const porAresta = new Map();
  const chave = (u, w) => (u < w ? u + '_' + w : w + '_' + u);
  for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) {
    const ch = chave(ix[t * 3 + k], ix[t * 3 + (k + 1) % 3]);
    if (!porAresta.has(ch)) porAresta.set(ch, []);
    porAresta.get(ch).push(t);
  }
  const temSentido = (t, u, w) => { for (let k = 0; k < 3; k++) if (ix[t * 3 + k] === u && ix[t * 3 + (k + 1) % 3] === w) return true; return false; };
  const virar = t => { const x = ix[t * 3 + 1]; ix[t * 3 + 1] = ix[t * 3 + 2]; ix[t * 3 + 2] = x; };
  const feito = new Uint8Array(nt);
  const pedacos = [];
  for (let s = 0; s < nt; s++) {
    if (feito[s]) continue;
    const fila = [s], lista = [s]; feito[s] = 1;
    while (fila.length) {
      const t = fila.pop();
      for (let k = 0; k < 3; k++) {
        const u = ix[t * 3 + k], w = ix[t * 3 + (k + 1) % 3];
        const viz = porAresta.get(chave(u, w));
        if (viz.length !== 2) continue;              // borda ou aresta com 3+ faces: não decide por ela
        const o = viz[0] === t ? viz[1] : viz[0];
        if (feito[o]) continue;
        if (temSentido(o, u, w)) { virar(o); r.virados++; }
        feito[o] = 1; fila.push(o); lista.push(o);
      }
    }
    pedacos.push(lista);
  }
  // 3) tampar buracos: arestas usadas uma vez só; o laço do buraco anda no sentido contrário da borda
  const usos = new Map();
  for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) { const ch = chave(ix[t * 3 + k], ix[t * 3 + (k + 1) % 3]); usos.set(ch, (usos.get(ch) || 0) + 1); }
  // um vértice pode ter mais de uma aresta de buraco saindo (dois buracos encostados): anda pelas arestas, não pelos vértices,
  // e cada vez que o caminho cruza a si mesmo separa um laço
  const saidas = new Map();
  for (let t = 0; t < nt; t++) for (let k = 0; k < 3; k++) {
    const u = ix[t * 3 + k], w = ix[t * 3 + (k + 1) % 3];
    if (usos.get(chave(u, w)) === 1) { if (!saidas.has(w)) saidas.set(w, []); saidas.get(w).push(u); }   // aresta do buraco: w -> u
  }
  const tira = v => { const l = saidas.get(v); return l && l.length ? l.pop() : undefined; };
  const lacos = [];
  for (const ini of [...saidas.keys()]) {
    let guarda = 0;
    while ((saidas.get(ini) || []).length && guarda++ < 100000) {
      const cam = [ini], onde = new Map([[ini, 0]]);
      let v = ini;
      for (let passos = 0; passos < 200000; passos++) {
        const n = tira(v);
        if (n === undefined) break;                        // ponta solta: esse pedaço de borda não fecha
        if (onde.has(n)) {
          const k = onde.get(n);
          lacos.push(cam.slice(k));
          for (let q = k + 1; q < cam.length; q++) onde.delete(cam[q]);
          cam.length = k + 1; v = n;
          if (cam.length === 1) break;
          continue;
        }
        onde.set(n, cam.length); cam.push(n); v = n;
      }
    }
  }
  const pos = Array.from(p);
  for (const laco of lacos) {
    if (laco.length < 3) continue;
    r.buracos++;
    if (laco.length === 3) { ix.push(laco[0], laco[1], laco[2]); r.tampas++; continue; }
    let cx = 0, cy = 0, cz = 0;
    for (const q of laco) { cx += pos[q * 3]; cy += pos[q * 3 + 1]; cz += pos[q * 3 + 2]; }
    const c = pos.length / 3;
    pos.push(cx / laco.length, cy / laco.length, cz / laco.length);
    for (let i = 0; i < laco.length; i++) { ix.push(laco[i], laco[(i + 1) % laco.length], c); r.tampas++; }
  }
  // 4) cada pedaço fechado com volume negativo está todo do avesso: vira o pedaço inteiro
  for (const lista of pedacos) {
    let vol = 0;
    for (const t of lista) {
      const a = ix[t * 3] * 3, b = ix[t * 3 + 1] * 3, c = ix[t * 3 + 2] * 3;
      vol += pos[a] * (pos[b + 1] * pos[c + 2] - pos[b + 2] * pos[c + 1]) - pos[a + 1] * (pos[b] * pos[c + 2] - pos[b + 2] * pos[c]) + pos[a + 2] * (pos[b] * pos[c + 1] - pos[b + 1] * pos[c]);
    }
    if (vol < 0 && lista.length > 3) { for (const t of lista) virar(t); r.pedacosInvertidos++; }
  }
  // as tampas foram feitas antes da virada geral: confere de novo o sentido delas pelo vizinho
  const ng = new THREE.BufferGeometry();
  ng.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3));
  ng.setIndex(ix);
  if (volta === 0 && r.pedacosInvertidos && r.tampas) return { geo: reparar(ng, 1).geo, relatorio: r };
  ng.computeVertexNormals();
  return { geo: ng, relatorio: r };
}

// ---------------------------------------------------------------- dividir em objetos (pedaços que não se tocam)
export function componentes(g) {
  const ix = g.index.array, nv = g.attributes.position.count;
  const pai = new Int32Array(nv).map((_, i) => i);
  const raiz = x => { while (pai[x] !== x) { pai[x] = pai[pai[x]]; x = pai[x]; } return x; };
  for (let i = 0; i < ix.length; i += 3) {
    const a = raiz(ix[i]), b = raiz(ix[i + 1]), c = raiz(ix[i + 2]);
    pai[b] = a; pai[raiz(c)] = a;
  }
  const grupos = new Map();
  for (let i = 0; i < ix.length; i += 3) {
    const r = raiz(ix[i]);
    if (!grupos.has(r)) grupos.set(r, []);
    grupos.get(r).push(i / 3);
  }
  return [...grupos.values()];
}

export function separar(g) {
  const p = g.attributes.position.array, ix = g.index.array;
  return componentes(g).filter(t => t.length >= 4).map(tris => {
    const pos = new Float32Array(tris.length * 9);
    tris.forEach((t, j) => { for (let k = 0; k < 3; k++) { const v = ix[t * 3 + k] * 3; pos.set([p[v], p[v + 1], p[v + 2]], j * 9 + k * 3); } });
    return soldar(pos);
  });
}

// ---------------------------------------------------------------- cortar num plano horizontal (Z do mundo) e tampar o corte
// tri: Float32Array de triângulos já no mundo (mm). Devolve {cima, baixo} (Float32Array de triângulos, já tampados).
export function cortarZ(tri, z0) {
  const cima = [], baixo = [], segs = [];
  const lado = z => (z > z0 ? 1 : -1);
  const inter = (a, b) => { const t = (z0 - a[2]) / (b[2] - a[2]); return [a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1]), z0]; };
  for (let i = 0; i < tri.length; i += 9) {
    const v = [[tri[i], tri[i + 1], tri[i + 2]], [tri[i + 3], tri[i + 4], tri[i + 5]], [tri[i + 6], tri[i + 7], tri[i + 8]]];
    const s = v.map(q => lado(q[2]));
    if (s[0] === s[1] && s[1] === s[2]) { (s[0] > 0 ? cima : baixo).push(...v.flat()); continue; }
    // gira para o vértice sozinho ficar em v[0]
    let k = s[0] !== s[1] && s[0] !== s[2] ? 0 : s[1] !== s[0] && s[1] !== s[2] ? 1 : 2;
    const a = v[k], b = v[(k + 1) % 3], c = v[(k + 2) % 3];
    const ab = inter(a, b), ac = inter(a, c);
    const sozinho = s[k] > 0 ? cima : baixo, par = s[k] > 0 ? baixo : cima;
    sozinho.push(...a, ...ab, ...ac);
    par.push(...ab, ...b, ...c, ...ab, ...c, ...ac);
    // segmento do corte, orientado para a tampa de baixo ficar virada para cima
    if (s[k] > 0) segs.push([ab, ac]); else segs.push([ac, ab]);
  }
  const tampa = tampar(segs);
  for (const t of tampa) {
    // tampa da parte de cima olha para baixo (-Z), a da parte de baixo para cima (+Z)
    baixo.push(t[0][0], t[0][1], z0, t[1][0], t[1][1], z0, t[2][0], t[2][1], z0);
    cima.push(t[0][0], t[0][1], z0, t[2][0], t[2][1], z0, t[1][0], t[1][1], z0);
  }
  return { cima: new Float32Array(cima), baixo: new Float32Array(baixo) };
}

function tampar(segs) {
  // encadeia os segmentos em laços fechados
  const ch = p => Math.round(p[0] * 1e3) + ',' + Math.round(p[1] * 1e3);
  const prox = new Map();
  for (const [a, b] of segs) prox.set(ch(a), [a, b]);
  const lacos = [], usados = new Set();
  for (const [a] of segs) {
    const k0 = ch(a);
    if (usados.has(k0)) continue;
    const laco = [];
    let k = k0, guarda = 0;
    while (prox.has(k) && !usados.has(k) && guarda++ < 1e6) {
      usados.add(k);
      const [p, q] = prox.get(k);
      laco.push(new THREE.Vector2(p[0], p[1]));
      k = ch(q);
    }
    if (laco.length >= 3) lacos.push(laco);
  }
  // contorno ou furo pela profundidade (quantos laços o cercam): par = contorno, ímpar = furo. Não depende do sentido.
  const area = l => Math.abs(THREE.ShapeUtils.area(l));
  const dentro = (pt, l) => { let c = false; for (let i = 0, j = l.length - 1; i < l.length; j = i++) { if ((l[i].y > pt.y) !== (l[j].y > pt.y) && pt.x < (l[j].x - l[i].x) * (pt.y - l[i].y) / (l[j].y - l[i].y) + l[i].x) c = !c; } return c; };
  const prof = lacos.map(l => lacos.filter(o => o !== l && area(o) > area(l) && dentro(l[0], o)).length);
  const pai = lacos.map((l, i) => { let m = null; lacos.forEach((o, j) => { if (j !== i && area(o) > area(l) && dentro(l[0], o) && (!m || area(o) < area(m))) m = o; }); return m; });
  const tris = [];
  lacos.forEach((c, i) => {
    if (prof[i] % 2) return;
    const meus = lacos.filter((f, j) => prof[j] === prof[i] + 1 && pai[j] === c);
    const pts = [...c, ...meus.flat()];
    for (const t of THREE.ShapeUtils.triangulateShape(c, meus)) {
      let tri = [pts[t[0]], pts[t[1]], pts[t[2]]].map(p => [p.x, p.y]);
      const cz = (tri[1][0] - tri[0][0]) * (tri[2][1] - tri[0][1]) - (tri[1][1] - tri[0][1]) * (tri[2][0] - tri[0][0]);
      if (cz < 0) tri = [tri[0], tri[2], tri[1]];            // sempre anti-horário (normal +Z)
      tris.push(tri);
    }
  });
  return tris;
}

// ---------------------------------------------------------------- triângulos do objeto no mundo (para fatiar e cortar)
export function triangulosNoMundo(mesh) {
  const g = mesh.geometry, p = g.attributes.position, ix = g.index.array;
  mesh.updateMatrixWorld(true);
  const m = mesh.matrixWorld, v = new THREE.Vector3(), out = new Float32Array(ix.length * 3);
  for (let i = 0; i < ix.length; i++) { v.fromBufferAttribute(p, ix[i]).applyMatrix4(m); out[i * 3] = v.x; out[i * 3 + 1] = v.y; out[i * 3 + 2] = v.z; }
  // espelhado (escala negativa) inverte a ordem dos vértices: desfaz para as normais continuarem para fora
  if (m.determinant() < 0) for (let i = 0; i < out.length; i += 9) for (let k = 0; k < 3; k++) { const t = out[i + 3 + k]; out[i + 3 + k] = out[i + 6 + k]; out[i + 6 + k] = t; }
  return out;
}

export function b64(arr) {
  const u8 = new Uint8Array(arr.buffer, arr.byteOffset, arr.byteLength);
  let s = '';
  for (let i = 0; i < u8.length; i += 0x8000) s += String.fromCharCode.apply(null, u8.subarray(i, i + 0x8000));
  return btoa(s);
}

export function stlBinario(tri) {
  const n = tri.length / 9, buf = new ArrayBuffer(84 + n * 50), dv = new DataView(buf);
  dv.setUint32(80, n, true);
  for (let i = 0; i < n; i++) {
    const o = 84 + i * 50;
    const a = new THREE.Vector3(tri[i * 9], tri[i * 9 + 1], tri[i * 9 + 2]), b = new THREE.Vector3(tri[i * 9 + 3], tri[i * 9 + 4], tri[i * 9 + 5]), c = new THREE.Vector3(tri[i * 9 + 6], tri[i * 9 + 7], tri[i * 9 + 8]);
    const nn = b.clone().sub(a).cross(c.clone().sub(a)).normalize();
    [nn.x, nn.y, nn.z].forEach((x, k) => dv.setFloat32(o + k * 4, x, true));
    for (let k = 0; k < 9; k++) dv.setFloat32(o + 12 + k * 4, tri[i * 9 + k], true);
  }
  return buf;
}
