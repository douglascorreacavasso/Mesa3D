// Mesa 3D · worker das ferramentas de G-code: arquivos grandes são analisados fora da tela
// (técnica vista no 3MF G-code Preview e no Zovo: parse em Web Worker para a interface não travar).
import * as G from './gcode-ferramentas.mjs';
self.onmessage = e => {
  const { id, texto, cfg } = e.data || {};
  try {
    const s = G.estatisticas(texto, cfg);
    self.postMessage({ id, ok: true, r: { s, est: G.estimativaFatiador(texto), id: G.identificar(texto), fl: G.picoFluxo(texto, cfg), es: G.estrutura(texto), v: G.validar(texto), mins: G.miniaturas(texto) } });
  } catch (err) { self.postMessage({ id, ok: false, erro: String(err && err.message || err) }); }
};
