# Mesa3D — motores incorporados (candidato Windows)

## Escopo

- **SCAN3D próprio:** módulos de fatiamento, segmentação e reconstrução por silhuetas copiados do repositório canônico de Douglas com hashes de origem em `PROGRAMA/motores_embutidos/SCAN3D-PROVENIENCIA.json`. Executados dentro do processo Python Mesa3D; não lançam SCAN3D, porta 8841 ou checkout externo. A rota de foto entrega arquivos pela porta do Mesa3D. O algoritmo de fallback local do contorno permanece, sem o import de CIS externo. Vídeo incorporado pelo rastreador e reconstrutor originais, com entrada de arquivo enviado e amostragem até 48 quadros; sem câmera/acesso a caminhos externos. Fotogrametria métrica integral não migrada. Não é reconstrução física certificada.
- **PrusaSlicer portable 2.9.5 Windows x64:** distribuição portátil oficial não modificada, incluída na payload Windows, CLI invocado com processo oculto e diretório de dados temporário. Não é fusão de código C++ com Python: é componente executável interno redistribuído. Nenhum PrusaSlicer previamente instalado, PATH ou `IMP3D_PRUSA` participa da resolução Windows. As dependências de runtime Python do SCAN3D são preparadas no ambiente isolado por instalador; offline exige o wheelhouse correspondente. Unix continua com Prusa como referência externa; não prometer pacote Prusa embutido nesses sistemas.
- As prévias locais existentes continuam explícitas como simulação. O modo automático SCAN3D falha de forma explicativa se não puder produzir G-code revisável; não substitui silenciosamente por prévia. Toda saída exportável deve passar pela pré-checagem estática e revisão de perfis, nivelamento, temperaturas e máquina física. Nenhum teste desta etapa aciona hardware.

## Procedência PrusaSlicer e licença

- Release original: https://github.com/prusa3d/PrusaSlicer/releases/tag/version_2.9.5
- ZIP binário original: SHA-256 `6ead72ccb6798533ec3eddec3737a5a332fa3e9b8b1331f9df53ee1d939b5377`; 105005165 bytes.
- Tag anotada `29bfec81347bd07dc738269d2c010fe4c4a5dc07`, commit `9a583bd438b195856f3bcf7ea99b69ba4003a961`.
- Código-fonte imutável: https://codeload.github.com/prusa3d/PrusaSlicer/zip/9a583bd438b195856f3bcf7ea99b69ba4003a961
- Fonte ZIP correspondente: SHA-256 `604ede8b5b704cba249483f69b9ac002decffb9f119c8b47415b70dcc7697efb`. Deve acompanhar o instalador na **mesma distribuição**, disponibilizado junto ao artefato CI e ao release final (não é necessário descompactá-lo em C:). Os scripts de build conferem os hashes e incluem a licença AGPLv3, README upstream, aviso e manifesto de cada arquivo binário no instalador. Antes de distribuir oficialmente, conferir a completude do correspondente código-fonte, avisos de dependências e exigências da licença do PrusaSlicer. Não publicar isoladamente o binário redistribuído sem fonte/avisos.
- Não foi modificado ou recompilado o binário upstream; não alegamos autoria de seus motores.

## Validação da distribuição

`DISTRIBUICAO/prepare_prusa.py` recupera e valida as duas origens, aceita cache opcional com os mesmos hashes; `build.py` embute o binário e disponibiliza o ZIP fonte separadamente. `verify_fresh_packages.py` verifica os arquivos embutidos e código fonte, `install.ps1` verifica os imports, runtime e presença do CLI no ambiente real antes de substituir a versão anterior. A CI Windows tem teste de fatiamento real no CLI **instalado** e testes de regressão, sem conexão a impressora.

Não instalar este candidato durante uma impressão. O instalador definitivo só será promovido após a CI e validação visual/funcional da mesma revisão pelo executável instalado.
