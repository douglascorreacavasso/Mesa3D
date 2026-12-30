# Bancada de pesquisa — OrcaSlicer, CuraEngine e TwoTrees BLU-3 V2

Candidato **offline**, 30/12/2026. Nenhum firmware, EEPROM, movimentação, aquecimento ou impressão foi executado. Perfil declarado não é verificação física. As credenciais de host, macros de impressão e configurações de outra máquina não serão absorvidas.

## O que realmente existe nas fontes oficiais

| Fonte | Evidência | Consequência |
|---|---|---|
| [TwoTrees, comparação BLU-3/BLU-5](https://twotrees3d.com/pages/compare-blu-3-blu-5) | BLU-3 nominal 235×235×280 mm, G-code | O envelope nominal coincide com Mesa3D, mas não confirma revisões, modificações ou folgas reais. |
| [TwoTrees, firmware](https://br.twotrees3d.com/pages/firmware-download) | fabricante exige placa/versão/drivers correspondentes | Não atualizar/flashear. Nome e porta USB não identificam placa. |
| [Marlin, README BlueR](https://github.com/MarlinFirmware/Configurations/blob/import-2.1.x/config/examples/Two%20Trees/BlueR/README.md) | upstream BlueR V2 é o BlueR de caixa; upstream V3 era vendido como BlueR V2 | Revisão comercial e índice do firmware não são sinônimos. |
| [Marlin BlueR V2](https://github.com/MarlinFirmware/Configurations/blob/import-2.1.x/config/examples/Two%20Trees/BlueR/BlueR%20V2/Configuration.h), [V3](https://github.com/MarlinFirmware/Configurations/blob/import-2.1.x/config/examples/Two%20Trees/BlueR/BlueR%20V3/Configuration.h) | fontes de configurações alternativas; ambas têm volume nominal 235×235×280, baud configurado 250000, Y mínimo -5, máquina monoextrusora; placa/drivers condicionais | Nem baud nem placa/dialeto podem ser presumidos. Manter área de análise positiva e os limites conservadores do Mesa3D; não aumentar limites de aquecimento porque o firmware de referência tem outro máximo. |
| [Cura 5.14.1 BlueR](https://github.com/Ultimaker/Cura/blob/5.14.1/resources/definitions/two_trees_bluer.def.json) | perfil genérico 230×230×280, Marlin herdado, retração 8 mm / 50 mm/s, fluxo de referência 90%, variant 0.4 e famílias PLA/PETG/TPU/ABS | **Não importar para a direct-drive declarada**, cujo perfil local tem 1,5 mm / 35 mm/s. A menor área pode servir para comparação conservadora. A diferença de fluxo/temperatura é pauta de teste, e não um ajuste a promover por comparação documental. |
| [Orca v2.5.5 catálogo TwoTrees](https://github.com/OrcaSlicer/OrcaSlicer/blob/v2.5.5/resources/profiles/TwoTrees.json) | árvore completa sem truncamento: apenas SK1 e SP-5 Klipper; presets 256³ e 310×310×350, macros `START_PRINT`/`END_PRINT` Klipper | Não transferir nenhum dos dois para a BLU-3 Marlin. Criar perfil próprio declarativo e comparar estático antes de considerar teste físico. |

Os hashes SHA-256 de cada arquivo consultado, versões e fontes estão em `PROGRAMA/motores_embutidos/FATIADORES-FONTES.json`. Isto é uma **auditoria de parâmetros**, não cópia de firmware ou de binários de terceiros.

## O que aproveitar

1. **OrcaSlicer**: [CLI headless](https://github.com/OrcaSlicer/OrcaSlicer/wiki/cli_mode) permite inspeção de malha, detecção de faces planas e fatiamento sem GUI. [Guia oficial de calibração](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide) organiza validação de extrusão, temperatura, fluxo, vazão máxima, retração e pressão. Prioridade são testes independentes e recepção de evidência real; pressure advance, ajuste de firmware ou velocidade não são automáticos porque não sabemos se estão implementados no aparelho.
2. **CuraEngine**: [engine dedicado](https://github.com/Ultimaker/CuraEngine), [geração de caminhos](https://github.com/Ultimaker/CuraEngine/wiki/Generating-Paths) e [cortes](https://github.com/Ultimaker/CuraEngine/wiki/Slicing) são boa referência para auditoria de regiões estreitas, paredes, suporte, preenchimento e deslocamentos sobre material. O modo CLI recebe definições JSON, portanto casar exatamente o motor executado com a versão e herança dos perfis Cura. O endpoint GitHub `releases/latest` do repositório engine sozinho consultado indicou tag antiga 2.7.0; **não usar como se fosse o engine da GUI Cura 5.14.1**.
3. **PrusaSlicer 2.9.5 / SCAN3D**: mantêm-se os motores existentes, compartilhando a geometria, a auditoria de G-code e as métricas. Não criar outras janelas nem reinstalar todo o aplicativo quando apenas um motor reutilizável for necessário.

### Licenciamento e embalagem

OrcaSlicer é AGPL-3.0, CuraEngine AGPL-3.0, a GUI Cura LGPL-3.0, Marlin Configurations GPL-3.0. As ferramentas devem permanecer identificadas com autoria, licença e fonte correspondente; binário portátil de terceiros só deve ser redistribuído após comprovar procedência e obrigações da licença, sem falsamente atribuir autoria ao Mesa3D. Não incluímos código-fonte de terceiros nem seus binários neste candidato. Os arquivos gerados pelos motores passariam pela mesma auditoria estática já existente. O ZIP Windows portátil Orca 2.5.5 é ~204 MB e já há Prusa; só embutir após comprovar vantagem concreta e evitar duplicação desnecessária. CuraEngine pode ser componente isolado mais leve que a GUI completa, mas o conjunto motor/definições precisa ser validado.

## Candidato implementado

- `pesquisa_fatiadores.py`: catálogo verificável de fontes, comparação dimensional/dialeto/retração de presets, avaliação G-code em memória (nunca executa comando físico), e bancada com a mesma malha nos motores internos disponíveis.
- Rotas `GET /api/pesquisa/fatiadores`, `POST /api/pesquisa/avaliar_gcodes`, `POST /api/pesquisa/bancada`. A avaliação de arquivos externos usa textos explicitamente fornecidos no pedido e não presume mesma origem ou geometria.
- Bancada gera relatórios compartilhando os parâmetros nominais, registra hashes de modelo, parâmetros e saída, métricas de deposição, retração, trajetórias e pré-checagem. Recibo local em DADOS/laboratorio-fatiadores; não escreve perfis, firmware ou G-code bruto no recibo. Caso um motor esteja ausente, registra ausência; não substitui por simulação e não inventa resultado.
- Não existe promoção automática por métrica: menor trajetória pode prejudicar resistência ou superfície, portanto os resultados são evidência de laboratório. A lista de motores diferencia incorporado/referência ainda não incorporada.
- Recomendações são para revisão e experimentação offline; homologação física exige verificação do aparelho, material, nozzle, revisão, origem, aquecimento, nivelamento e documentação da impressão.

## Próximas etapas

Executar o mesmo STL em motores headless verificáveis, com parâmetros nominais equivalentes e recibos de geometria/configuração. Registrar as diferenças estáticas mais os casos reprovados sem enfraquecer o analisador. Incluir casos geométricos (parede fina, ponte, suporte) e diagnosticar a vantagem concreta de uma estratégia fora do caminho de impressão real. Depois, preparar candidatos Windows independentes com código-fonte correspondente e homologar o pacote sem hardware antes de integrar à distribuição.

## Prova experimental em motores externos oficiais (Linux, sem hardware)

Os hashes e resultados estão em `docs/EVIDENCIA_LAB_ORCA_CURA.json`. OrcaSlicer 2.5.5, executado de AppImage oficial validado, inspecionou cubo sintético de 20 mm e fatiou 100 camadas com `--slice 0 --strict` usando referência Marlin Ender-3 S1 e parâmetros nominais isolados da Mesa3D, não um perfil BLU-3 homologado. O primeiro G-code foi bloqueado por três comandos M201/M203/M205. A opção oficial `emit_machine_limits_to_gcode=false` corrigiu a emissão sem remover linhas por filtro pós-processamento; nova execução produziu 100 camadas, 3584 depósitos, 1199,0992 mm de filamento estimado, 3,5764 g e zero alertas estáticos. Nenhuma configuração de máquina foi enviada a uma impressora. Tempo e consumo são estimativas, não medições físicas. O binário Windows correspondente não foi executado.

Cura 5.14.1: AppImage oficial validado; executável interno CuraEngine e perfil genérico BlueR tiveram hashes verificados. A execução `help` confirmou versão/licença. O subprocesso isolado realizou cálculo de 100 camadas e retornou código 2 por falta de valores de `roofing_layer_count` e, na tentativa seguinte, `flooring_layer_count`. Não produziu G-code utilizável. Portanto, o CuraEngine precisa de valores integralmente resolvidos, não apenas apontamento do JSON de definição. Não é motor embutido no candidato Windows. Próximo passo: avaliar o resolvedor oficial Cura e sua interface `-r` de parâmetros resolvidos, preservar fonte/licenças completas e testar pacote nativo mínimo antes de integrar ao seletor. Não copiar perfil ou parâmetros de firmware por similaridade de nome.

### Segunda rodada: CuraEngine produziu o mesmo cubo completo

O bloqueio inicial de parâmetros foi resolvido para esse ensaio por herança dos defaults oficiais — 739 valores de máquina e 40 da extrusora — e ajustes nominais explícitos de material, geometria, densidade/linha de preenchimento e velocidade. Isso **não** reproduz todas as fórmulas dinâmicas ou os perfis materiais completos do frontend Cura. Primeira geração sem cabeçalho de homing: G-code não vazio, mas reprovado com 18.248 alertas. A configuração de início/fim foi corrigida na geração, mantendo o auditor intacto. Segunda geração: 190.230 bytes, 100 camadas, 2.331 depósitos, 1.191,1237 mm de filamento, 0 alertas, estimativa de 1.232,164 s, sem autorização de envio. Repetição via interface oficial `-r` de JSON de valores resolvidos retornou o mesmo SHA-256 `efa1b1204228c1aec443fa3839f0b21a34dd5fdbb375b8802db748a7d29bbea6`. A prova ainda é Linux e estática, não impressora/Windows.

Reprodução: `python PROGRAMA/cura_lab.py --package <raiz extraída do AppImage oficial validado>` (gera o cubo sintético conhecido automaticamente). Valida hashes de 5 arquivos de perfil, 8 bibliotecas e executável, arquivos ausentes ou modificados recusados. Referência do formato de `-r`: [CommandLine.cpp, fonte 5.14.1](https://github.com/Ultimaker/CuraEngine/blob/5.14.1/src/communication/CommandLine.cpp#L337-L359). O executável, perfis e bibliotecas continuam fora do GitHub da Mesa3D. Quatro testes novos de integridade/desvio de caminho, além dos oito anteriores, foram aprovados. Próxima etapa Windows exige CI com pacote oficial verificado, hashes correspondentes aos arquivos Windows, licença AGPL e fonte correspondente, teste de CLI real por arquitetura, comparação do mesmo cubo e pacote mínimo; somente então é justificável adapter de uso no instalador. Não conectar ao dispositivo nem ligar o motor às rotas produtivas durante essa pesquisa.

## Rodada Windows: quatro motores reais, mesma moldura nominal

CI [52660661579](https://github.com/douglascorreacavasso/Mesa3D/actions/runs/52660661579) encerrou Orca e Cura em sucesso; cada job também executou os motores internos. O perfil donor Orca não era legível no ZIP Windows: na segunda tentativa foram obtidos apenas nove JSONs oficiais de origem com hashes Git verificados, fora do repositório e da máquina do usuário. O executável foi verificado no pacote oficial. Cura foi extraído do instalador com 7-Zip sem instalar. Fixture sintética: SHA 740aae65198fdbc91001c43857d814d2df9a934d00e0a8f52ca227866f51dda3, 192 vértices, 400 triângulos, 20×20×5 mm, 25 camadas de 0,20 mm, paredes de 0,45 mm, 205/60 nominal, sem aprovação física.

| Motor | Camadas / alertas | Depósitos | Extrusão líquida mm | Retração mm | Viagens mm |
| --- | ---: | ---: | ---: | ---: | ---: |
| SCAN3D | 25 / 0 | 10900 | 177,984 | 1126,5 | 5187,3763 |
| PrusaSlicer 2.9.5 | 25 / 0 | 2500 | 120,1743 | 189 | 1675,1168 |
| OrcaSlicer 2.5.5 | 25 / 0 | 2400 | 104,7768 | 189,0003 | 1693,757 |
| CuraEngine 5.14.1 | 25 / 0 | 1300 | 133,261 | 153 | 1009,4489 |

Orca gerou primeiro três alertas M201/M203/M205; a bancada reconheceu que eram exclusivamente limites de máquina e alterou a opção autorizada pela fonte `emit_machine_limits_to_gcode=false`, gerou novamente e auditou os 25 níveis sem alertas, sem reescrever G-code. Cura variou viagens e retrações entre repetições: uma primeira rodada verde mediu 982,566 mm/150 mm, e a segunda 1009,4489 mm/153 mm; depósitos e extrusão foram idênticos. Isso impede prometer byte a byte determinismo do motor, mas a comparação estática nominal continua válida. Não eleger vencedor físico ou promover configuração pela quantidade de material. Os resultados oficiais completos estão em `docs/EVIDENCIA_MOLDURA_WINDOWS.json`; nenhuma impressora foi acessada. Integração/distribuição de componente ainda depende da fonte correspondente e manifesto de todos os arquivos, preservando licenças. Nenhum binário externo foi redistribuído por CI.
