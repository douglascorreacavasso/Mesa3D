// Impressora 3D · gcode.js (Claude, 07/12/2026): lê qualquer G-code (o nosso e o do PrusaSlicer), calcula o tempo como uma
// impressora de verdade (aceleração e "jerk" da máquina, planejamento para frente e para trás) e monta a Visualização
// no jeito do PrusaSlicer: tipos de recurso com as cores dele, camadas, deslocamentos, retrações e costuras.
import * as THREE from 'three';
import { arco } from './gcode-ferramentas.mjs';   // arcos G2/G3 (mimetismo RIP, 21/12/2026)

// ---------------------------------------------------------------- tipos de recurso (nomes da tradução oficial do PrusaSlicer)
export const TIPOS = [
  { nome: 'Perímetro', cor: '#ffe64d' },
  { nome: 'Perímetro externo', cor: '#ff7d38' },
  { nome: 'Perímetro em balanço', cor: '#3a4fd8' },
  { nome: 'Preenchimento interno', cor: '#b03029' },
  { nome: 'Preenchimento sólido', cor: '#9654cc' },
  { nome: 'Preenchimento do sólido do topo', cor: '#f04040' },
  { nome: 'Preenchimento da ponte', cor: '#4d80ba' },
  { nome: 'Preenchimento de vão', cor: '#f2f2f2' },
  { nome: 'Saia/Aba', cor: '#00876e' },
  { nome: 'Material de suporte', cor: '#3fc43f' },
  { nome: 'Interface do suporte', cor: '#1f7a1f' },
  { nome: 'Passar a ferro', cor: '#ff8c69' },
  { nome: 'Personalizado', cor: '#5ed194' },
];
const MAPA_TIPO = {
  parede: 0, parede_ext: 1, vao: 7, ponte: 6, topo: 5, solido: 4, preenchimento: 3, suporte: 9, saia: 8, aba: 8,
  'perimeter': 0, 'external perimeter': 1, 'overhang perimeter': 2, 'internal infill': 3, 'solid infill': 4, 'top solid infill': 5,
  'bridge infill': 6, 'gap fill': 7, 'skirt/brim': 8, 'skirt': 8, 'brim': 8, 'support material': 9, 'support material interface': 10,
  'ironing': 11, 'custom': 12, 'wipe tower': 12,
};
// cores das vistas com escala (as mesmas do PrusaSlicer, um pouco menos saturadas)
const ESCALA = ['#1b3a7a', '#1d5f86', '#238891', '#2aa860', '#8fc43a', '#d9d24a', '#e0b43c', '#cc7040', '#b85a44', '#8f3424', '#6e2418'];

// ---------------------------------------------------------------- leitura
// maq = {acel, acel_viagem, acel_retracao, jerk_xy, jerk_z, vmax_xy, vmax_z, vmax_e, filamento}
export function ler(texto, maq = {}) {
  const M = Object.assign({ acel: 500, acel_viagem: 500, acel_retracao: 1000, jerk_xy: 8, jerk_z: 0.4, jerk_e: 5, vmax_xy: 500, vmax_z: 10, vmax_e: 60, filamento: 1.75 }, maq);
  const areaFil = Math.PI * (M.filamento / 2) ** 2;
  // listas que crescem (números simples, sem objeto por movimento: G-code grande tem milhões de linhas)
  const ext = { x0: [], y0: [], x1: [], y1: [], z: [], w: [], h: [], tipo: [], v: [], fan: [], temp: [], t: [], idx: [], cam: [], zl: [] };
  const fim = [];                                             // ponto final de cada movimento (x, y, z), pelo índice
  let linhaZ = 0;
  const via = { x0: [], y0: [], z0: [], x1: [], y1: [], z1: [], idx: [] };
  const pts = { ret: [], volta: [], costura: [] };          // [x, y, z, idx]
  const blocos = [];                                          // para o tempo: {L, v, a, ux, uy, uz, ext: k|-1}
  let x = 0, y = 0, z = 0, e = 0, f = 1800, rel = false, relXYZ = false, tipo = 12, largura = 0, altura = 0;
  let fan = 0, temp = 0, aExt = M.acel, aVia = M.acel_viagem, aRet = M.acel_retracao, idx = 0, depoisDeViagem = true;
  const linhas = texto.split('\n');
  let li = 0, plano = 17;
  const g1 = p => {
      let nx = x, ny = y, nz = z, de = 0;
      for (let k = 1; k < p.length; k++) {
        const c = p[k][0].toUpperCase(), val = parseFloat(p[k].slice(1));
        if (isNaN(val)) continue;
        if (c === 'X') nx = relXYZ ? x + val : val; else if (c === 'Y') ny = relXYZ ? y + val : val; else if (c === 'Z') nz = relXYZ ? z + val : val;
        else if (c === 'E') { de = rel ? val : val - e; e = rel ? e + val : val; } else if (c === 'F') f = val;
      }
      const dx = nx - x, dy = ny - y, dz = nz - z, dxy = Math.hypot(dx, dy), L = Math.hypot(dxy, dz);
      if (L > 1e-6) {
        const extrusao = de > 1e-7 && dxy > 1e-6;
        const vmax = dxy > 1e-6 ? M.vmax_xy : M.vmax_z;
        const v = Math.min(f / 60, vmax);
        if (extrusao) {
          const k = ext.x0.length;
          ext.x0.push(x); ext.y0.push(y); ext.x1.push(nx); ext.y1.push(ny); ext.z.push(nz);
          const hh = altura || 0; // corrigida depois pela altura real da camada
          let ww = largura;
          ext.h.push(hh); ext.w.push(ww || -(de * areaFil / dxy));  // negativo = ainda falta dividir pela altura
          ext.tipo.push(tipo); ext.v.push(v); ext.fan.push(fan); ext.temp.push(temp); ext.t.push(0); ext.idx.push(idx++); ext.cam.push(-1); ext.zl.push(linhaZ); fim.push(nx, ny, nz);
          if (depoisDeViagem && (tipo === 1 || tipo === 0)) pts.costura.push(x, y, nz, idx - 1);
          depoisDeViagem = false;
          blocos.push({ L, v, a: aExt, ux: dx / L, uy: dy / L, uz: dz / L, ext: k });
        } else {
          via.x0.push(x); via.y0.push(y); via.z0.push(z); via.x1.push(nx); via.y1.push(ny); via.z1.push(nz); via.idx.push(idx++); fim.push(nx, ny, nz);
          depoisDeViagem = true;
          blocos.push({ L, v, a: dz && !dxy ? Math.min(aVia, 100) : aVia, ux: dx / L, uy: dy / L, uz: dz / L, ext: -1 });
        }
      } else if (Math.abs(de) > 1e-7) {
        if (de < 0) pts.ret.push(x, y, z, idx); else pts.volta.push(x, y, z, idx);
        blocos.push({ L: Math.abs(de), v: Math.min(f / 60, M.vmax_e), a: aRet, ux: 0, uy: 0, uz: 0, ext: -1, soE: true });
      }
      if (nz !== z) linhaZ = li;
      x = nx; y = ny; z = nz;
  };
  for (li = 0; li < linhas.length; li++) {
    let l = linhas[li];
    const pv = l.indexOf(';');
    if (pv >= 0) {
      const c = l.slice(pv + 1).trim();
      if (c.startsWith('TYPE:')) { const k = MAPA_TIPO[c.slice(5).trim().toLowerCase()]; tipo = k === undefined ? 12 : k; }
      else if (c.startsWith('WIDTH:')) largura = parseFloat(c.slice(6));
      else if (c.startsWith('HEIGHT:')) altura = parseFloat(c.slice(7));
      l = l.slice(0, pv);
    }
    l = l.trim();
    if (!l) continue;
    const p = l.split(/\s+/), g = p[0].toUpperCase();
    if (g === 'G0' || g === 'G1') g1(p);
    else if (g === 'G17' || g === 'G18' || g === 'G19') plano = +g.slice(1);
    else if (g === 'G2' || g === 'G3' || g === 'G02' || g === 'G03') {
      const q = {}; for (let k = 1; k < p.length; k++) { const c = p[k][0].toUpperCase(), val = parseFloat(p[k].slice(1)); if (!isNaN(val)) q[c] = val; }
      const fimA = [q.X != null ? (relXYZ ? x + q.X : q.X) : x, q.Y != null ? (relXYZ ? y + q.Y : q.Y) : y, q.Z != null ? (relXYZ ? z + q.Z : q.Z) : z];
      const ptsArco = arco([x, y, z], fimA, q, g === 'G2' || g === 'G02', plano), e0 = e;
      ptsArco.forEach((pt, i) => { const tk = ['G1', 'X' + pt[0], 'Y' + pt[1], 'Z' + pt[2]]; if (q.E != null) tk.push('E' + (rel ? q.E / ptsArco.length : e0 + (q.E - e0) * (i + 1) / ptsArco.length)); if (i === 0 && q.F != null) tk.push('F' + q.F); g1(tk); });
    } else if (g === 'G90') relXYZ = false;
    else if (g === 'G91') relXYZ = true;
    else if (g === 'M83') rel = true;
    else if (g === 'M82') rel = false;
    else if (g === 'G92') { for (let k = 1; k < p.length; k++) { const c = p[k][0].toUpperCase(), val = parseFloat(p[k].slice(1)); if (c === 'E') e = val; else if (c === 'X') x = val; else if (c === 'Y') y = val; else if (c === 'Z') z = val; } }
    else if (g === 'M106') { const s = p.find(t => t[0].toUpperCase() === 'S'); fan = s ? Math.round(parseFloat(s.slice(1)) / 2.55) : 100; }
    else if (g === 'M107') fan = 0;
    else if (g === 'M104' || g === 'M109') { const s = p.find(t => t[0].toUpperCase() === 'S'); if (s) temp = parseFloat(s.slice(1)); }
    else if (g === 'M204') { for (let k = 1; k < p.length; k++) { const c = p[k][0].toUpperCase(), val = parseFloat(p[k].slice(1)); if (!(val > 0)) continue; if (c === 'S') { aExt = aVia = val; } else if (c === 'P') aExt = val; else if (c === 'T') aVia = val; else if (c === 'R') aRet = val; } }
    else if (g === 'G28') { x = 0; y = 0; z = 0; }
  }
  // ---- camadas: alturas onde houve plástico
  const zs = [...new Set(ext.z.map(v => Math.round(v * 1000) / 1000))].sort((a, b) => a - b);
  const camIdx = new Map(zs.map((v, i) => [v, i]));
  const hCam = zs.map((v, i) => (i ? v - zs[i - 1] : v));
  const n = ext.x0.length;
  for (let k = 0; k < n; k++) {
    const c = camIdx.get(Math.round(ext.z[k] * 1000) / 1000);
    ext.cam[k] = c;
    if (!ext.h[k]) ext.h[k] = hCam[c];
    if (ext.w[k] < 0) {                     // largura pelo plástico: área = (w - h)·h + π(h/2)² (fio achatado, como o PrusaSlicer)
      const area = -ext.w[k], h = ext.h[k];
      ext.w[k] = Math.max(0.05, Math.min(3, area / h + h * (1 - Math.PI / 4)));
    }
  }
  // ---- tempo
  planejar(blocos, M);
  let total = 0;
  const tempoTipo = new Array(TIPOS.length).fill(0), tempoCam = new Array(zs.length).fill(0);
  let camAtual = 0, kExt = 0;
  for (const b of blocos) {
    total += b.t;
    if (b.ext >= 0) { ext.t[b.ext] = b.t; tempoTipo[ext.tipo[b.ext]] += b.t; camAtual = ext.cam[b.ext]; kExt = b.ext; }
    tempoCam[camAtual] += b.t;
  }
  // primeiro e último índice de movimento de cada camada (para as réguas)
  const iniCam = new Array(zs.length).fill(Infinity), fimCam = new Array(zs.length).fill(-1);
  for (let k = 0; k < n; k++) { const c = ext.cam[k]; iniCam[c] = Math.min(iniCam[c], ext.idx[k]); fimCam[c] = Math.max(fimCam[c], ext.idx[k]); }
  for (let c = 1; c < zs.length; c++) iniCam[c] = Math.min(iniCam[c], fimCam[c - 1] + 1);      // a viagem até a camada conta nela
  let filamento = 0;
  for (let k = 0; k < n; k++) { const d = Math.hypot(ext.x1[k] - ext.x0[k], ext.y1[k] - ext.y0[k]); filamento += d * ((ext.w[k] - ext.h[k]) * ext.h[k] + Math.PI * (ext.h[k] / 2) ** 2) / areaFil; }
  return { ext, via, pts, fim: new Float32Array(fim), zs, hCam, iniCam, fimCam, total, tempoTipo, tempoCam, nMov: idx, filamento_mm: filamento, maq: M };
}

// planejamento de velocidade como o firmware: junção limitada pelo "jerk", depois passadas para trás e para frente
function planejar(B, M) {
  const n = B.length;
  const ent = new Float64Array(n + 1);
  for (let i = 0; i < n; i++) {
    const b = B[i], a = B[i - 1];
    if (!a || b.soE || a.soE) { ent[i] = Math.min(b.v, b.soE ? M.jerk_e : M.jerk_xy); continue; }
    const du = Math.max(Math.abs(b.ux - a.ux), Math.abs(b.uy - a.uy), Math.abs(b.uz - a.uz) * M.jerk_xy / M.jerk_z);
    ent[i] = Math.min(a.v, b.v, du > 1e-9 ? M.jerk_xy / du : Infinity);
  }
  ent[n] = 0;
  for (let i = n - 1; i >= 0; i--) ent[i] = Math.min(ent[i], Math.sqrt(ent[i + 1] ** 2 + 2 * B[i].a * B[i].L));
  for (let i = 0; i < n; i++) ent[i + 1] = Math.min(ent[i + 1], Math.sqrt(ent[i] ** 2 + 2 * B[i].a * B[i].L));
  for (let i = 0; i < n; i++) {
    const b = B[i], u = ent[i], w = ent[i + 1], v = b.v, a = b.a, L = b.L;
    const da = Math.max(0, (v * v - u * u) / (2 * a)), dd = Math.max(0, (v * v - w * w) / (2 * a));
    if (da + dd <= L) b.t = (v - u) / a + (v - w) / a + (L - da - dd) / v;
    else { const vp = Math.sqrt(Math.max(0, (2 * a * L + u * u + w * w) / 2)); b.t = Math.max(0, (vp - u) / a) + Math.max(0, (vp - w) / a); }
  }
}

export function hms(s) {
  s = Math.round(s);
  const h = Math.floor(s / 3600), m = Math.floor((s % 3600) / 60), ss = s % 60;
  return h ? `${h}h ${m}m ${ss}s` : m ? `${m}m ${ss}s` : `${ss}s`;
}

// ---------------------------------------------------------------- Visualização (InstancedMesh: uma caixinha por trecho de fio)
const VS_TOPO = `attribute float aIdx; attribute float aTipo; uniform float uMin; uniform float uMax; uniform float uVis[16]; varying float vFora;`;
function remendo(mat, comTipo) {
  mat.onBeforeCompile = sh => {
    sh.uniforms.uMin = mat.userData.uMin; sh.uniforms.uMax = mat.userData.uMax; sh.uniforms.uVis = mat.userData.uVis;
    sh.vertexShader = (comTipo ? VS_TOPO : `attribute float aIdx; uniform float uMin; uniform float uMax; varying float vFora;`) + '\n' + sh.vertexShader.replace('#include <project_vertex>', `#include <project_vertex>
      vFora = 0.0;
      if (aIdx < uMin || aIdx > uMax${comTipo ? ' || uVis[int(aTipo + 0.5)] < 0.5' : ''}) { gl_Position = vec4(2.0, 2.0, 2.0, 1.0); vFora = 1.0; }`);
    sh.fragmentShader = 'varying float vFora;\n' + sh.fragmentShader.replace('void main() {', 'void main() { if (vFora > 0.5) discard;');
  };
  mat.userData.uMin = { value: 0 }; mat.userData.uMax = { value: 1e12 };
  mat.userData.uVis = { value: new Array(16).fill(1) };
  return mat;
}

export function montarVista(d) {
  const grupo = new THREE.Group();
  const n = d.ext.x0.length;
  // fio: caixa de 1 mm que vai de x=0 a x=1 (escala = comprimento, largura, altura)
  const caixa = new THREE.BoxGeometry(1, 1, 1);
  caixa.translate(0.5, 0, 0);
  const matFio = remendo(new THREE.MeshLambertMaterial({ color: 0xffffff }), true);
  const fio = new THREE.InstancedMesh(caixa, matFio, Math.max(1, n));
  fio.count = n;
  fio.frustumCulled = false;
  const mat = fio.instanceMatrix.array, aIdx = new Float32Array(Math.max(1, n)), aTipo = new Float32Array(Math.max(1, n));
  for (let k = 0; k < n; k++) {
    const x0 = d.ext.x0[k], y0 = d.ext.y0[k], dx = d.ext.x1[k] - x0, dy = d.ext.y1[k] - y0;
    const L = Math.hypot(dx, dy), c = dx / L, s = dy / L, w = d.ext.w[k], h = d.ext.h[k];
    const o = k * 16, Le = L + w * 0.5;                        // meia largura a mais: as juntas ficam fechadas, como um tubo
    const ox = x0 - c * w * 0.25, oy = y0 - s * w * 0.25;
    mat[o] = c * Le; mat[o + 1] = s * Le; mat[o + 2] = 0; mat[o + 3] = 0;
    mat[o + 4] = -s * w; mat[o + 5] = c * w; mat[o + 6] = 0; mat[o + 7] = 0;
    mat[o + 8] = 0; mat[o + 9] = 0; mat[o + 10] = h; mat[o + 11] = 0;
    mat[o + 12] = ox; mat[o + 13] = oy; mat[o + 14] = d.ext.z[k] - h / 2; mat[o + 15] = 1;
    aIdx[k] = d.ext.idx[k]; aTipo[k] = d.ext.tipo[k];
  }
  fio.instanceMatrix.needsUpdate = true;
  caixa.setAttribute('aIdx', new THREE.InstancedBufferAttribute(aIdx, 1));
  caixa.setAttribute('aTipo', new THREE.InstancedBufferAttribute(aTipo, 1));
  fio.instanceColor = new THREE.InstancedBufferAttribute(new Float32Array(Math.max(1, n) * 3), 3);
  grupo.add(fio);
  // deslocamentos (linhas finas)
  const nv = d.via.x0.length, pv = new Float32Array(nv * 6), iv = new Float32Array(nv * 2);
  for (let k = 0; k < nv; k++) {
    pv.set([d.via.x0[k], d.via.y0[k], d.via.z0[k], d.via.x1[k], d.via.y1[k], d.via.z1[k]], k * 6);
    iv[k * 2] = iv[k * 2 + 1] = d.via.idx[k];
  }
  const gv = new THREE.BufferGeometry();
  gv.setAttribute('position', new THREE.BufferAttribute(pv, 3));
  gv.setAttribute('aIdx', new THREE.BufferAttribute(iv, 1));
  const via = new THREE.LineSegments(gv, remendo(new THREE.LineBasicMaterial({ color: 0x5c7fa8, transparent: true, opacity: 0.7 }), false));
  via.frustumCulled = false; via.visible = false;
  grupo.add(via);
  // pontos: retrações (vermelho suave), retorno (azul suave), costuras (cinza claro) — tamanhos fixos na tela
  const pontos = {};
  for (const [nome, cor] of [['ret', 0xc85050], ['volta', 0x5a78c8], ['costura', 0xd8d8d8]]) {
    const arr = d.pts[nome], m = arr.length / 4, pp = new Float32Array(m * 3), ii = new Float32Array(m);
    for (let k = 0; k < m; k++) { pp[k * 3] = arr[k * 4]; pp[k * 3 + 1] = arr[k * 4 + 1]; pp[k * 3 + 2] = arr[k * 4 + 2] + 0.05; ii[k] = arr[k * 4 + 3]; }
    const gp = new THREE.BufferGeometry();
    gp.setAttribute('position', new THREE.BufferAttribute(pp, 3));
    gp.setAttribute('aIdx', new THREE.BufferAttribute(ii, 1));
    const ob = new THREE.Points(gp, remendo(new THREE.PointsMaterial({ color: cor, size: 6, sizeAttenuation: false }), false));
    ob.frustumCulled = false; ob.visible = false;
    pontos[nome] = ob; grupo.add(ob);
  }
  // marcador do bico (cone pequeno de ponta para baixo)
  const cone = new THREE.Mesh(new THREE.ConeGeometry(1.2, 4, 18), new THREE.MeshLambertMaterial({ color: 0xd8d8d8, transparent: true, opacity: 0.85 }));
  cone.rotation.x = -Math.PI / 2; cone.geometry.translate(0, -2, 0);
  grupo.add(cone);
  const todos = [matFio, via.material, ...Object.values(pontos).map(p => p.material)];
  return {
    grupo, fio, via, pontos, cone,
    faixa(min, max) { for (const m of todos) { m.userData.uMin.value = min; m.userData.uMax.value = max; } },
    tipos(vis) { matFio.userData.uVis.value = vis.map(v => (v ? 1 : 0)).concat(new Array(16 - vis.length).fill(1)); },
    pintar(modo, conf) { return pintar(d, fio, modo, conf); },
    descartar() { grupo.traverse(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); },
  };
}

function pintar(d, fio, modo, conf) {
  const n = d.ext.x0.length, cor = fio.instanceColor.array, c = new THREE.Color();
  if (modo === 'tipo') {
    const tab = TIPOS.map(t => new THREE.Color(t.cor));
    for (let k = 0; k < n; k++) { const t = tab[d.ext.tipo[k]]; cor[k * 3] = t.r; cor[k * 3 + 1] = t.g; cor[k * 3 + 2] = t.b; }
    fio.instanceColor.needsUpdate = true;
    return null;
  }
  let val;
  if (modo === 'altura') val = k => d.ext.h[k];
  else if (modo === 'largura') val = k => d.ext.w[k];
  else if (modo === 'velocidade') val = k => d.ext.v[k];
  else if (modo === 'ventoinha') val = k => d.ext.fan[k];
  else if (modo === 'temperatura') val = k => d.ext.temp[k];
  else if (modo === 'fluxo') val = k => ((d.ext.w[k] - d.ext.h[k]) * d.ext.h[k] + Math.PI * (d.ext.h[k] / 2) ** 2) * d.ext.v[k];
  else if (modo === 'tempoCamada') val = k => d.tempoCam[d.ext.cam[k]];
  else if (modo === 'conferencia') {
    // resultado do teste de inversão por camada: verde = bate, amarelo = quase, vermelho = não bate
    const porZ = new Map((conf || []).map(r => [Math.round(r.z * 1000) / 1000, r.contorno_pct]));
    val = k => porZ.get(d.zs[d.ext.cam[k]]) ?? 100;
    for (let k = 0; k < n; k++) {
      const v = val(k);
      c.set(v >= 99 ? '#6aa86a' : v >= 95 ? '#d6b55a' : '#cc5a50');
      cor[k * 3] = c.r; cor[k * 3 + 1] = c.g; cor[k * 3 + 2] = c.b;
    }
    fio.instanceColor.needsUpdate = true;
    return { min: 95, max: 100, cores: ['#cc5a50', '#d6b55a', '#6aa86a'], rotulos: ['abaixo de 95% (não bate)', '95 a 99%', '99% ou mais (bate)'] };
  }
  let mn = Infinity, mx = -Infinity;
  for (let k = 0; k < n; k++) { const v = val(k); if (v < mn) mn = v; if (v > mx) mx = v; }
  const tab = ESCALA.map(h => new THREE.Color(h));
  for (let k = 0; k < n; k++) {
    const t = mx > mn ? (val(k) - mn) / (mx - mn) : 0.5;
    const p = t * (tab.length - 1), i = Math.min(tab.length - 2, Math.floor(p));
    c.copy(tab[i]).lerp(tab[i + 1], p - i);
    cor[k * 3] = c.r; cor[k * 3 + 1] = c.g; cor[k * 3 + 2] = c.b;
  }
  fio.instanceColor.needsUpdate = true;
  return { min: mn, max: mx, cores: ESCALA };
}
