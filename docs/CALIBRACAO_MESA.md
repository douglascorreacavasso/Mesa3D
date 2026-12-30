# Calibração guiada da mesa — quatro cantos

Acesso: **Extras da BLU-3 → Calibrar mesa · 4 cantos**, ou pelo botão no painel USB.

1. Conecte somente a impressora correta, ociosa, e revise as dimensões e origem do perfil. Faça homing pelo painel físico, observe fins de curso, mantenha mesa livre e folga do bico. Confirme esses quatro requisitos no assistente.
2. **Modo padrão: painel físico + leitura M114.** Use o painel para posicionar a máquina em um canto com folga. Autorize apenas a leitura de posição lógica. Observe fisicamente o canto, confirme a caixa visual e registre. O programa faz nova leitura antes do registro; em caso de divergência, exige nova observação. Compatibilidade de leitura não implica homologação de movimento.
3. **Modo incremental:** disponível somente com firmware Marlin identificado pelo mecanismo de segurança existente, perfil cartesiano confirmado explicitamente no controle próprio e confirmações físicas. Cada clique autoriza um passo único em um único eixo: 0,02–20 mm X/Y, 0,02–2 mm Z. O servidor verifica M114, margens nominais, Z ≥ 5 mm, M119 e fim de curso correspondente, executa G90/G1, aguarda M400 e confirma M114. Não existe busca contínua de fim de curso, movimento automático a um canto, homing automático, extrusão, aquecimento ou escrita EEPROM. Em erro a sessão pausa e exige reavaliação.
4. Registre frente esquerda, frente direita, fundo direita e fundo esquerda nessa ordem, confirmando fisicamente cada ponto. Referências XY exibidas são pontos internos nominais; não são alvos automáticos nem posições de batente. Se o firmware reportar coordenada manual fora do nominal, o documento sinaliza a divergência, mas não usa esse valor para comandar movimento.
5. Com quatro cantos registrados, salve o levantamento separado. O envelope XY observado descreve apenas os quatro pontos selecionados; não certifica dimensões físicas ou limites absolutos do equipamento. M114 confirma posição lógica reportada, não deslocamento mecânico nem exatidão do nivelamento. Nenhuma dimensão ou perfil nominal é alterado.
6. Pausar/cancelar impede novas ações; não é uma parada de emergência. Em risco, use o painel físico da impressora. Após reconexão, mudança de firmware ou perfil, cancele e reinicie o levantamento.

O recurso anterior de geração de arquivo de nivelamento continua separado do guia USB: somente exportação para revisão, sem envio automático.

**Validação desta candidata:** transporte sintético e teste de interface com API fictícia; sem homologação de hardware ou ampliação de firmware ativo. Sessões guardadas por conexão e revisão, saída em arquivo independente `DADOS/calibracao_mesa/<id>.json`. Não há alteração automática de perfis nem movimentação real em testes.
