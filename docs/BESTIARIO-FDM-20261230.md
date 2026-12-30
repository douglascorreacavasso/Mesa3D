# Bestiário FDM/FFF e chat consultivo Mesa3D

Versão 2026.12.30-r1: 61 cenários, 17 categorias, 58 fontes verificáveis. Cada ficha contém hipóteses, checagens discriminantes, correções priorizadas e links. Base em `PROGRAMA/web/bestiario-fdm.json`, embutida no próprio aplicativo e lida ao abrir Conhecimento; não depende de internet, API externa ou treinamento de pesos. Sem enviar comandos: consulte, diferencie, altere **um parâmetro por vez** em teste seguro, registre desfecho observado e só depois valide aprendizado. Feedback do chat é relato local não validado, separado da base e do grafo. Caso crítico exige ação humana e não oferece movimento, aumento de temperatura ou desativação de proteção.

## Cenários concretos

- Fio voltou para o bico e não aderiu: diferenciar Z alto, superfície e alimentação; não aumentar fluxo às cegas.
- Bico raspou papel/revestimento: interromper, verificar superfície e sensor, recalibrar distância sem contato forçado.
- Fluxo 120% não resolveu: diferenciar multiplicador, vazão volumétrica, obstrução e alimentação; testar um fator.
- Peças pequenas que derretem: observar tempo de camada e resfriamento; não atribuir automaticamente à temperatura.
- Pausa no começo: distinguir espera térmica normal de erro do aquecedor ou comunicação; não reenviar job às cegas.
- Massa no bico: interromper, não puxar perto da fiação, diferenciar descolamento e vazamento.

## Índice de todos os cenários

### Primeira camada
- **Bico alto, linha arredondada e solta** (atenção) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html) · [2](https://help.prusa3d.com/article/first-layer-issues_1804) · [3](https://help.prusa3d.com/article/extruder-blob_2005)
- **Bico raspa, aperta ou arranca a superfície** (crítico) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html) · [2](https://help.prusa3d.com/article/first-layer-issues_1804) · [3](https://marlinfw.org/docs/features/homing.html)
- **Primeira camada varia de um lado para outro** (atenção) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/first_layer_squish_consistency_issues/z_offset_inconsistency.html) · [2](https://help.prusa3d.com/article/first-layer-issues_1804) · [3](https://marlinfw.org/docs/gcode/G028.html)

### Superfície
- **Primeira camada não adere, peça descola** (atenção) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/build_surface_adhesion.html) · [3](https://help.prusa3d.com/article/first-layer-issues_1804) · [4](https://3dprinting.stackexchange.com/questions/24486/first-layer-adhesion-and-curling-issues-flsun-super-racer-esun-pla-1-75-mm/24520)
- **Peça colada demais, revestimento ou vidro arrancado** (crítico) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/build_surface_adhesion.html) · [2](https://help.prusa3d.com/article/first-layer-issues_1804) · [3](https://help.prusa3d.com/article/petg_2059) · [4](https://help.prusa3d.com/article/polycarbonate-pc_165812)
- **Escolher superfície sem tapete ou com vidro** (atenção) — [fonte 1](https://help.prusa3d.com/filament-material-guide) · [2](https://help.prusa3d.com/article/first-layer-issues_1804) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/build_surface_adhesion.html) · [4](https://help.prusa3d.com/article/pla_2062)

### Extrusão
- **Purga sai em bola ou volta para o bico** (atenção) — [fonte 1](https://help.prusa3d.com/article/extruder-blob_2005) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/extruder_skipping.html) · [3](https://help.prusa3d.com/article/first-layer-issues_1804)
- **Grande massa de plástico acumulada no cabeçote** (crítico) — [fonte 1](https://help.prusa3d.com/article/extruder-blob_2005) · [2](https://help.prusa3d.com/article/clogged-nozzle-hotend-mk3-5-s-mk3s-mk2-5s_2008) · [3](https://marlinfw.org/docs/settings/safety.html)
- **Material falta, linhas finas ou espaços** (atenção) — [fonte 1](https://help.prusa3d.com/article/under-extrusion_2007) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/extruder_skipping.html)
- **Excesso de material, ridges ou rebarbas** (atenção) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html) · [2](https://www.simplify3d.com/resources/print-quality-troubleshooting/over-extrusion/) · [3](https://marlinfw.org/docs/gcode/M221.html)
- **Vazão volumétrica insuficiente em alta velocidade** (atenção) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/extruder_skipping.html) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html) · [3](https://marlinfw.org/docs/gcode/M221.html) · [4](https://marlinfw.org/docs/gcode/M200.html) · [5](https://github.com/OrcaSlicer/OrcaSlicer/wiki/material_volumetric_speed_limitation)

### Alimentação
- **Motor do extrusor estala ou patina** (atenção) — [fonte 1](https://help.prusa3d.com/article/extruder-noises_2013) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/extruder_skipping.html)
- **Bobina enrosca ou filamento preso no caminho** (atenção) — [fonte 1](https://help.prusa3d.com/article/extruder-noises_2013) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/extruder_skipping.html)

### Hotend
- **Bico parcialmente ou totalmente entupido** (atenção) — [fonte 1](https://help.prusa3d.com/article/clogged-nozzle-hotend-mk3-5-s-mk3s-mk2-5s_2008) · [2](https://help.prusa3d.com/article/under-extrusion_2007)
- **Extrusão para depois de minutos, PLA em ambiente quente** (atenção) — [fonte 1](https://help.prusa3d.com/article/extrusion-stopped-mid-print-heat-creep_1948) · [2](https://help.prusa3d.com/article/clogged-nozzle-hotend-mk3-5-s-mk3s-mk2-5s_2008)
- **Plástico escapa pela rosca do bico/bloco** (crítico) — [fonte 1](https://help.prusa3d.com/article/extruder-blob_2005) · [2](https://help.prusa3d.com/article/clogged-nozzle-hotend-mk3-5-s-mk3s-mk2-5s_2008)

### Filamento
- **Estalos, bolhas e superfície áspera por umidade** (atenção) — [fonte 1](https://help.prusa3d.com/filament-material-guide) · [2](https://help.prusa3d.com/article/polyamide-nylon_167188)
- **Filamento quebra antes de entrar no extrusor** (atenção) — [fonte 1](https://help.prusa3d.com/filament-material-guide) · [2](https://help.prusa3d.com/article/extruder-noises_2013)

### Materiais
- **PLA: problemas típicos e perfil** (atenção) — [fonte 1](https://help.prusa3d.com/article/pla_2062) · [2](https://help.prusa3d.com/filament-material-guide) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/cooling_and_layer_times.html)
- **PETG: aderência excessiva, fiapos, marca no bico** (atenção) — [fonte 1](https://help.prusa3d.com/article/petg_2059) · [2](https://help.prusa3d.com/filament-material-guide) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/build_surface_adhesion.html)
- **ABS e ASA: empenamento, rachadura e vapores** (atenção) — [fonte 1](https://help.prusa3d.com/article/asa_1809) · [2](https://help.prusa3d.com/filament-material-guide) · [3](https://www.simplify3d.com/resources/print-quality-troubleshooting/warping/) · [4](https://www.cdc.gov/niosh/bulletin/2024/safe-3d-printing.html)
- **TPU/TPE flexível falha na alimentação** (atenção) — [fonte 1](https://help.prusa3d.com/filament-material-guide) · [2](https://help.prusa3d.com/category/material-guide_220) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/extruder_skipping.html)
- **Nylon/PA: umidade, empenamento, aderência** (atenção) — [fonte 1](https://help.prusa3d.com/article/polyamide-nylon_167188) · [2](https://help.prusa3d.com/filament-material-guide)
- **PC/policarbonato: deformação e exigência térmica** (atenção) — [fonte 1](https://help.prusa3d.com/article/polycarbonate-pc_165812) · [2](https://help.prusa3d.com/filament-material-guide)
- **Filamento com fibra, glitter, madeira ou metal** (atenção) — [fonte 1](https://help.prusa3d.com/article/under-extrusion_2007) · [2](https://help.prusa3d.com/category/material-guide_220)
- **PVA, BVOH e HIPS para suporte** (atenção) — [fonte 1](https://help.prusa3d.com/filament-material-guide) · [2](https://help.prusa3d.com/category/material-guide_220) · [3](https://www.simplify3d.com/resources/print-quality-troubleshooting/poor-surface-above-supports/)

### Temperatura e resfriamento
- **Peça muito pequena derrete ou fica mole nas pontas** (atenção) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/cooling_and_layer_times.html) · [2](https://www.simplify3d.com/resources/print-quality-troubleshooting/overheating/)
- **Material frágil ou não consegue fundir continuamente** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/layer-separation-and-splitting/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/extruder_skipping.html) · [3](https://marlinfw.org/docs/settings/safety.html)
- **Bordas arredondadas, material fluindo demais** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/overheating/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/cooling_and_layer_times.html) · [3](https://help.prusa3d.com/filament-material-guide)
- **Ventoinha na peça ou dissipador com defeito** (atenção) — [fonte 1](https://help.prusa3d.com/article/extrusion-stopped-mid-print-heat-creep_1948) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/cooling_and_layer_times.html) · [3](https://marlinfw.org/docs/settings/safety.html)

### Acabamento
- **Fios finos entre ilhas** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/stringing-or-oozing/) · [2](https://help.prusa3d.com/article/petg_2059)
- **Costura ou bolinhas alinhadas em uma face** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)
- **Faixas horizontais recorrentes ou superfície ondulada** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/lines-on-the-side-of-print/) · [2](https://help.prusa3d.com/article/under-extrusion_2007)

### Geometria
- **Cantos levantam após aderir inicialmente** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/warping/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/build_surface_adhesion.html)
- **Camadas se separam ou racham na horizontal** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/layer-separation-and-splitting/) · [2](https://help.prusa3d.com/article/under-extrusion_2007)
- **Peça impressa maior ou menor; encaixe não serve** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/dimensional-accuracy/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html)
- **Base alargada e esmagada** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/dimensional-accuracy/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/perimeter_separation.html) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html)

### Suportes
- **Ponte cai ou balança sobre vão** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/poor-bridging/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/cooling_and_layer_times.html)
- **Saliência lateral enrola ou cai** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/) · [2](https://www.simplify3d.com/resources/print-quality-troubleshooting/poor-surface-above-supports/) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/cooling_and_layer_times.html)
- **Superfície sob suporte áspera, suporte fundido** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/poor-surface-above-supports/) · [2](https://www.simplify3d.com/resources/print-quality-troubleshooting/poor-bridging/)

### Fatiamento
- **Topo com buracos ou teto afunda** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/gaps-in-top-layers/) · [2](https://www.simplify3d.com/resources/print-quality-troubleshooting/weak-infill/)
- **Preenchimento fraco, linhas quebradiças** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/weak-infill/) · [2](https://help.prusa3d.com/article/under-extrusion_2007)
- **Detalhes ou paredes finas somem** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/gaps-in-thin-walls/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/troubleshooting/perimeter_separation.html)

### Movimento
- **Eco de cantos, vibração e fantasmas** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/vibrations-and-ringing/) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/pressure_linear_advance/introduction.html)
- **Camadas deslocam lateralmente** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/layer-shifting/) · [2](https://marlinfw.org/docs/features/homing.html)
- **Cabeçote bate, eixo faz força ou peça é arrancada** (crítico) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/layer-shifting/) · [2](https://marlinfw.org/docs/features/homing.html) · [3](https://marlinfw.org/docs/gcode/M112.html)
- **Homing falha ou eixo procura fim de curso errado** (crítico) — [fonte 1](https://marlinfw.org/docs/features/homing.html) · [2](https://marlinfw.org/docs/gcode/G028.html) · [3](https://marlinfw.org/docs/gcode/M119.html) · [4](https://marlinfw.org/docs/gcode/M851.html)

### Comunicação
- **Impressora parece parada aguardando temperatura** (informação) — [fonte 1](https://marlinfw.org/docs/gcode/M109.html) · [2](https://marlinfw.org/docs/gcode/M190.html) · [3](https://marlinfw.org/docs/features/thermal_protection.html)
- **COM3 desconecta, timeout, erro de linha ou resend** (atenção) — [fonte 1](https://docs.octoprint.org/en/1.11.8/configuration/config_yaml.html) · [2](https://marlinfw.org/docs/gcode/M110.html) · [3](https://docs.octoprint.org/en/main/features/gcode_scripts.html)
- **Firmware não identificado ou perfil incorreto** (atenção) — [fonte 1](https://marlinfw.org/docs/settings/safety.html) · [2](https://docs.octoprint.org/en/1.11.8/configuration/config_yaml.html)

### G-code e arquivo
- **G-code move ou extruda quantidade inesperada** (atenção) — [fonte 1](https://marlinfw.org/docs/gcode/M082.html) · [2](https://marlinfw.org/docs/gcode/M083.html) · [3](https://marlinfw.org/docs/gcode/G091.html) · [4](https://marlinfw.org/docs/gcode/G092.html)
- **Extrusão em milímetros versus mm³ incompatível** (atenção) — [fonte 1](https://marlinfw.org/docs/gcode/M200.html) · [2](https://marlinfw.org/docs/gcode/M221.html)
- **Arquivo excede área, altura ou comandos não reconhecidos** (crítico) — [fonte 1](https://marlinfw.org/docs/settings/safety.html) · [2](https://marlinfw.org/docs/features/homing.html) · [3](https://docs.octoprint.org/en/main/features/gcode_scripts.html)
- **STL/OBJ/3MF com malha aberta ou fatiamento errado** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/gaps-in-thin-walls/) · [2](https://www.simplify3d.com/resources/print-quality-troubleshooting/dimensional-accuracy/)
- **Peça minúscula, escala ou orientação inadequada** (atenção) — [fonte 1](https://www.simplify3d.com/resources/print-quality-troubleshooting/dimensional-accuracy/) · [2](https://www.simplify3d.com/resources/print-quality-troubleshooting/gaps-in-thin-walls/)
- **Bico fica parado na peça e forma bolinha ao terminar** (atenção) — [fonte 1](https://docs.octoprint.org/en/main/features/gcode_scripts.html) · [2](https://marlinfw.org/docs/features/homing.html) · [3](https://marlinfw.org/docs/settings/safety.html)

### Segurança
- **Queda de energia/reinício durante impressão** (crítico) — [fonte 1](https://marlinfw.org/docs/features/homing.html) · [2](https://marlinfw.org/docs/settings/safety.html)
- **Thermal runaway, MINTEMP, MAXTEMP ou erro de aquecedor** (crítico) — [fonte 1](https://marlinfw.org/docs/features/thermal_protection.html) · [2](https://marlinfw.org/docs/settings/safety.html) · [3](https://marlinfw.org/docs/gcode/M112.html)
- **Fumaça, faísca, cheiro de queimado ou fogo** (crítico) — [fonte 1](https://marlinfw.org/docs/settings/safety.html) · [2](https://marlinfw.org/docs/features/thermal_protection.html) · [3](https://marlinfw.org/docs/gcode/M112.html) · [4](https://www.cdc.gov/niosh/bulletin/2024/safe-3d-printing.html)
- **Parada de emergência ou comando de cancelar não responde** (crítico) — [fonte 1](https://marlinfw.org/docs/gcode/M112.html) · [2](https://marlinfw.org/docs/gcode/M109.html) · [3](https://marlinfw.org/docs/gcode/M190.html)

### Método
- **Como testar hipóteses de melhoria sem piorar** (informação) — [fonte 1](https://ellis3dp.com/Print-Tuning-Guide/articles/extrusion_multiplier.html) · [2](https://ellis3dp.com/Print-Tuning-Guide/articles/first_layer_squish.html) · [3](https://ellis3dp.com/Print-Tuning-Guide/articles/cooling_and_layer_times.html) · [4](https://github.com/OrcaSlicer/OrcaSlicer/wiki/calibration_guide)

## Integração e release

Cinco arquivos novos em web e uma inserção no `conhecimento.html`. Nenhuma alteração de backend, serviço serial, R9 ou perfil. O empacotamento deve distribuir `PROGRAMA/web` inteiro e conferir a presença de `bestiario-fdm.json`, `bestiario-core.mjs`, `bestiario-ui.mjs` e `bestiario.css`. A página existente carrega e valida automaticamente a base versionada. Em releases antigas sem os novos arquivos, o bestiário ainda não está presente; não alegar instalação automática até promoção do pacote.

A pesquisa utiliza guias técnicos públicos e relatos comunitários explicitamente rotulados; a redação foi sintetizada. Não reproduz fotos nem textos. Não cobre resina/SLA como se fosse FDM. Fontes e data de consulta constam na base.
