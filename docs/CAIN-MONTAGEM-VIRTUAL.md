# CAIN - Laboratorio consultivo de montagem virtual

Candidato sobre Mesa3D v3.3B, base b311fa2b56df2f517cd250d9664dc48dad28588f.
O novo botao do editor abre somente fixtures virtuais benignas: suporte de etiqueta generico, organizador, bandeja, precedencia bloqueante. Nenhuma geometria de um arquivo do usuario e importada, modificada ou exportada. Nao chama dispositivo, servidor de impressao, G-code, STL, API ou perfil. O launcher, icone, firmware, conectividade e controle da impressora nao sao modificados. A interface e consultiva e o planejador DFS existente continua padrao.

## Pipeline verificavel
- Contrato fechado: fixture, seed, base A/auto, metodo, 5-15 posicoes, orcamentos limitados e ate tres ordens triadas.
- Usa os motores existentes assemblyReport, planAssemblySequence, makeLinkTrajectory, screenAssemblySequences e assemblyManual. O suporte generico usa generateConnectors e auditConnectorMesh reais; os outros cenarios sao volumes abstratos com vinculos sinteticos, nao encaixes fisicos validados.
- Valida conectividade, precedencia e ordem; compara DFS nativo, A* e CAIN R24 opcional (bundle congelado SHA c54cf06603c864e7dbb878e14e7794f2ea9273d86d38981059ad5af43388820c).
- Rejeita contato antecipado, cruzamento, containment, indeterminacao ou triagem incompleta. Uma hipotese de ordenacao por obstaculo nao pretendido pode replanejar uma vez; conflitos sem alternativa se abstem. Sem certeza continua, dimensional, resistencia ou seguranca fisica: geometricValidated=false em todos os resultados.
- Web Worker local cancelavel, feedback util/nao util limitado a 96 assinaturas locais de fixtures; prioriza visualmente preferencias no mesmo contexto sem modificar modelos, pesos ou memoria central. Exporta apenas recibo JSON reproduzido integralmente antes do download.

## Evidencia congelada
30 contextos sinteticos novos, oraculo exaustivo de ordens e triagem discreta; 3 metodos, maximo 3 ordens, mesmos parametros de amostragem e orcamento por ordem. SHA do relatorio bruto 0bdaa9074b487cf1eeed4722eee6bf9ab7c1b74b13b31f439e328cd578814159.
| Metodo | Ordens validas | Contextos possiveis completos (16 possiveis) | Invalidas | Macro aplicada |
|---|---:|---:|---:|---:|
| DFS nativo | 34 | 16 | 0 | 0 |
| A* | 23 | 10 | 0 | 0 |
| R24 | 21 | 10 | 0 | 0 |

A* e R24 tiveram desempenho inferior a DFS; nao ha ganho demonstrado e nao se promovem a padrao. Estados visitados do DFS e transicoes do planejador tipado sao unidades diferentes, nao comparadas diretamente. Abster-se em orcamento insuficiente e comportamento correto. Nao e evidência de generalizacao para projetos fisicos.

QA fonte: 284 testes passaram, inclusive 13 novos, regressao assembly/collision/preview. Edge isolado (servidor HTTP estatico, sem servidor da impressora) verificou a entrada real do editor, native 2 alternativas, R24 1 apos rejeicao de ordem por obstaculo, abstençao bloqueante, feedback, download/validacao de recibo, zero chamadas API e zero erros de pagina. Requisicao injetada do antivirus bloqueada pelo contexto de teste; nenhum acesso externo. Nao testamos dispositivo, impressao ou shell executavel por esta mudanca.
