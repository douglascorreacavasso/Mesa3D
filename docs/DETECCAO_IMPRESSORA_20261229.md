# Mesa3D: detecção e primeira conexão (candidato)

## Fluxo operacional

1. Ao abrir a bancada, **Detectar impressora** fica visível e a detecção de portas COM começa automaticamente. Inventário inicial e atualização periódica não abrem nenhuma COM.
2. Uma ou mais portas são candidatas, não identidade da impressora. Escolha a porta e pressione **Sim, revisar conexão**. **Não, depois** adia sem executar ação.
3. Sem COM, responda **Sim, está ligada — busca profunda** se o equipamento estiver conectado. A busca PnP lê somente dispositivos presentes do Windows, reconsulta COM e indica possíveis pontes/drivers sem COM; pode orientar a conferir cabo USB de dados e driver. Não instala drivers nem envia G-code.
4. Revise porta, perfil, dimensões físicas e velocidade no painel. Só depois do botão de conexão e confirmação explícita, com a impressora ociosa, o código existente pode abrir a porta e consultar o firmware. A abertura serial pode reiniciar uma placa via DTR. Nunca sonde todas as portas em lote; somente a COM escolhida e ainda presente.
5. A conexão que respondeu ao protocolo não demonstra integridade física, compatibilidade mecânica ou segurança para mover/imprimir. Consulta de sensores, teste de eixos, extrusão e envio de impressão continuam ações separadas do operador.
6. **Diagnóstico do ambiente** significa verificar resposta do servidor, versão e inventário COM sem conexão física. Não equivale a autodiagnóstico do hardware. O guia passo a passo começa pela detecção, depois preparação, fatiamento e revisão.

## Progresso e segurança

As porcentagens são frações de etapas comprovadamente concluídas, não estimativas de tempo do firmware: inicial (consulta COM + classificação: 2 etapas), aprofundada (PnP + COM + classificação: 3 etapas). Consulta física autorizada usa barra indeterminada até a resposta. Erro/timeout não é conclusão e não significa ausência de impressora. No modo demonstração não se consulta o hardware.

O antigo aviso inicial só comparava inventários **depois** da primeira coleta: uma impressora já conectada não acionava aviso. Nesta revisão o inventário inicial também produz estado visível. Sondagem antiga em lote e sondagem automática por variável de ambiente deixam de estar disponíveis neste fluxo.

## Qualificação

Ensaio unitário de backend e de estados/componente JavaScript com dados sintéticos. Teste Chromium adicional intercepta todos os endpoints (nenhuma porta real). **Não é homologação física, driver universal, teste da janela WebView2 instalada ou liberação automática de impressão.** Integrações de motores, layout/moldura e catálogo de peças são entregas separadas.
