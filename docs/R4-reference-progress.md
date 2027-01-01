# Mesa3D — referência dimensional e telemetria opcional (R4)
 
Esta revisão incremental depende da base cumulativa R10 (Bestiário) e preserva o controle USB R9. Não altera perfil de impressão, firmware, calibração física ou material.

## Referência dimensional
- A referência é escolhida explicitamente: dimensão da orientação atual da mesa ou dois pontos medidos na mesma malha.
- A confirmação de fidelidade da geometria/orientação e a validação de cena impedem aplicação cega.
- A segunda medida ortogonal é opcional. Divergência além da tolerância bloqueia a escala uniforme; não deforma automaticamente a peça.
- A previsão em X/Y/Z é calculada, não certifica medidas físicas. Transformações de conjunto preservam posições relativas. Z offset, compensação, folga e calibração permanecem separados.

## USB e M73
- M73 é telemetria opcional. Só poderá ser suprimido se uma declaração M115 Marlin válida e confirmada indicar PROGRESS:0 de forma não conflitante.
- Com PROGRESS:1 o texto permanece. Se não houver evidência confiável, o arquivo é bloqueado antes de enviar; sintaxe ambígua também é bloqueada.
- A pré-checagem compara ambas as trajetórias, preserva todas as linhas que não contêm M73, mantém os slots de linha e vincula a confirmação à entrada, à saída e à conexão declarada.
- Falhas de firmware não são ignoradas; não há reconexão ou repetição automática. O resultado de um controlador ou simulador não é garantia de segurança mecânica ou qualidade física.

## Testes
Executar em PROGRAMA os testes sintéticos de referência, callbacks e compatibilidade USB:
```
python -B test_r4_reference_progress.py
node web/test-reference-progress.mjs
node web/test-reference-ui.mjs
```
O teste USB usa apenas uma porta sintética, e intercepta a camada nativa Windows com um adaptador que falha se for acionado. Nenhum arquivo de usuário, impressão real ou perfil específico faz parte desta revisão.
