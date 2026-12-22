# Mimetismo de G-code pelo RIP (21/12/2026)

O RIP leu as 5 extensões de G-code instaladas no VS Code do Doug e comparou com o Mesa 3D.
Relatório: `RIP STUDIO…/documentos/dossies/mimetismo-gcode-mesa3d.md`.

## O que o Mesa 3D ganhou (PROGRAMA/web/gcode-ferramentas.mjs + ferramentas-gcode.html)
| Ferramenta | Veio de | Como usar |
|---|---|---|
| Arcos G2/G3 (I/J/K ou R, 3 planos, hélice) também no visualizador 3D | G-Code Viewer & Editor, Zovo, Genius | automático em `gcode.js` |
| Ciclos de furação G81–G89/G73 nas estatísticas | G-Code Viewer & Editor | Ferramentas de G-code → 3 |
| Receitas para identificar o programa que gerou o arquivo (16 fatiadores/CAM) + firmware | Zovo, 3MF Preview | → 2 |
| Estimativa escrita pelo fatiador (Cura, Prusa, Orca, Bambu, S3D, ideaMaker, KISSlicer) | Zovo | → 3 |
| Peso pelo diâmetro e densidade, tabela de ferramentas, faixa de F e S, pausas G4 | Zovo, G-Code Viewer & Editor | → 3 |
| Miniaturas embutidas (PNG/JPG/QOI) | 3MF Preview | → 5 |
| 3MF fatiado (Bambu/Orca): G-code, miniaturas e configurações, sem biblioteca | 3MF Preview | abrir .3mf |
| Pico de fluxo por camada e por tipo, lista acima do limite | Zovo (Pro) | → 6 |
| Estrutura: programas O####, ferramentas, operações CAM, camadas | G-Code Viewer & Editor | → 7 |
| Validação + correções (minúsculas, vírgula, X.5, G01, vários comandos) | G-code Genius | → 8 |
| Formatador seguro, renumerar N (GOTO/M97/M99 e checksum *nn), remover N | G-Code Viewer & Editor, Genius | → 8 |
| Transformar: mover, escalar, girar, espelhar (arcos invertem sentido) | G-code Genius | → 8 |
| Dicionário G/M com diferenças Marlin × Klipper × Fanuc × LinuxCNC | G-Code Viewer & Editor | → 9 |
| Comparar dois arquivos (hash, comandos, diferenças, configurações do fatiador) | 3MF Preview, Zovo (Pro) | → 10 |
| Resumo de vários arquivos em CSV | Zovo (Pro) | → 11 |

## Fica de fora (honesto)
- STEP/IGES (o thingraph usa OCCT em WebAssembly, ~7,6 MB). Fica como próximo passo.
- Sincronizar editor ↔ vista por clique e seleção em caixa (Genius): o Mesa 3D não tem editor de texto embutido.
- Arquivo binário .bgcode.

## Testes
`node PROGRAMA/web/gcode-ferramentas.test.mjs` → 37/37. O visualizador `gcode.js` foi conferido com um arco G2 (32 segmentos, Y máx 5,00).

## Reverificação (21/12, noite) — bibliotecas e técnicas das extensões
| Técnica/biblioteca nas extensões | Quem usa | Mesa 3D |
|---|---|---|
| three.js r180 + InstancedMesh (milhões de segmentos) | 3MF Preview, Zovo, Genius, thingraph | já tinha (gcode.js usa InstancedMesh) |
| Análise em Web Worker (tela não trava) | 3MF Preview, Zovo, thingraph | **acrescentado**: `gcode-ferramentas-worker.mjs` para arquivos > 2 MB |
| ZIP do 3MF (fflate / JSZip / pako) | 3MF Preview, thingraph | leitor próprio com DecompressionStream (sem biblioteca) |
| Tempo com aceleração | (as extensões usam só o avanço F — o Zovo avisa isso) | a página agora mostra os dois: planejador do Mesa 3D (aceleração/jerk) e só avanço |
| Linhas grossas (LineSegments2/LineMaterial) | thingraph | não (o visualizador desenha tubos próprios) |
| OCCT em WebAssembly (STEP/IGES) | thingraph | **não** — continua de fora (7,6 MB de wasm) |

**Arena com arquivos reais** (29 G-codes em `PARA_IMPRESSORA`): 29/29 lidos sem erro, todos identificados como Mesa 3D;
camadas e filamento iguais aos do visualizador em 29/29; tempo só pelo avanço fica em média 34% abaixo do tempo com
aceleração — por isso a página mostra os dois. Testes: 38/38.

## Rodada 3 — ações da vista (equivalente às ações por item do Video Hunter)
Nas extensões: reproduzir a impressão (Zovo, Genius, G-Code Viewer & Editor), captura de tela (thingraph), clicar no
movimento e ir para a linha (Zovo, Genius). Na página Ferramentas de G-code → 4:
▶ Reproduzir / ⏸ Pausar (com velocidade e marcador do bico), 📷 Captura (PNG), e clique num movimento → linha original do
G-code (inclusive dentro de arcos G2/G3) com a explicação do comando. Conferido em teste de tela (arco → linha 9).

## Rodada 4 — visão do RIP sobre as telas reais das extensões
O RIP abriu os webviews REAIS de 4 extensões (o 5º, G-code Genius, não tem tela: é editor/comandos) com um
"VS Code de mentira" e o seu cubo.gcode, e a página do Mesa 3D no mesmo navegador; comparou os controles.
Faltavam no Mesa 3D (e entraram na seção 4/4b): ponto da impressão arrastável, velocidade de reprodução com nome,
Cor por (camada, tipo de movimento, velocidade/mapa de calor, altura Z, ferramenta T), só a camada atual,
esconder deslocamentos, Ler como (automático/impressora/CNC), zoom (+/−, roda do mouse, Shift+arrastar), Ajustar,
Relatório (CSV), Recarregar, seletor de placa do 3MF e **Retomar a impressão a partir de uma camada** (do Zovo Pro).
A própria visão achou um erro: com arquivo grande, a cor por velocidade estourava a pilha (Math.max(...)) — corrigido.
Resta só "placa", que aparece apenas com 3MF de várias placas. 42/42 testes.
