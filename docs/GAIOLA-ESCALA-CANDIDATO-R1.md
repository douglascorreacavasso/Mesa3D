# Gaiola de escala / preparação da Mesa3D

Base: PR44 1e54a19bfab284d5847c67bd6569c318f0dbdc82. Candidato independente, não instalado. Código normalizado em LF; no pacote Windows original app/index estavam em CRLF.

## Implementação
Ferramenta Gaiola de escala (K), independente da escala anterior (S), com seis cubos nas faces ±X/±Y/±Z, caixa alinhada à peça ou aos eixos da mesa, delta assinado em mm e dimensão final. Tecla Esc cancela; Enter ou soltar confirma e cria um único undo. Não aciona fatiador ou impressora. Sem deslocamento automático à mesa. Modo proporcional usa a face oposta como âncora e escala os demais eixos simetricamente em torno do centro dessa face. Escala de eixo da mesa depois de rotação arbitrária pode exigir deformação afim; quando necessário, cria nova malha para peça com uma única instância, preservando índices e geometria anterior para desfazer. Cópias vinculadas, montagens ou geometria degenerada são bloqueadas nesse caso; montagens vinculadas ficam fora da gaiola. Transformação de malha fechada preserva fechamento, mas não inventa preenchimento/reparo para malhas abertas; nem muda configuração de infill. O antigo fluxo de régua, mover, escala e exportar continua.

## Fontes oficiais
- [Blender Scale Cage 4.5 LTS](https://docs.blender.org/manual/en/4.5/scene_layout/object/tools/scale_cage.html): alças de faces, arestas e vértices; referência de orientação.
- [Prusa Move, Rotate, Scale](https://help.prusa3d.com/article/move-rotate-scale-tools_1914): transformação uniforme/não uniforme, simétrica ou uma direção; [painel de manipulação](https://help.prusa3d.com/article/object-manipulation-panel_1757): dimensões locais/mundo.
- [OrcaSlicer Object Manipulation](https://github.com/OrcaSlicer/OrcaSlicer/wiki/prepare_object_manipulation): posição, rotação, escala, medidas e orientação.
- [Cura Tools](https://github.com/Ultimaker/Cura/wiki/Tools): câmera, transformações, espelho, modificadores; [Operations](https://github.com/Ultimaker/Cura/wiki/Operations): ações agrupadas em desfazer.

## Inventário e prioridade
Já presente em PR44: mover, rotação, escala, assentar face, corte incl. conectores, seleção múltipla/agrupamento, régua de dois pontos, escala por referência, arranjo, desfazer/refazer, reparo de malha. Lacunas: P0 este candidato (gaiola e leitura mm, símbolos, tooltip maior, escala proporcional com medida real); P1 snap de incremento, medida por vértice/aresta/face ou diâmetro/ângulo e alinhamento/distribuição (módulos separados candidatos, não duplicar); P2 alças de aresta/canto com dois/três eixos, corte inclinado em mesa e monitoramento de colisão. P3 regiões de suporte/costura pintadas, camada variável, volume negativo: requerem modelo/fatiador integrado, não criar controles falsos. [Prusa measurement](https://help.prusa3d.com/article/measurement-tool_399451), [Blender snapping](https://docs.blender.org/manual/en/4.5/editors/3dview/controls/snapping.html), [Prusa cut](https://help.prusa3d.com/article/cut-tool_1779).

## Validação
Geometria sintética com malha fechada e rotação (seis lados, ambos referenciais, proporção, bake validado, reverter prévia, montagem e tamanho inválido). Interface integral do repo em modo demonstração offline por HTTP de arquivos estáticos, objeto OBJ artificial, eventos reais de mouse/teclado e nenhum endpoint físico. CI valida Windows/Linux na geometria e navegador WebGL real no Linux. Nenhum dado/modelo de Douglas ou perfil de impressão incluído. Sem impressão ou calibração física.
