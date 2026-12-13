<div align="center">
  <img src="PROGRAMA/web/mesa3d.png" width="100" alt="Mesa 3D">
  <h1>Mesa 3D</h1>
  <p><b>Engenharia universal de impressão 3D</b></p>
  <p>Desenvolvido por Douglas · Windows · Linux · macOS · Demonstração web</p>
</div>

## Objetivo
Mesa 3D integra preparação de modelos, visualização de G-code, gerenciamento de impressoras, diagnóstico, perfis, recuperação de impressões e laboratórios experimentais de engenharia em uma única bancada. A impressora inicial de referência é a TwoTrees BLU-3 V2; a arquitetura busca atender múltiplos modelos, firmwares e cinemáticas.

## Diferenciais
- Bancada 3D com importação e preparação de modelos, visualização e configurações de perfis.
- Central de frota e adaptadores experimentais para OctoPrint, Moonraker, PrusaLink, Duet e Repetier.
- Análise de malha da bancada, trajetórias radiais e em esteira, e colisões contínuas com AABB, OBB, esfera, cilindro e cápsula.
- Banco de mimetismo e estrutura de aprendizado local, com integração opcional ao NERAEL.
- Operação local: não exige publicar dados ou impressoras na internet.

## Instalação
**Windows:** extraia o ZIP e execute `Mesa3D.exe` na raiz (é o instalador completo), ou use o EXE em `downloads/`. Os dois BAT da raiz chamam o mesmo instalador. O atalho criado pelo instalador abre o programa instalado, sem reinstalar.

| Sistema | Pacote | Instruções |
|---|---|---|
| Windows 10/11 x64 | [Mesa3D-Setup-Windows-x64.exe](downloads/Mesa3D-Setup-Windows-x64.exe) | Duplo clique. Instalador verifica instalação anterior, prepara Python, copia arquivos, cria atalhos e registro de desinstalação. Internet na primeira instalação do Python. |
| Debian/Ubuntu | [Mesa3D-Linux.deb](downloads/Mesa3D-Linux.deb) | Abra pelo gerenciador de pacotes ou `sudo apt install ./Mesa3D-Linux.deb`. As dependências são declaradas no pacote. |
| macOS | [Mesa3D-macOS.zip](downloads/Mesa3D-macOS.zip) | Extraia, instale Python 3.10+ se necessário e execute `Instalar Mesa 3D.command`. Instalação assistida, não é PKG assinado. |
| Navegador | [index.html](index.html) | Ative GitHub Pages; desktop mostra bancada em demonstração; celular informa que é programa de computador. |

A aplicação local abre em `http://127.0.0.1:8862/`. O botão Instalação permite encerrar o servidor para atualizar (apenas depois de desconectar a impressora). O EXE Windows instalado tenta abrir a janela nativa WebView2; quando indisponível, pede autorização antes de abrir Edge isolado, sem extensões. O atalho alternativo preserva acesso ao perfil Edge anterior. Arquivos não assinados podem gerar alerta do sistema; verifique a procedência e o SHA-256 antes de executar.

## Telas de referência do projeto
As imagens abaixo são **referências históricas da versão 2**, não capturas da v3.2C.2. A captura automática desta versão foi bloqueada por uma política do ambiente de testes.

| Bancada | Impressoras |
|---|---|
| ![Referência preparar](docs/imagens/TELAS_V2/png/tela_02_preparar.png) | ![Referência conexão](docs/imagens/TELAS_V2/png/tela_07_conectar.png) |
| ![Referência esteira](docs/imagens/TELAS_V2/png/tela_11_esteira.png) | ![Referência visualização](docs/imagens/TELAS_V2/png/tela_06_previa.png) |

## Publicação no GitHub
Extraia o ZIP e envie todo o conteúdo à raiz do repositório, incluindo `.github` e `.nojekyll`. Ative GitHub Pages pelo GitHub Actions. Consulte a [documentação completa](docs/DOCUMENTACAO_COMPLETA.md) para arquitetura, histórico, testes, instalação e limitações.

## Versão 3.2C.2
- Novas ferramentas de edição e de câmera, barras roláveis, cabeçalho responsivo e paleta neon.
- WebView2 por padrão; Edge isolado somente por escolha explícita ou autorização após falha da janela nativa. Não altera extensões pessoais.
- Documentação consolidada em um arquivo; imagens históricas preservadas.
- Fatiadores experimentais continuam em simulação; não há homologação física ou dos instaladores Windows/macOS.

## Autoria e licenças
Desenvolvido por Douglas. E-mail de contato ainda não informado. Licença autoral do projeto ainda não declarada; revise antes de publicação pública. Os ícones de terceiros mantêm o aviso em `PROGRAMA/web/icones/LEIA-ME_ORIGEM.txt`; Three.js mantém sua licença em `PROGRAMA/web/vendor/three/LICENSE`. Os novos ícones Mesa 3D são originais desta revisão.

## 3.3A — Testes universais e escala por referência
Quatro pequenos STL incluídos, assistente de diagnóstico USB, escala global por medida em cm e exclusão de partes. Abra **Testes universais** na bancada. Veja a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md). Modelos móveis e fatiamento próprio experimentais, sem homologação física.

## 3.3B — Primeiro teste sem SCAN3D

Em **Testes universais**, selecione **Placa labirinto** e **Preparar G-code dedicado do labirinto (PLA)**. Gera uma trajetória candidata para Marlin cartesiano, bico 0,4 mm, filamento 1,75 mm, sem fatiador externo. Revise o arquivo e os limites da sua impressora e acompanhe a primeira camada. Não é homologação física. Para outros modelos, escolha **PrusaSlicer instalado** (instalação externa necessária), ou use os motores de prévia.

**Testes visuais:** GitHub Actions → Mesa 3D - testes visuais reais (Chromium, Firefox, WebKit em Windows, Linux, macOS). Cada execução disponibiliza capturas e erros. O workflow do PrusaSlicer real e o de instalação nativa complementam a homologação. Consulte [documentação completa](docs/DOCUMENTACAO_COMPLETA.md) para limitações e referências.

## Incremento — conectores de montagem (código-fonte, experimental)

Em **Preparar → Cortar → Cortar + conectores**, gere pino macho e cavidade fêmea diretamente na geometria das duas partes, com opções circular, quadrada, hexagonal e cônica; ajuste folga e dimensões, verifique a malha e aplique. Corte comum preservado. Disponível no código-fonte atual, não nos instaladores antigos. Seções convexas simples; travas de clique e associação persistente de cortes ainda não implementadas. Sem homologação física. Consulte a [documentação completa](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — mapa de montagem e vista explodida

O botão **Mapa de montagem** na bancada apresenta pares macho/fêmea, peças vinculadas, referência 3D e vista explodida, e exporta JSON. Os vínculos acompanham cortes sucessivos compatíveis, desfazer/refazer e checkpoints. Não valida resistência ou inserção física; não acrescenta conectores de clique nesta etapa. Código-fonte atualizado; instaladores antigos não incluem o incremento. Veja a [documentação](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — seis perfis de conectores

Cortar + conectores inclui dois protótipos anulares de clique, removível e de retenção reforçada, com interferência radial ajustável, auditoria geométrica e integração ao mapa de montagem. A retenção depende de ensaio físico; não há garantia de trava permanente. 134 verificações automatizadas de geometria e metadados aprovadas. Código-fonte atualizado; instaladores ainda anteriores. Veja a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — oito perfis de conectores

**Cortar + conectores** oferece também trilho em T e cauda de andorinha, com deslizamento X/Y, malhas complementares e proteção integral no mapa de montagem. Nesta etapa, apenas prismas retangulares sólidos verificados são aceitos para os trilhos. Não há batente axial nem teste físico. 190 verificações automatizadas específicas aprovadas. O código-fonte contém as melhorias; os instaladores disponibilizados continuam anteriores. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — nove perfis de conectores

**Cortar + conectores** inclui rosca helicoidal direita de uma entrada, com passo, profundidade e folga ajustáveis, malhas complementares e proteção no mapa. Perfil experimental não padronizado; não há homologação de resistência ou montagem física. 228 verificações automatizadas específicas aprovadas. Código-fonte atualizado; instaladores continuam anteriores. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — dez perfis de conectores

**Cortar + conectores** inclui baioneta experimental de quarto de volta: duas linguetas, canais de entrada e câmara de retenção axial, com integração ao mapa de montagem. Não possui batente ou trava antirretorno. 265 verificações automatizadas específicas aprovadas; montagem física e instaladores não homologados nesta rodada. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — onze perfis de conectores

**Cortar + conectores** inclui trava anular unidirecional, com ombro de retenção a 90° e ponta de entrada cônica, sem rampa de desmontagem. Protótipo de união destinada a permanecer montada, sem garantia de irreversibilidade física. 304 verificações automatizadas específicas aprovadas; ensaios físicos e instaladores não homologados nesta rodada. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — múltiplos conectores por face

**Cortar + conectores** permite 1, 2 ou 4 pinos iguais (circular, quadrado, hexagonal ou cônico) distribuídos automaticamente numa seção convexa. Cada par aparece no mapa de montagem; as malhas são auditadas integralmente. Os 11 perfis anteriores permanecem disponíveis. 397 verificações automatizadas específicas aprovadas; navegador, impressão física e instaladores ainda não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — conectar peças existentes

O botão **Conectar duas peças existentes** permite selecionar A e B, usar os onze perfis e aplicar encaixes nas faces horizontais correspondentes sem recortar novamente. A montagem de referência é alinhada por translação; a posição de impressão é mantida. Exige bordas convexas coincidentes, inclusive subdivisão, e peças sem vínculos anteriores. 445 verificações automatizadas específicas aprovadas; integração visual, impressão e instaladores não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — posicionamento manual X/Y

Os conectores localizados podem receber coordenadas manuais relativas à face, inclusive 2/4 pinos iguais dos quatro perfis básicos. A distribuição automática continua disponível e pode servir de ponto de partida. A verificação conserva os pontos solicitados ou rejeita regiões incompatíveis. Os trilhos integrais não aceitam deslocamento. 498 verificações específicas aprovadas; interface real, impressão e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — editor visual e prévia 3D

A ferramenta de conectores apresenta contorno real da face, edição X/Y por clique e arraste e visualização das malhas calculadas antes de aplicar. Alterações exigem nova auditoria. WebGL opcional, vista explodida ilustrativa. 528 verificações específicas aprovadas em JavaScript; interação no navegador, impressão e distribuição ainda não homologadas. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — composição mista de conectores

Combine dois ou quatro pinos de perfil circular, quadrado, hexagonal ou cônico na mesma seção convexa, com diâmetros e profundidades individuais, distribuição automática ou manual e prévia geométrica. Os demais perfis continuam disponíveis individualmente. 579 verificações específicas aprovadas em JavaScript; interface real, impressão e instaladores ainda não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — seções côncavas simples

Um conector localizado pode ser aplicado em seção côncava simples e sem furos, com regiões convexas candidatas e preservação da reentrância. Suporta posicionamento automático/manual e peças existentes compatíveis. Múltiplos pinos e trilhos em seções côncavas continuam bloqueados. 628 verificações específicas aprovadas em JavaScript; navegador, impressão e instaladores ainda não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — seções com um furo interno

Suporte experimental a uma abertura interna convexa dentro de contorno externo convexo. Um conector localizado por face, com posicionamento automático/manual e representação do vazio no editor. Múltiplos furos e trilhos em peças vazadas permanecem bloqueados. 671 verificações específicas aprovadas em JavaScript; navegador, impressão e instaladores ainda não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — múltiplos furos internos

Até quatro aberturas convexas separadas em seção externa convexa, com um conector localizado. Limite de 128 vértices para múltiplos furos; 512 para um furo. 723 verificações específicas aprovadas em JavaScript; interface real, impressão e instaladores ainda não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — múltiplos encaixes em superfícies complexas

Seções côncavas simples e vazadas podem receber dois ou quatro pinos axiais, iguais ou mistos, quando há regiões distintas adequadas. Limites anteriores de furos permanecem. 815 verificações específicas aprovadas em JavaScript, incluindo revisão de seis antigas rejeições de capacidade. Interface real, impressão física e instaladores ainda não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — planos inclinados

Normal indicada por inclinação e azimute. Corrigidos falsos positivos de espessura em cortes oblíquos; 859 casos aprovados em JavaScript. Não há reconhecimento automático de faces, nem homologação física ou gráfica.

## Incremento — reconhecimento de faces

Sugestões de faces extremas correspondentes em peças existentes, com seleção explícita, normal automática e alternativa manual. 899 verificações específicas aprovadas em JavaScript; navegador, impressão e instaladores ainda não homologados.

## Incremento — união de grupos de montagem

Conecte peças independentes ou membros de grupos distintos, mantendo os vínculos anteriores e os referenciais relativos de cada grupo. A posição de impressão permanece inalterada. Fechamento de ciclos e colisões completas não são certificados. 930 verificações específicas aprovadas em JavaScript; navegador, impressão e instaladores ainda não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — trajetórias nominais de montagem

Prévia cinemática dos onze modelos e perfis mistos, com reprodução, pausa e controle de progresso. Não certifica colisões nem deformação. 962 verificações específicas aprovadas em JavaScript; navegador, impressão e instaladores ainda não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — reconhecimento aprimorado de faces inclinadas

A busca prioriza direções opostas com áreas semelhantes nas duas peças, favorecendo faces menores correspondentes. Seleção explícita e modo manual preservados. Sete novos cenários com 28 gerações de encaixes básicos; 969 casos aprovados em JavaScript adaptado. Corrigido zero assinado na trajetória da baioneta. Navegador, impressão e instaladores ainda não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — triagem de superfícies durante a montagem

Na prévia calculada, **Verificar superfícies na trajetória** avalia posições amostradas das duas malhas e informa possíveis cruzamentos e contatos, inclusive análise incompleta por limite de processamento. Não é detecção contínua nem prova de ausência de colisão. 994 casos aprovados em JavaScript adaptado, incluindo 25 novos testes. Roscas podem exceder o orçamento; navegador, impressão e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — contenção volumétrica e otimização da triagem

A verificação amostral identifica contenção sem interseção de superfícies em malhas fechadas, distingue cavidades e informa casos indeterminados. Hierarquia dupla otimiza a triagem: no cenário de rosca densa com orçamento de dois milhões de operações, 30 de 41 posições concluídas contra 22 anteriormente. 1.000 testes aprovados em JavaScript adaptado. Não é certificação de colisões contínuas; navegador e instaladores não homologados. Veja o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — verificação de grupos completos

Ao conectar peças existentes, **Verificar grupos completos** analisa todos os pares entre o grupo móvel e o fixo, reportando interferências e análises incompletas por ID, sem modificar a mesa. Até 32 peças e 64 pares cruzados; 1.011 testes aprovados em JavaScript adaptado. Prévia visual ainda limitada ao par selecionado; integração real, impressão e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — planejador estrutural de montagem

No mapa de montagem, escolha a base e precedências opcionais para obter até três ordens conectadas, com passos e identificação dos encaixes. A alternativa selecionada integra a exportação JSON existente. 1.039 testes aprovados em JavaScript adaptado. As ordens não são validadas geometricamente; navegador, impressão e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — memória geométrica de encaixes

Novos vínculos guardam pivô, eixos locais, dimensões e parâmetros de movimento nominal, preservados nas uniões e recortes compatíveis. O mapa distingue registros consistentes, incompletos e legados. 1.079 testes aprovados em JavaScript adaptado. A sequência ainda não recebe validação geométrica automática; navegador, impressão e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — triagem geométrica das sequências

No mapa de montagem, **Comparar trajetórias das alternativas** usa a memória dos encaixes para verificar cada nova peça contra todas as já instaladas. Ordena as alternativas para revisão, identifica interferências e etapas inconclusivas e exporta os resultados. 1.094 casos distintos aprovados em JavaScript adaptado (bateria de 1.090 e quatro testes adicionais na suíte de colisões). Não certifica montagem física ou colisões contínuas. Navegador e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — manual visual de montagem

No mapa, percorra as etapas da sequência escolhida, com destaque das peças e conexões, vista explodida ilustrativa e alertas de triagem. Exporte um manual HTML imprimível com imagens da cena quando disponíveis. 1.103 casos aprovados em JavaScript adaptado. Captura real, exportação pelo navegador, impressão e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — animação nominal por etapa

No mapa de montagem, etapas com memória compatível podem reproduzir a trajetória nominal da peça atual, com progresso, pausa, velocidade e marcadores de conexão. A vista explodida continua disponível; alertas representam a triagem anterior, não colisões em tempo real. 1.120 casos aprovados em JavaScript adaptado. WebGL real, impressão e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — triagem fora da thread da interface

As três triagens de colisão usam um Web Worker de módulo, com progresso por posições, pares ou etapas e cancelamento. 1.129 casos aprovados em JavaScript adaptado, incluindo trabalhador simulado. Web Worker real, responsividade, empacotamento e instaladores não homologados; cache e redistribuição do orçamento permanecem pendentes. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — reaproveitamento de cálculos

Cache temporário de pares completos e referenciais, com redistribuição do saldo de operações. Comparativos JavaScript: 654 → 474 operações em duas ordens distintas; 390 → 195 em ordem repetida; rosca densa de 15 → 18 posições concluídas em 21 com mesmo teto global. 1.137 casos aprovados em JavaScript adaptado. Ganho de tempo/RAM total, navegador e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — cache BVH e retomada

Reutilização de árvores BVH por tarefa e retomada de posições concluídas com saldo computacional. Em rosca densa analisada antes de um par distante: 15 → 18 de 21 posições, mesmo teto global de dois milhões de operações. 1.144 casos aprovados em JavaScript adaptado. Multinúcleo, tempos reais, RAM total e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — assistente inicial e recuperação por referências

Impressora pela USB oferece inventário passivo, identificação e testes supervisionados de movimento/filamento; o envio físico exige pré-checagem estática do perfil Marlin cartesiano. O diário local preserva o original e confirmações do firmware, não a posição física. Em Continuar de onde parou, selecione contornos e referências A–D, registre coordenadas medidas, orientação, altura e fixação. Exporte avaliação JSON, sem comandos de retomada. 1.167 casos JavaScript aprovados em ambiente adaptado; 19 testes Python existentes não reexecutados nesta rodada. Navegador, equipamento físico, servidor integral e instaladores não homologados. Consulte o [manual consolidado](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — reconstrução modal de recuperação

A avaliação de recuperação reconstrói o estado nominal de um subconjunto linear Marlin e apresenta aproximação virtual acima da caixa das deposições anteriores. Não gera G-code de retomada nem movimenta a impressora. 1.191 casos JavaScript aprovados em ambiente adaptado; navegador, servidor, impressora física/virtual e instaladores não homologados. Consulte a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — recuperação com obstáculos e identidade

A simulação de recuperação usa envoltória assimétrica do cabeçote, até 32 obstáculos cadastrados, triagem contínua por caixas e navegação virtual de até 2 mm por passo. O relatório usa SHA-256 do original via Web Crypto. 1.209 casos JavaScript aprovados em ambiente adaptado; cálculo nativo do hash, navegador, servidor, impressora virtual/física e instaladores não homologados. Nenhum movimento físico ou G-code de retomada. Consulte a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — laboratório de recuperação isolado

Nove cenários sintéticos usam instância Virtual independente e SQLite temporário, sem tocar na conexão real: referência nominal compatível e oito falhas injetadas bloqueadas. 13 testes Python locais aprovados com trechos conferidos do simulador/diário; 1.209 testes JavaScript adaptados reaplicados. Evidência USB por instância do registro Windows não prova identidade física. Servidor integral, Windows, interface, impressora física e instaladores não homologados. Retomada física bloqueada. Consulte a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — planejador virtual avançado

Quatro cenários adicionais no laboratório: fila, aquecimento, fluxo/retração e reinício. Modelo determinístico isolado com coordenadas planejadas/executadas e relógio virtual, sem acesso físico. 15 testes Python novos e 13 reaplicados aprovados; 1.209 testes JavaScript adaptados reaplicados. Servidor integral, navegador, firmware real, arquivos reais e instaladores não homologados. Consulte a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — central de trabalhos recuperáveis

Histórico pesquisável e paginado do diário local, filtros de estado, seleção de trabalhos antigos, SHA-256 do original e indicador de armazenamento sem exclusão automática. 14 testes Python SQLite novos e 1.209 testes JavaScript adaptados aprovados nesta rodada. Servidor integral, navegador, equipamento físico e instaladores não homologados. Retomada física bloqueada. Consulte a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — backup portátil do diário

Exportação JSON consistente de histórico/trabalho, download do G-code original e importação atômica sem sobrescrita. Limite de 500 trabalhos e 32 MiB canônicos por pacote. 17 novos testes Python, 14 de histórico reaplicados e 1.209 testes JavaScript adaptados aprovados. Interface, servidor integral e instaladores não homologados. Nenhuma retomada física. Consulte a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).

## Incremento — comparação da continuação nominal

O assistente compara XYZ/E e velocidade do trecho restante do original, agrega camadas e sinaliza deslocamentos baixos, divergências e interrupção virtual. Não gera comandos físicos nem valida a transição de aproximação para deposição. 1.223 testes JavaScript adaptados aprovados, incluindo 14 novos casos sintéticos. Arquivos reais, navegador, servidor e impressora física não homologados. Consulte a [documentação consolidada](docs/DOCUMENTACAO_COMPLETA.md).
