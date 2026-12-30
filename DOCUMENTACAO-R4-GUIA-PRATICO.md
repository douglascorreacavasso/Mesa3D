# Mesa3D — R4: guia prático, bancada compacta e isolamento

- Guia consultivo de seis materiais e sete superfícies, com faixas indicativas limitadas pela capacidade informada, alertas de material desconhecido/superfície danificada e fontes públicas.
- Leitura estática de G-code: primeira deposição, primeira camada marcada, última deposição, elevação final e alvos de aquecimento. Não controla impressoras, não prova nivelamento físico nem modifica arquivos.
- Modo Simples recolhe seis ações técnicas secundárias; botão Mais ferramentas e modos avançados preservam acesso; divisão de objetos permanece visível.
- Importação, divisão em componentes desconectados, seleção ou isolamento de uma peça, desfazer, escala uniforme por mm/cm com prévia XYZ, duplicação e preenchimento nominal 100%.

## Validação
9 verificações de interface do guia e 7 de manipulação em Edge isolado; sem erros JS nem comandos físicos. Importação STL sintético com três componentes, isolamento 6×4×8 mm, escala para 9×6×12 mm e 11,25×7,5×15 mm, duas cópias e preenchimento 100%. 19 scripts de regressão existentes executados com êxito (test-gallery.mjs é um módulo de interface, não bateria Node independente). Conferência estática de G-code real: primeira camada nominal 0,29 → 0,39 mm; pequena purga anterior 0,6 mm de filamento; elevação de 0 → 50 mm. Não constitui validação de impressão física. Nenhum perfil, firmware ou canal de impressora alterado.
