# Bestiário FDM – revisão R10 consultiva

Base de integração: `89159f21069f30b2468e57427464a0c6533942a3` (PR #41 R9). A base de 61 casos e 58 fontes da PR #42 já está presente, com conteúdo JSON semanticamente equivalente. Não há alteração do catálogo, grafo, perfis, firmware, spooler ou controle físico.

- Uma negação antes de uma ocorrência não cancela automaticamente outra ocorrência positiva do mesmo sintoma. Exemplo: “sem fumaça no começo, agora fumaça pela placa” permanece crítico.
- Os cartões da consulta passam a explicar quais termos do catálogo foram associados à mensagem atual e quais vieram do caso anterior; esses termos **não** constituem diagnóstico confirmado.
- “Limpar conversa” apaga apenas a conversa transitória desta página, não o banco de conhecimento ou os relatos locais previamente salvos; “Continuar” é desabilitado sem relato anterior.
- Testes executados no Node em nuvem: 30 consultas históricas e 12 novas verificações de contexto/evidência, sem porta física. Também foi validada a sintaxe JS.
- O teste navegável inicia somente o handler HTTP nativo com diretório temporário, bloqueando POST e requisições externas; no executor de nuvem o Chromium estava indisponível e a instalação não foi concluída. O workflow da PR é o gate de navegador, não presumido homologado.

Não confere segurança física. A parada permanece a prioridade diante de sintomas críticos.
