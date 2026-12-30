# Mesa3D — instalação candidata dos motores internos Orca e Cura

**Estado:** candidato isolado. Não é atualização autorizada da Mesa3D instalada nem certificação física. OrcaSlicer e CuraEngine permanecem motores independentes executados por subprocesso CLI dentro da Mesa3D; nenhuma segunda aplicação GUI é instalada ou aberta em operação normal. Não alegamos fusão integral de código C++.

## Materialização atômica antes da troca da instalação

- No instalador candidato, `MESA3D_ENABLE_CANDIDATE_SLICERS=1` habilita o estágio obrigatório dos dois motores. Esta flag separa a distribuição candidata da estável ainda não promovida; **dentro do candidato, não há "se disponível"**: se um dos dois falhar, o instalador não troca a versão anterior.
- `MESA3D_COMPONENT_STAGE_DIR` permite selecionar o diretório de estágio/caches já existente, preferencialmente no E. Sem parâmetro, o script prefere a raiz E: quando disponível e com 3 GiB livres; caso contrário usa o temporário do sistema somente se cumprir a reserva. O destino do estágio exige 1 GiB livre. Não cria clones de Git nem instalações separadas.
- O script `PROGRAMA/setup_slicer_components.py` só materializa com marcador válido `.mesa3d-candidate-setup-stage` criado pelo instalador no diretório temporário da aplicação. Recusa execução direta sobre aplicação ativa sem marcador. O instalador remove o marcador mesmo em falha.
- Baixa pacotes oficiais e os arquivos ZIP de fonte correspondentes, confere SHA-256 antes de qualquer extração/executável. Os hashes e URLs de versões estão no código e manifesto. Os downloads temporários se apagam ao terminar; não se copiam para o GitHub.
- Cura requer extração do instalador upstream, nunca execução dele. 7zr.exe oficial 26.06 verificado extrai como arquivo o SFX x64 oficial de 7-Zip; 7z.exe/DLL resultantes existem **apenas** no estágio temporário e extraem o Cura. Não executa o instalador 7-Zip, não instala 7-Zip, não registra aplicativos, não depende de programa externo previamente instalado.
- Orca completo e Cura mínimo são materializados em pasta temporária. Cura inclui apenas import closure PE do executável e cinco definições de perfil, sem GUI. Fontes e licenças correspondentes são preservadas como ZIPs ao lado dos componentes.
- Ambos motores executam a moldura sintética de 20×20×5 em laboratório, 25 camadas, exige zero alertas finais. Orca reduzido só é aceito após comparar métricas da geometria/deposição do mesmo modelo contra o completo. Caso contrário, mantém candidato completo com justificativa explícita; se completo não passou, falha.
- Depois, os dois componentes são copiados para um diretório transitório dentro do estágio do Mesa3D, conferidos novamente por manifesto de todos os arquivos; troca ambos juntos. Resultado `motores_embutidos/SLICER-COMPONENTS.json` registra versões, fonte, tamanhos, escolhas, provas estáticas e proibição de envio. O instalador verifica novamente os componentes e a janela nativa antes do swap geral.
- Depois da materialização, os motores permanecem internos em `motores_embutidos/experimental-orca-win64` e `motores_embutidos/experimental-cura-win64`. A rota experimental `/api/pesquisa/bancada` usa somente esses diretórios conhecidos, sem PATH externo e sem downloads de perfis em runtime. A resposta não oferece envio físico; nenhum G-code bruto é devolvido nessa bancada. Não há teste físico nesta etapa.

## Reparo e rollback

1. Não tente corrigir instalação ativa alterando arquivos manualmente. Fechar normalmente a Mesa3D e preparar uma nova pasta de stage independente, com marcador criado pelo instalador candidato.
2. `python setup_slicer_components.py --program-root <PROGRAMA do estágio> --verify-only` confere a dupla de componentes sem alterar arquivos. Se faltar arquivo ou hash, o diagnóstico falha explicitamente. O reparo materializa ambos novamente no estágio, a partir dos mesmos pacotes oficiais, sem reaproveitar arquivo divergente.
3. A preparação e as provas completas ocorrem antes de substituir qualquer diretório candidato anterior. O instalador de componentes valida as duas cópias novas antes de trocar qualquer uma; falha em qualquer momento renomeia os novos diretórios para dentro da transação e restaura ambos anteriores. Testes simulam falha após a primeira troca e corrupção antes da troca.
4. Falha durante recuperação preserva a pasta `.candidate-slicer-tx-<id>`, informa caminho e não elimina backups. Após sucesso de rollback, temporários gerados são limpos. O instalador geral só faz swap de diretório da Mesa3D depois de verificar motores e janela nativa; preserva a instalação anterior no backup de responsabilidade do instalador.
5. Não alterar firmware, drivers ou porta serial como parte deste setup. A eventual homologação física da BLU-3 V2 é independente, com aprovação humana.

## Licenças e origem

| Componente | Origem fixada | Licença |
| --- | --- | --- |
| OrcaSlicer 2.5.5 | [3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a](https://github.com/OrcaSlicer/OrcaSlicer/tree/3c88cf761ea11187b6b7fb48b2e0dd85ddf8a49a) | AGPL-3.0 |
| CuraEngine 5.14.1 | [189a22b361aebdd9b9ff0925546e910814eb3ce4](https://github.com/Ultimaker/CuraEngine/tree/189a22b361aebdd9b9ff0925546e910814eb3ce4) | AGPL-3.0 |
| Cura definições 5.14.1 | [961c1c244f9f67790bdb3fe9b72ec5328a5d7e42](https://github.com/Ultimaker/Cura/tree/961c1c244f9f67790bdb3fe9b72ec5328a5d7e42) | LGPL-3.0 |
| 7-Zip 26.06 | [release oficial](https://github.com/ip7z/7zip/releases/tag/26.06) | reconhecer licenças upstream, usado somente como extrator temporário |

A Mesa3D não redistribui binários de Orca/Cura nem suas fontes pelo payload neste candidato; o instalador baixa diretamente dos autores as versões imutáveis verificadas e conserva avisos e fontes locais. Cópias do componente obtidas de terceiros não são aceitas. A revisão legal de dependências de terceiros, limites de AGPL e fonte correspondente total deve anteceder eventual redistribuição de um pacote pré-montado. Não separar código de terceiros de suas licenças, remover avisos ou tratar software AGPL como código proprietário da Mesa3D. Essa etapa não autoriza distribuição nem promoção.

## Evidência anterior ao setup

CI Windows [52660661579](https://github.com/douglascorreacavasso/Mesa3D/actions/runs/52660661579): quatro motores reais, moldura 25 camadas, 0 alertas finais. CI [52661098335](https://github.com/douglascorreacavasso/Mesa3D/actions/runs/52661098335): materialização nativa Orca 567.240.548 B e Cura mínimo 42.660.271 B; CLI dos dois passou. CI [52661330093](https://github.com/douglascorreacavasso/Mesa3D/actions/runs/52661330093): endpoint real HTTP, cubo 10 camadas, ambos aprovados pelo preflight, arquivo inesperado rejeitado, recibo criado, sem envio. CI [52661556996](https://github.com/douglascorreacavasso/Mesa3D/actions/runs/52661556996): Orca reduzido 319.492.601 B, economia 247.747.947 B (43,7%), mesmas métricas de geometria da moldura e 0 alertas. Provas são offline/estáticas, não físicas. A evidência final do próprio setup no runner será registrada separadamente.

## Indicação de estado na UI

`GET /api/pesquisa/fatiadores` entrega `componentes_experimentais`: motor, arquivos_presentes, materializado, integridade_verificada, manifesto_sha256, arquivos_runtime, bytes_runtime e variante (quando íntegro). Hash e inventário completos são conferidos, não apenas a existência do diretório. O consumidor deve carregar de forma assíncrona quando abrir a bancada; não executar polling a cada quadro. Nunca exibir aptidão física nem ativar envio com base nessa resposta.

## Prova final do setup candidato Windows (CPython 3.13)

CI [52662317853](https://github.com/douglascorreacavasso/Mesa3D/actions/runs/52662317853), commit `3cf7ce974eec7eb25ea96800fa26672e5e908deb`: job concluído em sucesso. 13 testes unitários, incluindo rollback e caminho Windows, passaram. A sintaxe PowerShell e a posição do hook antes do swap foram verificadas. O script materializou os dois motores diretamente de fontes oficiais no runner Windows descartável, verificou 7-Zip temporário, executou ambos componentes, validou a cópia materializada via `--verify-only`, removeu o marcador e exercitou GET e POST do serviço Mesa3D real em loopback. Não executou o instalador Mesa3D GUI completo nem registrou aplicativos. Orca reduzido selecionado: 1.277 arquivos runtime / 319.492.601 B. Cura: 26 / 42.660.271 B. Total runtime 362.152.872 B, além das fontes/licenças ZIP preservadas. Ambos fatiaram o cubo HTTP de 10 camadas, zero alertas, manifesto SHA-256 confirmado, controle negativo de arquivo inesperado recusado, recibo emitido, `validacao_fisica:false`, `permitir_envio:false`. Prova completa: `docs/EVIDENCIA_SETUP_MOTORES_WINDOWS.json`. O teste final é do componente/rotas e do hook de stage; instalação GUI completa da distribuição integrada deve ser testada no próximo candidato antes de promover. Nenhuma ação na impressora ou no PC local.
