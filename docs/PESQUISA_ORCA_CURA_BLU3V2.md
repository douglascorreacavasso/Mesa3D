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
