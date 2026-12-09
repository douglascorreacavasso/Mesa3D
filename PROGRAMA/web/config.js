// Impressora 3D · config.js (Claude, 07/12/2026): as páginas de configuração no jeito do PrusaSlicer 2.9.5
// (Config. de impressão / de filamento / da impressora), com os nomes da tradução oficial em português, a bolinha do modo
// (Simples, Avançado, Especialista) e o aviso de "modificado". Cada opção aponta para a chave do nosso fatiador.

const PADROES = [['linhas', 'Rectilíneo'], ['grade', 'Grade'], ['triangulos', 'Triângulos'], ['giroide', 'Giróide'], ['colmeia', 'Hexágono (colmeia)'], ['concentrico', 'Concêntrico'], ['cubico', 'Cúbico (3 direções)']];

// nivel: 1 = Simples, 2 = Avançado, 3 = Especialista
export const PAGINAS = {
  'cfg-impressao': {
    icone: 'cog', tipo: 'impressao', paginas: [
      { nome: 'Camadas e perímetros', icone: 'layers', grupos: [
        { nome: 'Altura da camada', opcs: [
          { k: 'altura_camada', rot: 'Altura da camada', unid: 'mm', n: 1, passo: 0.01, dica: 'Espessura de cada camada. Menor = mais detalhe e mais tempo.' },
          { k: 'primeira_camada', rot: 'Altura da primeira camada', unid: 'mm', n: 1, passo: 0.01, dica: 'Primeira camada um pouco mais grossa gruda melhor na mesa.' }] },
        { nome: 'Paredes verticais', opcs: [
          { k: 'paredes', rot: 'Perímetros', unid: '(mínimo)', n: 1, int: true, dica: 'Quantas voltas de parede em cada camada.' }] },
        { nome: 'Paredes horizontais', opcs: [
          { k: 'camadas_topo', rot: 'Camadas sólidas: Topo', unid: '', n: 1, int: true },
          { k: 'camadas_base', rot: 'Camadas sólidas: Base', unid: '', n: 1, int: true }] },
        { nome: 'Qualidade (mais lento ao fatiar)', opcs: [
          { k: 'preencher_vaos', rot: 'Preenchimento de vão (paredes finas e frestas)', bool: true, n: 2, dica: 'Linha de largura variável onde as paredes não cabem: parede fina sai impressa.' }] },
        { nome: 'Avançado', opcs: [
          { k: 'costura', rot: 'Posição da costura', n: 2, sel: [['atras', 'Traseira'], ['solta', 'Onde o contorno começar']], dica: 'Onde cada volta de parede começa e termina. Traseira: a marquinha fica numa linha atrás da peça.' }] },
      ] },
      { nome: 'Preenchimento', icone: 'infill', grupos: [
        { nome: 'Preenchimento', opcs: [
          { k: 'preenchimento', rot: 'Densidade de preenchimento', unid: '%', n: 1, int: true },
          { k: 'padrao', rot: 'Padrão de preenchimento', n: 1, sel: PADROES }] },
        { nome: 'Reforço perto da parede', opcs: [
          { k: 'reforco_borda_mm', rot: 'Largura da faixa reforçada', unid: 'mm', n: 2, passo: 0.5, dica: '0 = sem reforço. Faixa junto da parede com preenchimento mais denso: forte e leve.' },
          { k: 'reforco_borda', rot: 'Densidade da faixa reforçada', unid: '%', n: 2, int: true }] },
        { nome: 'Pontes', opcs: [
          { k: 'pontes', rot: 'Pontes (direção que apoia nas duas pontas)', bool: true, n: 2 },
          { k: 'fluxo_ponte', rot: 'Taxa de fluxo da ponte', unid: '', n: 3, passo: 0.01 }] },
      ] },
      { nome: 'Saia e aba', icone: 'skirt+brim', grupos: [
        { nome: 'Saia', opcs: [{ k: 'saia', rot: 'Saia (uma volta em torno das peças)', bool: true, n: 1 }] },
        { nome: 'Aba', opcs: [{ k: 'aba', rot: 'Largura da aba', unid: 'mm', n: 1, passo: 0.5, dica: '0 = sem aba. A aba ajuda peça alta ou de base pequena a não soltar da mesa.' }] },
      ] },
      { nome: 'Material de suporte', icone: 'support', grupos: [
        { nome: 'Suporte', opcs: [
          { k: 'suporte', rot: 'Gerar material de suporte', bool: true, n: 1 },
          { k: 'suporte_so_mesa', rot: 'Suportes somente na mesa de impressão', bool: true, n: 1 },
          { k: 'angulo_suporte', rot: 'Limite para projeção', unid: '°', n: 2, int: true, dica: 'Parte mais deitada que isso ganha suporte.' }] },
        { nome: 'Opções de material de suporte', opcs: [
          { k: 'densidade_suporte', rot: 'Densidade do suporte', unid: '%', n: 2, int: true },
          { k: 'folga_suporte', rot: 'Distância de contato Z / XY', unid: 'mm', n: 3, passo: 0.05 }] },
      ] },
      { nome: 'Velocidade', icone: 'time', grupos: [
        { nome: 'Velocidade para movimentos de impressão', opcs: [
          { k: 'vel_parede', rot: 'Perímetros', unid: 'mm/s', n: 2 },
          { k: 'vel_externa', rot: 'Perímetros externos', unid: 'mm/s', n: 2, dica: '0 = igual aos perímetros.' },
          { k: 'vel_preenchimento', rot: 'Preenchimento', unid: 'mm/s', n: 2 },
          { k: 'vel_topo', rot: 'Preenchimento do sólido do topo', unid: 'mm/s', n: 2, dica: '0 = igual ao preenchimento.' },
          { k: 'vel_ponte', rot: 'Pontes', unid: 'mm/s', n: 2 }] },
        { nome: 'Velocidade para movimentos sem impressão', opcs: [{ k: 'vel_viagem', rot: 'Deslocamento', unid: 'mm/s', n: 2 }] },
        { nome: 'Modificadores', opcs: [{ k: 'vel_primeira', rot: 'Velocidade da primeira camada', unid: 'mm/s', n: 2 }] },
      ] },
      { nome: 'Avançado', icone: 'wrench', grupos: [
        { nome: 'Largura de extrusão', opcs: [{ k: 'largura_linha', rot: 'Largura de extrusão padrão', unid: 'mm', n: 3, passo: 0.01 }] },
        { nome: 'Fatiamento', opcs: [{ k: 'pe_elefante', rot: 'Compensação do pé de elefante', unid: 'mm', n: 2, passo: 0.05, dica: 'Encolhe a borda da 1ª camada, que espalha por estar esmagada na mesa.' }] },
      ] },
      { nome: 'Opções de saída', icone: 'export_gcode', grupos: [
        { nome: 'Arquivo de saída', texto: 'O G-code fatiado é guardado em <b>E:\\PROJETOS\\Impressora 3D\\PROGRAMA\\SAIDA</b> com a data no nome, e “Exportar G-code” baixa uma cópia. “Cartão SD” grava direto no cartão da impressora.' },
      ] },
    ],
  },
  'cfg-filamento': {
    icone: 'spool', tipo: 'filamento', paginas: [
      { nome: 'Filamento', icone: 'spool', grupos: [
        { nome: 'Filamento', opcs: [
          { k: 'filamento', rot: 'Diâmetro', unid: 'mm', n: 2, passo: 0.01 },
          { k: 'densidade_material', rot: 'Densidade', unid: 'g/cm³', n: 2, passo: 0.01 },
          { k: 'custo_kg', rot: 'Custo', unid: 'R$/kg', n: 1, passo: 1 }] },
        { nome: 'Temperatura', opcs: [
          { k: 'temp_bico_primeira', rot: 'Bico de impressão: Primeira camada', unid: '°C', n: 1, int: true },
          { k: 'temp_bico', rot: 'Bico de impressão: Outras camadas', unid: '°C', n: 1, int: true },
          { k: 'temp_mesa', rot: 'Mesa', unid: '°C', n: 1, int: true },
          { k: 'temp_bico_espera', rot: 'Temperatura de espera (no começo, antes do home)', unid: '°C', n: 3, int: true }] },
      ] },
      { nome: 'Resfriamento', icone: 'time', grupos: [
        { nome: 'Configurações da ventoinha', opcs: [
          { k: 'ventoinha', rot: 'Velocidade da ventoinha', unid: '%', n: 1, int: true },
          { k: 'ventoinha_desde', rot: 'Desabilitar ventoinha nas primeiras', unid: 'camadas', n: 2, int: true }] },
      ] },
    ],
  },
  'cfg-impressora': {
    icone: 'printer', tipo: 'impressora', paginas: [
      { nome: 'Geral', icone: 'printer', grupos: [
        { nome: 'Tamanho e coordenadas', opcs: [
          { k: 'mesa.0', rot: 'Formato da mesa: X', unid: 'mm', n: 1 },
          { k: 'mesa.1', rot: 'Formato da mesa: Y', unid: 'mm', n: 1 },
          { k: 'mesa.2', rot: 'Altura máxima de impressão', unid: 'mm', n: 1 }] },
        { nome: 'Começo da impressão', opcs: [{ k: 'purga', rot: 'Linha de purga na borda da mesa', bool: true, n: 2 }] },
        { nome: 'Calibração da sua BLU-3', opcs: [
          { k: 'ajuste_z', rot: 'Ajuste da altura do bico', unid: 'mm', n: 1, passo: 0.01, dica: 'Negativo = bico mais perto da mesa (quando não encosta). Positivo = mais longe (quando raspa).' },
          { k: 'fluxo', rot: 'Fluxo geral', unid: '%', n: 2, int: true },
          { k: 'fluxo_primeira', rot: 'Fluxo da primeira camada', unid: '%', n: 1, int: true },
          { k: 'purga_extra', rot: 'Força para sair material no começo', unid: 'mm', n: 1, passo: 1, dica: 'Filamento empurrado com o bico parado antes de imprimir (0 = desligado).' }] },
      ] },
      { nome: 'G-code customizado', icone: 'editor', grupos: [
        { nome: 'G-code de início', texto: 'O começo é montado pelo nosso fatiador com os números do perfil da BLU-3: bico morno (temperatura de espera) e mesa esquentando, <b>G28</b> (home), bico sobe 50 mm e vai ao canto, esquenta tudo, linha de purga na borda esquerda. Sem sonda: o <b>G29</b> vai comentado (tire o “;” se instalar um BLTouch).' },
        { nome: 'G-code de finalização', texto: 'Retrai, levanta o bico, leva a mesa para frente para apresentar a peça, desliga bico, mesa e ventoinha e solta os motores (M84 X Y E).' },
      ] },
      { nome: 'Limites da máquina', icone: 'wrench', grupos: [
        { nome: 'Usados na estimativa de tempo (como o PrusaSlicer)', opcs: [
          { k: 'acel', rot: 'Aceleração máxima ao extrudar', unid: 'mm/s²', n: 3 },
          { k: 'acel_viagem', rot: 'Aceleração máxima no deslocamento', unid: 'mm/s²', n: 3 },
          { k: 'jerk_xy', rot: 'Jerk máximo X e Y', unid: 'mm/s', n: 3 }] },
      ] },
      { nome: 'Extrusora 1', icone: 'spool', grupos: [
        { nome: 'Tamanho', opcs: [{ k: 'bico', rot: 'Diâmetro do bico', unid: 'mm', n: 1, passo: 0.05 }] },
        { nome: 'Retração', opcs: [
          { k: 'retracao', rot: 'Comprimento', unid: 'mm', n: 1, passo: 0.1, dica: 'Direct drive (a sua): 0,5 a 2 mm. Bowden: 4 a 6 mm.' },
          { k: 'vel_retracao', rot: 'Velocidade', unid: 'mm/s', n: 2 },
          { k: 'salto_z', rot: 'Levantar Z', unid: 'mm', n: 2, passo: 0.05 },
          { k: 'viagem_min_retracao', rot: 'Deslocamento mínimo após a retração', unid: 'mm', n: 3, passo: 0.5 }] },
      ] },
      { nome: 'Notas', icone: 'info', grupos: [
        { nome: 'Sua impressora', texto: '<b>TwoTrees BLU-3 V2 i3</b>: extrusora direta no bico (direct drive), mesa 235 × 235 × 280 mm, bico 0,4 mm, placa MKS Robin Nano com Marlin, <b>nivelamento manual</b> (sem sonda). Perfil de origem: o pacote do PrusaSlicer que já foi testado nela, em D:\\PROGRAMAS\\MY_AI\\08_HARDWARE_MAQUINAS_E_INTEGRACOES\\TwoTrees BLU-3 V2.' },
      ] },
    ],
  },
};

// chaves que pertencem a cada tipo de perfil (para "Salvar perfil" guardar só o que é daquele tipo)
export const CHAVES = {};
for (const [aba, def] of Object.entries(PAGINAS)) {
  CHAVES[def.tipo] = [];
  for (const p of def.paginas) for (const g of p.grupos) for (const o of g.opcs || []) CHAVES[def.tipo].push(o.k.split('.')[0]);
}

export function ler(aj, k) { const [a, b] = k.split('.'); return b === undefined ? aj[a] : aj[a]?.[+b]; }
export function gravar(aj, k, v) { const [a, b] = k.split('.'); if (b === undefined) aj[a] = v; else { aj[a] = [...(aj[a] || [])]; aj[a][+b] = v; } }

// desenha uma página; aoMudar(k, valor) é chamado a cada mudança
export function desenharPagina(el, pagina, aj, base, nivel, aoMudar, achada) {
  el.innerHTML = '';
  for (const g of pagina.grupos) {
    const fs = document.createElement('fieldset');
    fs.className = 'grupo';
    fs.innerHTML = `<legend>${g.nome}</legend>`;
    if (g.texto) { const p = document.createElement('p'); p.innerHTML = g.texto; p.style.cssText = 'margin:4px 0;color:var(--texto2);max-width:760px'; fs.appendChild(p); }
    let algum = !!g.texto;
    for (const o of g.opcs || []) {
      if (o.n > nivel && o.k !== achada) continue;
      algum = true;
      const v = ler(aj, o.k), vb = ler(base, o.k);
      const linha = document.createElement('div');
      linha.className = 'opc' + (JSON.stringify(v) !== JSON.stringify(vb) ? ' modificada' : '') + (o.k === achada ? ' achada' : '');
      linha.dataset.k = o.k;
      const cls = ['', 'simples', 'avancado', 'especialista'][o.n];
      let campo;
      if (o.bool) campo = `<input type="checkbox" ${v ? 'checked' : ''}>`;
      else if (o.sel) campo = `<select>${o.sel.map(([val, r]) => `<option value="${val}" ${val === v ? 'selected' : ''}>${r}</option>`).join('')}</select>`;
      else campo = `<input type="number" step="${o.int ? 1 : (o.passo || 1)}" value="${v ?? ''}">`;
      linha.innerHTML = `<i class="bola ${cls}" title="${['', 'Simples', 'Avançado', 'Especialista'][o.n]}"></i><label title="${o.dica || ''}">${o.rot}:</label>${campo}<span class="unid">${o.unid || ''}${JSON.stringify(v) !== JSON.stringify(vb) ? ` <span title="valor do perfil">(perfil: ${o.bool ? (vb ? 'sim' : 'não') : (o.sel ? (o.sel.find(s => s[0] === vb)?.[1] ?? vb) : vb)})</span>` : ''}</span>`;
      if (o.dica) linha.insertAdjacentHTML('beforeend', `<div class="nota-motor">${o.dica}</div>`);
      const inp = linha.querySelector('input,select');
      inp.addEventListener('change', () => {
        let val = o.bool ? inp.checked : o.sel ? inp.value : parseFloat(String(inp.value).replace(',', '.'));
        if (!o.bool && !o.sel) { if (isNaN(val)) { inp.value = v; return; } if (o.int) val = Math.round(val); }
        aoMudar(o.k, val);
      });
      fs.appendChild(linha);
    }
    if (algum) el.appendChild(fs);
  }
  if (!el.children.length) el.innerHTML = '<p style="color:var(--texto2)">Nada neste modo. Mude para Avançado ou Especialista (no alto) para ver mais opções.</p>';
}

// busca: devolve [{aba, pagina, k, rot}]
export function buscar(txt) {
  const t = txt.trim().toLowerCase();
  if (!t) return [];
  const out = [];
  const tira = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  for (const [aba, def] of Object.entries(PAGINAS)) for (const p of def.paginas) for (const g of p.grupos) for (const o of g.opcs || [])
    if (tira(o.rot + ' ' + g.nome + ' ' + p.nome).includes(tira(t))) out.push({ aba, pagina: p.nome, k: o.k, rot: o.rot, grupo: g.nome });
  return out;
}
