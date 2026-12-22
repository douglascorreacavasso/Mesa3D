# Aprendizado local de resultados relatados

O campo adicional `aprendizado_relato` resume resultados do próprio grafo de
experiências, sem mudar a pontuação diagnóstica ou comandar uma impressora.
Compara apenas impressora, material, perfil, sintoma, hipótese e conjunto de
evidências iguais. Usa frequência beta-binomial suavizada (Beta(1,1)),
com indicador de dispersão Wilson sobre os relatos. Relatos textualmente
idênticos não aumentam o suporte; menos de 20 casos únicos, contexto ausente
ou não testado: abstenção. Sem modelo neural, sem migração e sem telemetria.

Os dados são relatos autodeclarados; associação não implica causalidade.
O intervalo é descritivo sob a hipótese de independência e não corrige viés
de seleção, dependência entre relatos ou alterações não registradas do perfil.
Nenhuma sugestão vira instrução automática; nenhuma configuração é alterada.
A avaliação não lê nem publica bases de uso. Reversão: deixar de usar a
branch, mantendo a mesma estrutura de dados.

## Evidência

`cd PROGRAMA && python -m unittest test_aprendizado_diagnostico test_conhecimento`
exercita o grafo SQLite descartável, predição a partir de 80 observações
sintéticas, deduplicação e 40 rótulos posteriores não inseridos no banco.
Brier 0,160204 contra 0,25 da previsão neutra 0,5 nessa distribuição
simulada. O baseline operacional de regras continua inalterado; nenhuma
melhoria em impressora física foi medida. Próxima validação: separar por
operador/lote e reservar impressoras e materiais inéditos; reportar
cobertura e Brier apenas onde houver suporte, com abstenção explícita.
