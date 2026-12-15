# Mesa 3D — documentação completa

## 15/12/2026 — Continuidade v3: instalação Windows e normalização PowerShell

A primeira reconstrução dos três instaladores passou na verificação de conteúdo, integridade e checksums. Linux e macOS passaram também na instalação nativa e nos quatro cenários do laboratório executados pela API instalada. Windows falhou na leitura da primeira linha do script PowerShell incorporado: dois marcadores BOM UTF-8 resultaram em `?param` e deixaram o caminho do payload vazio. Foi removido o BOM duplicado e adicionada normalização estrita para exatamente um BOM no empacotamento dos scripts de instalação/desinstalação; entradas obrigatórias são verificadas antes da interface e de qualquer alteração na instalação existente. A auditoria agora verifica a presença do script normalizado dentro do EXE e a identidade do desinstalador no payload. Três testes cobrem zero/um/múltiplos BOMs, codificação inválida e cabeçalho do script real. O workflow também passa a reconstruir automaticamente quando os scripts, inicializador Windows ou testes de codificação mudarem. Os quatro workflows anteriores de Pages, PrusaSlicer e matriz visual concluíram com sucesso; a reconstrução anterior ficou reprovada apenas na etapa Windows. A nova execução ainda precisa confirmar a correção. Downloads oficiais não foram substituídos e a homologação física permanece pendente.


## 15/12/2026 — Continuidade v3: reconstrução verificável de instaladores

A rodada anterior concluiu os cinco workflows com sucesso, incluindo 221 testes registrados no log Windows, regressão nas três plataformas, matriz visual e PrusaSlicer. Para reduzir a defasagem entre código-fonte e downloads, foi criado workflow de reconstrução dos três pacotes a partir de um único commit, disparado por alterações no empacotamento ou manualmente. A verificação compara os arquivos de aplicação e biblioteca com o checkout dentro do EXE, DEB e ZIP macOS, verifica integridade dos arquivos e permissões de execução, gera SHA256 e disponibiliza artefato identificado pelo SHA do commit. Os pacotes Unix passam a incluir também ícone e manual consolidado. A matriz nativa baixa esse mesmo artefato e executa instalação, inicialização sem interface, verificação de saúde e quatro cenários recentes do laboratório pela API local, sem impressora conectada, além do teste de falhas de startup. O workflow não sobrescreve os downloads oficiais nem modifica a máquina do usuário; os artefatos candidatos ficam disponíveis por 30 dias se o build concluir. Não há assinatura digital, homologação física ou garantia de execução em computadores fora dos runners. Resultados de build e instalação pendentes de confirmação.


## 14/12/2026 — Continuidade v3: ventilação e resfriamento variável

A rodada anterior confirmou aprovação dos cinco workflows, incluindo regressão nas três plataformas (217 testes registrados no log Linux), matriz visual, PrusaSlicer e Pages. O planejador virtual agora interpreta M106 S0–255 (inteiro, padrão 255) e M107, aplicando a mudança após drenar movimentos pendentes, sem enviar comandos físicos. O resfriamento opcional usa um relógio de exposição acumulada, com multiplicador 1 + ganho × PWM/255, preservando o histórico quando a ventilação muda. Os indicadores de temperatura, contração e suporte térmico usam esse relógio; bico e mesa mantêm seus modelos anteriores. O cenário demonstra ganho sintético 2, com taxa triplicada no PWM máximo. Quatro métodos de teste verificam transições, subdivisão temporal, barreira de fila, novos cordões, parâmetros e reinicialização. O ganho não foi medido em impressora: não representa vazão real, aerodinâmica, transferência entre camadas, aderência ou empenamento. A nova matriz ainda precisa de confirmação. Biblioteca, firmware e instaladores permanecem inalterados.


## 14/12/2026 — Continuidade v3: suporte geométrico entre camadas

Foi acrescentado diagnóstico opcional da cobertura da linha central do último cordão horizontal por cápsulas XY de cordões da camada imediatamente anterior, admitindo tolerância de 5% na altura da camada. Os intervalos de interseção são unidos sem contar sobreposições duas vezes. O resultado informa fração e comprimento sustentados, número de cordões candidatos e intervalo estimado de temperatura terminal dos suportes no instante da consulta quando há resfriamento ativo. O cenário demonstra 52% de cobertura de um cordão de 10 mm por um inferior de 5 mm, incluindo sua extremidade arredondada de 0,2 mm. Quatro métodos de teste cobrem suporte parcial, total, ausente, sobreposição, exclusão da mesma camada e reinicialização. O modelo não estima área real de contato, resistência da adesão, transferência de calor ou empenamento; a análise se limita ao último cordão horizontal e ao histórico disponível. A rodada anterior teve sucesso em Windows/Linux, PrusaSlicer e Pages, mas macOS na regressão e três combinações visuais foram canceladas. A nova matriz ainda precisa de confirmação. Biblioteca e instaladores permanecem inalterados.


## 14/12/2026 — Continuidade v3: estimativa de contração térmica livre

O workflow Pages corrigido e o motor PrusaSlicer real concluíram com sucesso. Na regressão, Windows e Linux passaram e macOS foi cancelado; na matriz visual, oito combinações passaram e Chromium/macOS foi cancelado. Não se registra aprovação integral dessas matrizes. O laboratório térmico passa a aceitar coeficiente linear opcional de expansão/contração e estima encurtamento longitudinal livre a partir do comprimento de cada cordão e da queda de temperatura no seu ponto terminal (epsilon = alfa × delta T; delta L = L × epsilon). Relata deformação relativa máxima, maior encurtamento e soma de estimativas independentes, que não equivale à mudança dimensional da peça. O cenário usa alfa sintético 0,00008 por °C, sem atribuir valor medido a PLA, ABS ou PETG. Quatro métodos de teste adicionais cobrem equação analítica, geometria preservada, subdivisão temporal, coeficiente zero, limite assintótico, reset e validação. Não calcula tensões, aderência, transferência térmica, empenamento ou deslocamento real de geometria. O diagnóstico continua opcional, não envia comandos físicos e não altera biblioteca nem instaladores. Nova matriz pendente de confirmação.


## 14/12/2026 — Continuidade v3: resfriamento dos pontos terminais e correção do YAML Pages

A rodada anterior teve 205 testes registrados como aprovados e regressão bem-sucedida nas três plataformas, além de PrusaSlicer real. A matriz visual teve sete combinações aprovadas e duas canceladas; não se considera completa. O workflow Pages não iniciou por erro de sintaxe introduzido na edição da expressão regular de espera do artefato. A expressão foi restaurada literalmente, mantendo a verificação de visibilidade e permissões restritas; confirmação de execução ainda pendente. O planejador agora aceita resfriamento exponencial opcional, com temperatura ambiente sintética de 22 °C e constante de tempo configurável. Registra tempo e temperatura de entrega no último ponto de cada cordão, incluindo interrupção por limite térmico e compensação de retração, e apresenta temperatura mínima/máxima dos pontos registrados sem atualizar toda a geometria a cada tick. Novo cenário usa constante de 10 s; quatro novos testes verificam decaimento, subdivisão, interrupção térmica, validação e reset. Não é um modelo térmico espacial: não estima distribuição interna, transferência entre camadas, ventilação, propriedades reais, contração ou aderência. A cobertura é limitada aos trechos registrados; nenhuma alteração em firmware, biblioteca ou instaladores. A nova matriz ainda precisa de confirmação.


## 14/12/2026 — Continuidade v3: correção de deposição parcial e estabilidade da publicação

A auditoria do motor de deposição identificou que a geometria podia incluir a parte inicial de um movimento utilizada somente para compensar retração, ou a parte final percorrida abaixo do limiar térmico virtual. A correção restringe os cordões à subtrajetória em que o modelo efetivamente entrega material novo, usando a fração de progresso e o débito de retração. Três testes adicionais verificam início após compensação, independência de subdivisão e interrupção térmica. Também foi investigada a falha do workflow Mesa 3D Pages de 14/12: o upload do artefato foi confirmado, porém a API retornou zero artefatos no deploy imediato. Foi incluída verificação limitada de visibilidade do artefato antes do deploy, com permissão somente de leitura de Actions e até 12 tentativas. A causa externa não está confirmada; a alteração reduz o risco da condição de corrida e fornece erro explícito se persistir. Não modifica firmware, biblioteca nem instaladores. As matrizes recentes ainda precisam de confirmação; o deploy automático separado do GitHub havia concluído com sucesso.


## 14/12/2026 — Continuidade v3: geometria de cordões por cápsulas XY

A nova aproximação conserva a caixa de triagem inicial e refina a análise dos cordões depositados por uma cápsula no plano XY (retângulo orientado com extremidades circulares), limitada por intervalo Z. Isso reduz alertas falsos em trajetórias diagonais e considera cruzamentos, extremidades e deslocamentos verticais. Trechos efetivamente depositados são reunidos apenas quando contíguos e colineares; lacunas de alimentação e mudanças de direção física iniciam registros distintos, respeitando a capacidade de 4096 trechos. Cinco métodos de teste adicionais cobrem geometria diagonal, cruzamentos, extremidades, eixo vertical, lacuna de alimentação e trajeto integrado. O cabeçote retangular usa triagem inicial por caixa expandida e aproximação circular no refinamento; a geometria Z ainda é conservadora e o contato inicial permanece ignorado. Não há simulação de deformação, resfriamento, aderência, volume exato ou colisão física confirmada. O modo continua opcional e apenas diagnóstico. Na consulta inicial, a rodada anterior ainda tinha regressão e testes visuais na fila; não se declara aprovação antes do resultado. Biblioteca e instaladores não alterados.


## 14/12/2026 — Continuidade v3: crescimento sintético da peça e cruzamento de deposição

A rodada anterior confirmou sucesso da regressão serial/G-code, PrusaSlicer real e Pages; a matriz visual ainda estava na fila na consulta inicial. O planejador virtual ganhou rastreamento opcional de deposição com largura e altura declaradas. Registra até 4096 caixas conservadoras dos trechos efetivamente percorridos com entrega de material, incluindo execução parcial, sem criar geometria para extrusão estacionária. Em deslocamentos sem E positivo, verifica cruzamentos contra caixas depositadas e registra um alerta com índice do trecho e posição-base. A partida já em contato é ignorada para permitir sair do cordão recém-impresso. É uma aproximação diagnóstica: caixas de trajetórias diagonais podem superestimar ocupação, contato inicial ignorado pode ocultar riscos, e a geometria não representa resfriamento, deformação, aderência nem volume exato. O limite de capacidade sinaliza cobertura incompleta; não há autorização física. Novo cenário de laboratório e cinco testes adicionais (cruzamento, desvio elevado, obstrução parcial, subdivisão temporal e parâmetros/reset). Biblioteca e instaladores não alterados; nova matriz pendente de confirmação.


## 14/12/2026 — Continuidade v3: envelope de folga sob vibração

A rodada anterior confirmou aprovação das três plataformas (185 testes registrados no log macOS), matriz visual, PrusaSlicer real e Pages. O módulo modal agora calcula um limite superior analítico para o deslocamento relativo em cada fase de aceleração constante. O planejador expande as caixas de obstáculos com esse limite XYZ e registra o primeiro alerta de possível falta de folga ao longo da trajetória sintética ou durante repouso referenciado. O alerta informa obstáculo, início do intervalo, posição-base e margens; não confirma contato nem interrompe o movimento. A colisão nominal permanece independente e prioritária. O envelope é conservador e pode produzir falsos positivos; não determina a hora ou o local exatos de contato, não verifica vibração contra limites de curso, não substitui sensores ou medição física. Sete novos métodos de teste cobrem limite modal, obstáculo próximo/distante, preservação de colisão nominal, cópia e reset, repouso e referência desconhecida. Novo cenário no laboratório. Nenhuma alteração em firmware, biblioteca ou instaladores. A nova matriz precisa de confirmação.


## 14/12/2026 — Continuidade v3: vibração integrada à trajetória nominal

A rodada anterior confirmou aprovação da regressão multiplataforma, matriz visual, PrusaSlicer real e Pages. O planejador agora pode acoplar três modos de vibração independentes às componentes XYZ da aceleração nominal, com subdivisão exata das fases de rampa, cruzeiro e frenagem. A resposta residual decai durante intervalos ociosos; reinício e homing sintéticos reinicializam os modos. A configuração é opcional, preservando os cenários existentes. O novo cenário mostra o deslocamento relativo, velocidade e índice de energia modal sem alterar a posição comandada. Cinco testes adicionais cobrem fase nominal, independência de subdivisão temporal, acomodação, reinício e validação. A vibração é diagnóstico matemático unilateral: não altera a geometria de colisão, não simula impacto, torque ou acoplamento estrutural e não representa medições físicas. A nova matriz ainda precisa de confirmação; biblioteca e instaladores não foram modificados.


## 14/12/2026 — Continuidade v3: vibração e ressonância no laboratório virtual

A rodada anterior confirmou aprovação da regressão (175 testes registrados no log consultado), nove ambientes visuais, PrusaSlicer real e Pages. Foi acrescentado um módulo analítico isolado de oscilador massa-mola-amortecedor subamortecido, excitado pela aceleração nominal do cabeçote. O cenário selecionável compara dois amortecimentos sintéticos durante aceleração, cruzeiro, desaceleração e acomodação, com série temporal, picos amostrados, índice de energia modal e resposta harmônica de 10 a 100 Hz. Cinco novos métodos de teste verificam repouso, sinal, independência da subdivisão temporal, dissipação, ressonância e parâmetros inválidos. O cenário não interfere nas trajetórias nem no controle físico. Frequência de 40 Hz e amortecimentos de 0,05 e 0,25 são exemplos, não medições da máquina; a estimativa não modela acoplamentos, torque, correias ou colisões nem recomenda configuração real de firmware. Nova matriz pendente de confirmação; biblioteca e instaladores preservados.


## 14/12/2026 — Continuidade v3: limites físicos sintéticos após perda de passos

A rodada anterior confirmou sucesso na regressão multiplataforma, nove ambientes visuais, PrusaSlicer real e Pages. O planejador virtual agora verifica o primeiro ponto de saída do volume XYZ durante a execução, mesmo quando o comando nominal permanece dentro da mesa. A saída compete com colisões de obstáculos pelo primeiro evento, interrompe a trajetória, registra eixo e limite, descarta a fila e invalida o referencial. O contato nominal com a borda sem tentativa de ultrapassagem permanece permitido. Um novo cenário mostra o deslocamento residual após perda de passos no retorno e o bloqueio de uma trajetória nominalmente válida. Cinco novos métodos de teste cobrem limites positivos e negativos, bordas válidas, primeiro limite e consistência com aceleração. O modelo continua estritamente virtual, sem sensores, fins de curso reais ou verificação física do equipamento. A matriz desta rodada ainda precisa de confirmação. Biblioteca e instaladores não foram alterados.


## 14/12/2026 — Continuidade v3: colisão durante execução após perda de passos

A rodada anterior confirmou aprovação da regressão multiplataforma, nove ambientes visuais, PrusaSlicer real e Pages. O laboratório virtual integra agora o deslocamento físico sintético com a triagem de colisões: uma trajetória nominalmente livre pode colidir após perda de passos. O motor calcula o primeiro contato dentro do intervalo de execução, inclusive com aceleração, limita movimento e extrusão ao instante de contato, registra coordenadas lógicas/físicas e tempo, descarta a fila, desliga os alvos térmicos virtuais e invalida o referencial. Comandos que drenam a fila não prosseguem após a colisão. O novo cenário reproduz uma elevação nominal de 6 mm com deslocamento efetivo de 3 mm e contato no percurso horizontal. Cinco novos métodos de teste cobrem contato, subdivisão temporal, extrusão interrompida, drenagem implícita e reset. A proteção é exclusivamente sintética: caixas estáticas declaradas, sem sensores, homing físico, dinâmica de impacto ou peças em crescimento. A nova matriz ainda precisa de confirmação. Instaladores e biblioteca não foram alterados.


## 14/12/2026 — Continuidade v3: perda de passos no laboratório virtual

A rodada anterior confirmou aprovação da matriz de regressão, nove ambientes visuais, PrusaSlicer real e Pages. O planejador virtual distingue agora coordenadas lógicas de deslocamento físico sintético. A injeção determinística de perda parcial ou total por eixo contabiliza deslocamento efetivo, erro XYZ e maior desvio acumulado; a diferença persiste após desativar a falha, e o homing virtual restaura a origem nominal. O cenário de laboratório mostra uma perda de 3 mm que não aparece no M114 nominal. Cinco métodos de teste adicionais verificam perda durante movimento, inversão de sentido, isolamento de eixo, persistência, homing/reinício e validação dos dados. A injeção não representa eletrônica, vibração ou torque reais; a triagem de colisões permanece nominal, sem considerar o deslocamento físico injetado. Nenhum comando físico é enviado. A nova matriz ainda precisa de confirmação; sem reconstrução de instaladores nem alterações na biblioteca.


## 14/12/2026 — Continuidade v3: triagem contínua de colisões no planejador virtual

A rodada anterior confirmou aprovação da regressão Windows/Linux/macOS, nove ambientes visuais, PrusaSlicer real e Pages. O planejador virtual agora admite até 64 obstáculos estáticos em caixas XYZ e dimensões assimétricas do cabeçote. A interseção segmento-caixa expandida detecta cruzamentos e contatos mesmo quando os extremos do movimento estão livres, informa o primeiro obstáculo e ponto nominal de contato e rejeita a trajetória antes de modificar a fila. O laboratório oferece um cenário de trajetória bloqueada e desvio elevado, exclusivamente virtual. Cinco novos métodos de regressão cobrem cruzamento, preservação de fila, folga do cabeçote, contatos, primeiro obstáculo e limites de entrada. O modo sem obstáculos permanece compatível. Não há detecção física, malha integral da máquina, modelagem de homing ou peças em crescimento; a triagem não autoriza movimentos reais. A nova matriz ainda precisa de confirmação. Não houve reconstrução dos instaladores ou alteração da biblioteca.


## 14/12/2026 — Continuidade v3: aceleração e desaceleração no laboratório virtual

A rodada anterior teve regressão multiplataforma, nove combinações visuais, PrusaSlicer real e Pages aprovados. O planejador virtual ganhou um perfil opcional de aceleração constante com rampas triangulares ou trapezoidais, partida e parada em cada segmento, posição e extrusão integradas ao longo do perfil e compensação térmica proporcional ao percurso durante cruzamento de limiar. O modo linear anterior continua padrão para preservar os cenários existentes. O novo cenário selecionável no laboratório usa aceleração nominal de 100 mm/s², movimento de 20 mm a 10 mm/s e duração teórica de 2,1 s, sem enviar comandos à impressora. Cinco testes adicionais verificam rampas, interrupção, invariância por partição temporal e parâmetros inválidos. Não há lookahead de firmware, jerk, ressonância, detecção física de colisões ou certificação mecânica; a nova matriz ainda precisa de confirmação. Não houve reconstrução de instaladores nem alteração na biblioteca.


## 14/12/2026 — Continuidade v3: execução parcial no planejador virtual

A rodada anterior confirmou aprovação das rotinas de regressão, PrusaSlicer real, matriz visual completa e Pages. O planejador virtual agora contabiliza deslocamento XYZ, extrusão e retração a cada incremento de tempo executado, em vez de esperar o fim do movimento. Assim, a parada de emergência preserva a quantidade virtual já executada, sem contabilizar a parte descartada da fila. A injeção de obstrução a meio do movimento preserva o fluxo anterior; a estimativa térmica linear separa a fração acima do limiar virtual de 170 °C. Atualizações apenas de velocidade não consomem espaço de fila. Cinco testes adicionais cobrem interrupção parcial, retração, obstrução, equivalência de passos de tempo e fila cheia; o conjunto inteiro do planejador foi incluído na matriz Windows/Linux/macOS. Trata-se de simulação nominal de velocidade e fluxo, sem aceleração real, sensor físico ou verificação de colisão mecânica. A nova matriz ainda precisa de confirmação; não houve teste físico ou reconstrução de instaladores. Biblioteca e motores existentes preservados.


## 13/12/2026 — Continuidade v3: calibração assistida e verificação de movimento

A rodada anterior confirmou sucesso da regressão serial/G-code/recuperação em Windows, Linux e macOS, PrusaSlicer real, matriz visual completa e Pages. Nesta revisão, o assistente de movimento supervisionado de 2 mm compara coordenadas lógicas antes/depois via M114, após M400. Exige resposta inequívoca, ignora contadores de passos `Count`, verifica os três eixos e limites da mesa e rejeita divergência superior a 0,15 mm. O resultado apresenta o desvio por eixo no assistente, sem afirmar posição física confirmada. Seis testes adicionais cobrem posição inalterada, eixo não comandado, tolerância, contadores, respostas contraditórias e posição fora da mesa. A tolerância é nominal de diagnóstico, não certificação metrológica. Nenhum movimento adicional, gravação de firmware ou retomada automática foi introduzido. Nova matriz pendente de confirmação; sem testes físicos ou reconstrução de instaladores. Biblioteca e demais motores preservados.


## 13/12/2026 — Continuidade v3: diagnóstico de extrusão e regressão Windows

Na execução anterior, PrusaSlicer real, nove combinações de navegadores e Pages passaram; a regressão de recuperação passou em Linux/macOS, mas o Windows registrou WinError 32 na limpeza do banco temporário do teste de migração. A fixture agora fecha explicitamente a conexão SQLite após a transação, sem suprimir a falha. O diagnóstico nominal de G-code passou a separar percurso XY com E positivo, percurso sem deposição, retração, extrusão sem XY e E positivo em XY descontada a compensação de retração. Também registra limites de deposição, último Z, linhas não reconhecidas, alvos térmicos R e posição nominal após G28; a altura da primeira camada tem prioridade no perfil. O assistente exibe métricas e alerta sobre falhas do diário. Cinco testes de diagnóstico novos foram acrescentados. As estimativas não medem fluxo físico, não substituem análise de firmware e não autorizam retomada. A nova matriz ainda precisa de confirmação, sem teste físico nem reconstrução de instaladores; arquivos e motores anteriores preservados.


## 13/12/2026 — Continuidade v3: persistência de recuperação durante impressão

A rodada anterior passou nas quatro rotinas de projeto: regressão serial/G-code, PrusaSlicer real, matriz visual completa (incluindo Firefox Linux com Xvfb) e publicação Pages. Nesta revisão, o diário de recuperação grava a cada 25 comandos confirmados ou após cinco segundos desde a última tentativa quando chega nova confirmação, e tenta persistir o progresso antes de confirmar uma pausa. Falhas de escrita ficam explícitas no estado e no assistente de teste guiado; o último número persistido é separado do progresso em memória. A impressão mantém a política anterior de continuar em caso de falha do diário, sem tentar retomar automaticamente e sem confundir ACK com posição física. Três testes novos cobrem falha persistente, recuperação de escrita e pausa. A matriz serial inclui agora os testes de histórico, arquivo e laboratório de recuperação existentes. A nova execução ainda não foi homologada; sem teste físico nem reconstrução de instaladores. Não houve mudança de formato do banco nem da biblioteca de modelos.


## 13/12/2026 — Continuidade v3: descoberta de rede e WebGL Linux

A rodada anterior confirmou PrusaSlicer real, regressão serial/G-code e Pages aprovados. O Firefox Linux ainda falhou com `Error creating WebGL context` e WebGL2 indisponível; as outras oito combinações passaram. O workflow passa a usar Firefox com janela em Xvfb e renderização Mesa por software no Linux, mantendo as cinco etapas reais e o diagnóstico de falhas. A descoberta de rede agora diferencia respostas JSON compatíveis de candidatos não confirmados, não interrompe a busca na porta 80 antes de consultar 5000, evita proxies/redirecionamentos HTTP e restringe a sondagem ao /24 privado ou link-local, excluindo o próprio host. A identificação continua heurística e não autoriza impressão. Cinco novos métodos de regressão com rede simulada foram adicionados. A nova execução da matriz ainda precisa de confirmação; não houve teste de rede física ou reconstrução dos instaladores. Biblioteca e motores anteriores preservados.


## 13/12/2026 — Continuidade v3: identificação e regressão Prusa/Firefox

A execução anterior confirmou sucesso da regressão serial e G-code nos três sistemas e publicação Pages; PrusaSlicer falhou porque o perfil de extrusão relativa não reiniciava E a cada camada. O perfil agora declara `layer_gcode = G92 E0`, mantendo a pré-checagem e a revisão manual antes de qualquer envio físico. A identificação serial usa o campo FIRMWARE_NAME, exige confirmação da sondagem para impressoras e evita correspondências parciais de modelos (ex.: X100 não é X1); GRBL é identificado como CNC/laser. Foram adicionados quatro métodos de teste de identificação e duas asserções de perfil, e o teste do adaptador passou a integrar a matriz de regressão. O Firefox no Linux foi o único navegador reprovado (8 de 9 combinações passaram); o teste agora habilita WebGL explicitamente nesse ambiente e registra erros de inicialização e disponibilidade WebGL2 sem ocultar falhas. A causa definitiva do timeout não está confirmada. A nova matriz ainda exige execução e confirmação; não houve teste físico nem reconstrução dos instaladores. Biblioteca e motores existentes preservados.


## 13/12/2026 — Continuidade v3: comunicação serial e reconexão

A sondagem, configuração e envio de impressão compartilham a classificação de respostas: somente `ok` como palavra isolada, inclusive telemetria anexada, é confirmação; erros, pedidos de reenvio e parada reportados no mesmo lote invalidam a confirmação. Escritas incompletas e falhas da API Windows geram erro explícito. O monitor de temperatura pertence à sessão da porta, com evento de encerramento e validação da identidade antes da escrita; falhas durante a abertura/identificação fecham a conexão. O envio manual aceita um comando por chamada e espera finita de até 300 segundos. Foram acrescentados seis métodos de regressão, incluindo porta simulada, e workflow automático em Windows, Linux e macOS. A execução da matriz precisa ser confirmada no Actions; esta revisão não homologa hardware, recuperação de ACK atrasado, parada física, nem reconstrói instaladores. A biblioteca de modelos permanece inalterada.


## 13/12/2026 — Continuidade v3: pré-checagem estrita de G-code

O analisador existente passa a consumir integralmente os parâmetros, rejeitar duplicidades, parâmetros desconhecidos, sintaxe residual, alvos mutuamente exclusivos, avanços não positivos e limites térmicos inválidos. Movimentos antes do homing ou após M84 sem parâmetros são sinalizados. O escopo permanece Marlin cartesiano linear, ventilador 0, sem certificação física; comandos fora do subconjunto podem exigir revisão manual. Os 14 métodos de teste unitário específicos passaram em ambiente isolado com a constante MARKER reproduzida; não houve teste de hardware, interface, biblioteca completa ou reconstrução dos instaladores nesta rodada. Os 40 arquivos PARA_IMPRESSORA permanecem intactos.


Versão 3.2C.2. Autor: Douglas. Histórico consolidado; resultados antigos são registros históricos, não uma homologação desta versão.

## Revisão da biblioteca importada — 13/12/2026

Concluída a leitura dos 23 G-codes ainda não avaliados pelo visualizador existente, totalizando os 29 arquivos da biblioteca (seis avaliados na rodada anterior). A leitura em JavaScript adaptado retornou entre 99 e 574 camadas, inclusive o cubo maior (266) e os quatro arquivos de corpo (574 cada); contagens do visualizador, não confirmação física. Os resultados foram gravados no catálogo por hash Git do arquivo, sem alterar os originais. Conferência final: 40 caminhos originais, 37 conteúdos únicos, todos correspondentes ao catálogo em tamanho e hash de blob informado pela árvore Git.

O empacotamento comum aos três sistemas agora verifica também o hash de blob dos arquivos originais, além do tamanho, e rejeita links simbólicos. O teste de pacote Windows existente foi ampliado para comparar o conteúdo incorporado com o catálogo, inclusive ausência de cópias extras. Oito testes Python locais com dados sintéticos passaram (leitura, empacotamento, modificação de mesmo tamanho, ausência, inventário bloqueado, caminho inválido, link simbólico e tamanho divergente); as duas funções usadas foram copiadas e conferidas por comprimento e checksum FNV-1a com o código publicado. Não foi executado o teste do instalador completo, nem reconstruídos os instaladores. O acesso direto ao GitHub pelo ambiente local falhou por resolução DNS. Os oito conteúdos únicos STL/3MF continuam sem validação geométrica, pois o conector não oferece acesso binário nesta sessão. Não foram homologados a abertura no navegador, o servidor HTTP integral, a impressão física ou a qualidade das peças. Os G-codes continuam exclusivamente para visualização no fluxo da biblioteca. Nenhum novo motor ou recurso de impressão foi criado.

---

## Integração da biblioteca PARA_IMPRESSORA — 13/12/2026

Inventário do material adicionado no commit ddadcf36cc06697e114647d3d5c822934fb16342: 40 arquivos (6 3MF, 5 STL, 29 G-code), 37 conteúdos distintos por hash de blob Git, 80.296.192 bytes únicos. Três cópias exatas de um mesmo STL foram agrupadas no catálogo; todos os caminhos originais continuam preservados. Arquivos com mesmo tamanho, mas hash diferente, não foram tratados como duplicatas. O catálogo registra formato, tamanho, origem, variantes, identidade Git e estado de análise.

A entrada **Extras → Peças de teste da BLU-3 → Biblioteca importada — PARA_IMPRESSORA** permite pesquisar e filtrar o material. O tubo 3MF foi classificado como candidato a modelo 3D para abertura pelo importador existente, sem homologação geométrica. Os 29 G-code podem ser carregados no visualizador com marcador de simulação acrescentado apenas à cópia em memória, bloqueando exportação e envio físico pelo fluxo existente. Sete amostras técnicas únicas (2 STL e 5 3MF com nomes associados a testes) permanecem no inventário sem abertura automática; não se presume que sejam sólidos válidos. Os originais continuam no GitHub. A rota local serve somente itens catalogados habilitados, verificando tamanho e hash de blob antes de disponibilizar os bytes. A demonstração web apresenta o catálogo, mas não carrega os arquivos.

Seis G-code do material importado foram lidos pelo visualizador real em JavaScript adaptado: linhas (99 camadas/2115 deposições), colmeia (99/1808), concêntrico (99/2391), cubo BLU-3 (101/2538), modelo colmeia de 07/12 (99/1833) e amostra giroide (99/25423). Valores do visualizador, não contagem certificada de camadas físicas. A inspeção textual encontrou variantes de homing parcial e desligamento de motores; nenhum arquivo foi aprovado para envio físico. O conector não permitiu ler os binários STL/3MF nem validar a geometria; não foram testados integralmente todos os G-code. A distribuição Windows/Linux/macOS foi preparada para incluir cada conteúdo único uma vez ao reconstruir os pacotes, sem duplicar os arquivos na árvore do Git; os instaladores já publicados não foram reconstruídos. Verificação de cobertura e hashes dos 40 caminhos no catálogo sem divergências e 1.223 testes JavaScript adaptados aprovados. Servidor integral, navegador, download real, abertura do tubo e impressora física não homologados nesta rodada.

---

## Revisão de escopo e primeiros passos — 13/12/2026

A auditoria do repositório confirmou que os quatro modelos universais, o gerador dedicado do labirinto, a pré-checagem, a integração PrusaSlicer e os testes HTTP de impressão virtual já existiam. A entrega v3.3B registrou 312 comandos do labirinto enviados à impressora virtual. Os G-codes de cubo e engrenagem também já estão em SIMULACAO. Não duplicar essas funções. Nesta revisão, a leitura do G-code existente do cubo pela recuperação nova foi recusada na linha 6066 (G28 X0, homing parcial não suportado); isso é uma limitação específica do avaliador de recuperação, não ausência do G-code ou de testes de envio anteriores.

Corrigidos o manual e o tour existentes para explicar a primeira conexão, testes supervisionados dos eixos/alimentação, escolha do modelo e diagnóstico, além de retirar a orientação obsoleta de encostar o bico na peça e imprimir um arquivo de retomada. O painel USB verifica se a porta selecionada é a conectada antes de iniciar o teste, e o teste HTTP de sintomas não depende mais de uma contagem antiga. Sintaxe do app validada, 13 alvos do tour encontrados no HTML e seis verificações do painel USB aprovadas com DOM/API simulados. O CI da revisão 92a37ee registrou sete de nove jobs visuais bem-sucedidos; dois falharam (Firefox Ubuntu na execução do teste e Firefox Windows no upload de artefato). O teste de PrusaSlicer nativo também falhou. Esses resultados não homologam a revisão atual, o tutorial integral nem o hardware. Não houve execução do servidor integral nesta auditoria. Não reconstruir novos motores ou ampliar a recuperação até existir necessidade concreta; priorizar a validação local do fluxo inicial existente. Nenhuma retomada física após interrupção foi habilitada.

---

## Comparação da continuação nominal — quadragésima primeira etapa experimental (12/12/2026)

O assistente permite comparar a trajetória restante de um G-code carregado, depois da avaliação de referências e da aproximação virtual sem alertas da envoltória declarada. A função compareRecoveryContinuation usa o reconstrutor existente para registrar os movimentos originais a partir da primeira deposição da camada seguinte. Uma segunda passagem interpreta separadamente XYZ/E, modo absoluto/relativo, G92 E e velocidade nominal a partir do estado hipotético imediatamente anterior à primeira deposição restante. Compara origem, destino, E, incremento de extrusão e velocidade de cada movimento. Não produz G-code de retomada nem reexecuta a aproximação física. Não é uma simulação independente do firmware: as duas passagens compartilham o arquivo e o estado inicial reconstruído.

O relatório agrega por camada as deposições anteriores declaradas concluídas, deposições restantes e extensão nominal dos trechos restantes. Informa movimentos comparados, extrusão nominal das deposições, deslocamentos sem deposição, primeira divergência e movimentos com Z até a altura confirmada. Estes últimos geram alerta, mesmo se as duas trajetórias coincidirem. Deposição em camada anterior e comandos incompatíveis são recusados pelo reconstrutor; homing posterior ao limite interrompe a comparação. Limites: 100 mil movimentos restantes e 20 mil camadas na comparação, além dos limites do reconstrutor. O operador pode simular uma interrupção após N movimentos, inclusive zero, com registro do estado nominal; não representa perda física de posição nem autoriza nova retomada. O relatório é incorporado ao JSON existente. Alterações na avaliação ou no arquivo invalidam a comparação, e o SHA-256 é conferido antes de executar.

**Homologação parcial:** 14 novos testes JavaScript sintéticos e 1.209 anteriores reaplicados em ambiente adaptado, total de 1.223 aprovados, zero falhas finais. A primeira execução revelou erro de nome do campo de alertas, corrigido antes de publicar o código. Sintaxe de app.js verificada sem imports. Não foram testados arquivos reais de usuário, execução no navegador, Web Crypto nativo, servidor integral, planejador Python, impressão física ou instaladores. Não foram reexecutados testes Python nesta rodada. A comparação não valida colisões da continuação, aquecimento, fluxo, aceleração, parâmetros completos do firmware ou transição entre aproximação elevada e primeira deposição; não autoriza retomada física.

Próximos passos: homologar exemplos G-code reais de perfis suportados, cruzar a trajetória restante com o planejador virtual do servidor, estudar a aproximação e descida sem contato apenas em simulação, testar integração e relatórios antes de qualquer operação física.

---

## Backup portátil e restauração sem sobrescrita — quadragésima etapa experimental (12/12/2026)

A central de recuperação inclui exportação de histórico, exportação de um trabalho selecionado, download do G-code original verificado e importação de pacote JSON. A exportação usa uma transação de leitura SQLite para capturar um snapshot consistente dos registros e respectivos originais. É um backup lógico portátil do diário de trabalhos, não uma cópia binária de todo o banco SQLite, nem dos demais projetos e configurações do programa. Nenhum arquivo é enviado à internet pelo fluxo. O pacote contém originais e metadados, incluindo evidências de dispositivo quando existentes; deve ser guardado em local seguro.

O formato mesa3d-recovery-v1 contém SHA-256 de cada original e SHA-256 do conteúdo canônico do pacote, incluindo metadados. Datas numéricas são normalizadas para evitar divergência de representação após JSON no navegador. Os hashes detectam alterações acidentais, mas não são assinatura digital nem prova de autoria. Limites: 500 registros e 32 MiB de conteúdo canônico por pacote, 20 milhões de caracteres por original; históricos maiores exigem exportações individuais. Metadados, datas, IDs, progresso, estado, limites e duplicatas são validados. Registros corrompidos impedem a exportação do pacote que os contém; não são apagados. A validação de tamanho utiliza pré-checagem do conteúdo bruto e limite do JSON canônico. Não existe criptografia do pacote.

A restauração é uma importação atômica aditiva. IDs novos são inseridos, registros idênticos são ignorados e qualquer conflito de ID com dados diferentes cancela toda a transação, inclusive inserções anteriores do mesmo pacote. Não há substituição do diário atual, alteração de estados de envio, exclusão automática ou execução do G-code importado. O servidor bloqueia importações durante envio ativo ou encerramento da thread de impressão. O usuário confirma a importação pelo painel. O histórico atualiza a busca e indicador de armazenamento quando possível. A execução de impressão e recuperação física permanece separada e bloqueada para retomada.

**Homologação parcial:** 17 novos testes Python e 14 testes anteriores de histórico reaplicados, total de 31 casos aprovados com SQLite real. Os blobs Git dos módulos de arquivo/testes e do teste de histórico coincidem com os arquivos executados localmente; a classe PrintJournal utilizada foi copiada e conferida por comprimento e FNV-1a. Casos incluem exportação/restauração, idempotência, conflito e rollback, corrupção de original e manifesto, duplicatas, metadados, normalização de datas, progresso, limite, preservação e migração. Reaplicados 1.209 testes JavaScript em ambiente adaptado, zero falhas; sintaxe de app.js conferida sem imports. Não executados servidor HTTP integral, interface real, downloads/importação em navegador, testes Python de outros módulos, equipamento físico ou instaladores. Reproduzir a partir de PROGRAMA com `python -m unittest -v test_recovery_archive test_recovery_history`.

Próximos passos: simulação virtual de arquivos reais suportados, comparação de trajetórias, continuidade virtual sem extrusão, exportação em lotes de históricos acima do limite e teste integral do servidor/painel. Sem retomada física automática.

---

## Central de trabalhos recuperáveis — trigésima nona etapa experimental (12/12/2026)

O assistente de recuperação passa a consultar todos os trabalhos registrados no SQLite existente, e não apenas o último. A migração cria dois índices de data/identificador e estado/data/identificador, preservando a estrutura e os registros existentes. A busca literal sem distinção entre maiúsculas e minúsculas (Unicode casefold, sem remoção de acentos) consulta nome, metadados da impressora, SHA-256 e ID, sem incluir o corpo do G-code. A paginação por data e identificador usa ordenação decrescente e cursor estável; limite de 20 itens no painel e 50 na API. Inserções mais recentes não deslocam os itens da página seguinte, mas a consulta não é um snapshot de toda a base: alterações de estado durante a navegação podem alterar os resultados filtrados.

O operador pode filtrar envios interrompidos, integralmente confirmados, em andamento/sem fechamento ou não concluídos. O estado sending não distingue um envio ativo de encerramento abrupto sem registro final. O estado sent significa confirmação do envio, não impressão física concluída. Cada trabalho selecionado pode ter seu original carregado ou verificado individualmente por SHA-256 e tamanho UTF-8, com evidência da impressora consultada no momento da seleção. Metadados JSON ilegíveis são sinalizados sem excluir o registro. A verificação de integridade compara o texto com o hash armazenado; não é uma assinatura contra adulteração simultânea do texto e do hash.

A troca de trabalho invalida a geometria, a avaliação, os campos de altura e camada e as confirmações físicas. O plano só pode ser reconstruído depois de carregar o original selecionado, ou de escolher explicitamente o modo independente. Divergência de SHA-256 impede a associação do plano ao registro. A exportação JSON inclui o ID do trabalho e a evidência do dispositivo, quando associado. O indicador de armazenamento apresenta quantidade de registros e tamanho observado do banco e arquivos auxiliares, sem estimar espaço recuperável. Nenhum registro é apagado, arquivado ou compactado automaticamente. A base permanece local; o histórico não inclui impressões anteriores à existência do diário ou realizadas fora dele. Nenhum movimento ou retomada física é autorizado.

**Homologação parcial:** 14 novos testes Python 3.13.5 aprovados com SQLite real, usando cópia local da classe PrintJournal conferida por comprimento e checksum FNV-1a com o código publicado. O blob Git do arquivo de testes publicado coincide com o executado. Casos: banco vazio, filtros, Unicode, busca literal, ID/hash, paginação com datas iguais, inserção entre páginas, original antigo, adulteração, metadados inválidos, parâmetros inválidos, armazenamento, migração de esquema anterior e persistência. A bateria de 1.209 testes JavaScript adaptados foi reaplicada sem falhas; sintaxe de app.js conferida sem imports. As baterias Python anteriores não foram reaplicadas nesta rodada. Não foram executados o servidor integral, endpoints HTTP, navegador, Windows, impressora física ou instaladores. Reproduzir a partir de PROGRAMA com `python -m unittest -v test_recovery_history`.

Próximos passos: backup SQLite consistente e exportação de originais por trabalho, política de retenção explicitamente autorizada, continuação virtual com G-code real de perfis suportados, e integração/homologação do servidor e interface. Nenhuma retomada física habilitada.

---

## Planejador virtual determinístico — trigésima oitava etapa experimental (12/12/2026)

O laboratório existente recebe quatro cenários adicionais em um novo modelo opcional, VirtualPlanner. O simulador anterior e a conexão física continuam inalterados. A rota existente aceita somente nomes fixos de cenários e dimensões, com exclusão mútua; não aceita comandos livres do usuário. O modelo avançado não acessa portas seriais, rede, equipamentos ou diário de produção. Os cenários são exclusivamente sintéticos.

O planejador mantém fila FIFO de capacidade padrão 16 (configurável de 1 a 64 no código), coordenadas XYZ/E planejadas e executadas separadamente e relógio virtual explícito. G0/G1 aceita o movimento na fila e só o executa à medida que o relógio avança. M400 drena a fila. A representação de M114 mostra coordenadas planejadas e executadas do modelo, não pretende reproduzir todas as variantes reais de M114. G90/G91, M82/M83 e G92 E são interpretados no subconjunto suportado; limites e parâmetros inválidos são rejeitados sem alterar o destino. O modelo exige referencial XYZ e origem E definidos. A duração é simplificada, baseada em distância e velocidade sem aceleração, e limitada a 86.400 segundos virtuais por movimento.

O bico e a mesa evoluem a taxas lineares fixas de 6 e 1,5 °C/s a partir de 22 °C; M109/M190 modelam espera por aquecimento, sem PID ou espera real. A extrusão a frio é recusada. A contagem de material desconta a compensação de retração e ocorre ao concluir movimentos, não modela volume depositado ou extrusão parcial durante a interrupção. A falha de alimentação injetada deixa E avançar enquanto a contagem de material permanece inalterada. A condição de falha é conhecida pelo próprio injetor, não por sensor. M112 descarta fila, invalida referencial e desliga alvos térmicos virtuais; reiniciar perde a fila, coordenadas, estados e contadores do modelo. Nenhuma função permite retomada física.

**Resultados de execução local em Python:**
| Cenário adicional | Observação |
|---|---|
| Fila | destino X=10 mm confirmado enquanto X executado=0; após 3 s virtuais X=3; M400 conclui X=10 |
| Aquecimento | extrusão a frio recusada; bico 200 °C e mesa 60 °C alcançados em 55 s virtuais no cenário |
| Fluxo | E lógico final 4 mm, material contabilizado 2 mm após falha injetada; retração compensada sem dupla contagem |
| Reinício | fila descartada, XYZ/E desconhecidos, movimento sem referencial recusado |

**Homologação parcial:** 15 novos testes Python executados localmente, mais os 13 testes do laboratório anterior reaplicados usando suas cópias locais conferidas na rodada 37, total 28 aprovados. Os hashes Git dos dois novos arquivos publicados coincidem com os arquivos testados. Os quatro cenários adicionais foram executados separadamente e passaram. Bateria JavaScript adaptada de 1.209 casos reaplicada, sem falhas finais, e sintaxe do app conferida. Os 19 testes Python do assistente inicial não foram reexecutados. Não foi executado servidor integral, endpoint HTTP, navegador, firmware real, Windows, equipamento físico ou instaladores. O modelo não reproduz aceleração, lookahead, pressão, PID, filas reais, sensores, cinemática, colisões ou protocolos de Marlin. Nenhum G-code real de usuário foi homologado nesta rodada. Reproduzir a partir de PROGRAMA com `python -m unittest -v test_virtual_planner test_recovery_lab`.

Próximos passos: histórico pesquisável dos trabalhos recuperáveis, retenção e integridade do diário, testes com G-code reais permitidos, integração do planejador com o fluxo de recuperação somente virtual e homologação do servidor e interface. O motor multinúcleo de encaixes permanece pendente e não foi alterado.

---

## Laboratório isolado de recuperação e evidência de dispositivo — trigésima sétima etapa experimental (12/12/2026)

No assistente de recuperação, a seção Laboratório executa um cenário sintético fixo em nova instância de Virtual do programa e diário SQLite temporário. A rota local aceita somente o cenário e as dimensões; não recebe G-code do usuário, não consulta nem escreve na conexão ativa, não modifica o diário de produção e limita a execução a um cenário simultâneo. O trajeto de teste não aquece nem extruda. O laboratório registra confirmações, reabre o banco, recupera e verifica o arquivo original e compara a posição XYZ/E nominal com a reportada pelo simulador por M114. A tolerância de comparação de 0,02 mm é apenas de teste sintético, não certifica precisão física.

Resultados observados na execução Python local:
| Cenário | Resultado da avaliação virtual |
|---|---|
| Referência nominal | Verificações compatíveis; sem autorização de retomada |
| Queda de energia / reinício simulado | Bloqueado; referencial desconhecido e coordenadas divergentes |
| ACK sem execução, injetado | Bloqueado; diferença de 2 mm em X |
| Movimento sem persistência, injetado | Bloqueado; diferença de 2 mm em X |
| Deslocamento reportado de 1,5 mm, injetado | Bloqueado |
| Deslocamento não reportado, injetado | Bloqueado por referencial inválido mesmo com M114 correspondente |
| Arquivo divergente | Bloqueado |
| Instância USB divergente | Bloqueado |
| Fixação não confirmada, injetada | Bloqueado |

As falhas são injetadas no laboratório; não constituem reprodução completa do firmware, fila de movimentos, dinâmica do motor, queda de energia real ou deslocamento físico. A perda silenciosa é conhecida pelo injetor de falhas, não detectada por sensor. Todos os relatórios mantêm retomada_autorizada=false.

A enumeração do registro do Windows passa a derivar SHA-256 do caminho da instância USB/FTDI quando existe um único candidato para a porta. A conexão registra essa evidência no diário de novos trabalhos físicos. O assistente compara o último trabalho e a instância atualmente enumerada, além dos metadados disponíveis (firmware, modelo, versão e dimensões). A porta COM isoladamente é insuficiente; o mesmo identificador de instância pode permanecer em situações que não comprovam a identidade do equipamento. Não é número de série verificado, não é autenticação e nunca confirma identidade física. Registros antigos, máquinas sem evidência única e impressoras não conectadas podem permanecer inconclusivos. A informação exibida no plano é uma fotografia da consulta feita na abertura do assistente, não monitoramento contínuo.

**Homologação parcial:** 13 novos testes executados com Python 3.13 e SQLite real, todos aprovados. Os dois novos arquivos locais de laboratório/testes tiveram seus hashes de blob Git conferidos com o repositório; os trechos Virtual, PrintJournal e checked_dimensions usados no teste foram copiados das fontes existentes e conferidos por comprimento e checksum FNV-1a. Não foi executado o servidor integral. Os nove cenários também foram executados separadamente; um nominal compatível e oito bloqueados. A bateria anterior de 1.209 casos JavaScript foi reexecutada em ambiente adaptado, zero falhas finais, e a sintaxe de app.js foi conferida. Reproduzir o laboratório a partir de PROGRAMA com `python -m unittest -v test_recovery_lab`. Os 19 testes Python anteriores não foram reexecutados nesta rodada. Registro Windows, endpoint HTTP integrado, interface real, impressão física, instaladores e integração com G-code real de todos os perfis ainda não homologados.

Próximos passos: executar testes integrados do servidor e do painel em Windows, aperfeiçoar o simulador com fila e estados modais, validar G-code reais, criar histórico de trabalhos recuperáveis e testes de cenários de retomada sem extrusão. Manter bloqueio de retomada física até comprovação de referencial e avaliação mecânica apropriada.

---

## Envoltória assimétrica, obstáculos e identidade do original — trigésima sexta etapa experimental (12/12/2026)

Na recuperação, informe seis extensões não negativas do cabeçote em relação à ponta (X−, X+, Y−, Y+, Z−, Z+), com dimensões positivas em cada eixo e limite de 100 mm por direção. A caixa inclui ponta, ventoinhas, sensores e demais componentes declarados; não pressupõe simetria. Cadastre até 32 obstáculos adicionais, uma linha por caixa em coordenadas Xmin Ymin Zmin Xmax Ymax Zmax (mm). A caixa das deposições anteriores continua incluindo todas as peças do arquivo até a camada indicada, desde Z=0 até o maior topo nominal/medido. A triagem amplia cada caixa de obstáculo pelos deslocamentos inversos do cabeçote e margem de 5 mm, e verifica continuamente os segmentos retilíneos (interseção por intervalos). Contato de limite conta como interferência. A altura de travessia fica 0,01 mm acima do maior limite expandido, ou na altura inicial se esta for maior. A escolha de subir acima de todos os obstáculos é conservadora, não busca rotas alternativas. Uma elevação inicial interceptada, posição fora do volume nominal ou falta de altura impede a navegação virtual.

A prévia apresenta a vista superior, obstáculos e marcador de posição. Percorra os incrementos virtuais de no máximo 2 mm com controle deslizante e botões anterior/próximo; o cálculo usa posições interpoladas, sem descida, sem comandos e sem acionamento da impressora virtual do servidor. A interseção é analisada continuamente antes da navegação, não apenas nos incrementos. O limite do volume informado corresponde à ponta, não à ocupação mecânica integral do cabeçote, e depende de medições corretas. A simulação não verifica cabos, cinemática, flexão, acessórios não declarados ou posição física; uma caixa pode bloquear trajetórias que seriam possíveis com um modelo detalhado.

O relatório JSON e a simulação calculam SHA-256 do texto original com Web Crypto, comparam com o último registro quando disponível e informam correspondente, divergente ou sem registro. Se o original recuperado do diário tiver hash diferente, a avaliação/exportação é bloqueada. Um arquivo independente divergente pode ser simulado somente após confirmação explícita de que não está associado ao diário. A identidade do arquivo não confirma a identidade física da impressora. Mudanças nos parâmetros invalidam simulação e respostas assíncronas antigas; exportação recalcula o hash e verifica o arquivo atual. A geração de SHA-256 requer contexto seguro e Web Crypto; sem suporte, a exportação apresenta erro em vez de inventar um hash.

**Homologação parcial:** 18 novos casos JavaScript (envoltória assimétrica, obstáculos, interseção contínua, contato, limites, incrementos, bloqueios e classificação da identidade). Bateria total de 1.209 casos aprovados em JavaScript adaptado, zero falhas finais. Sintaxe do aplicativo conferida com imports removidos. A função de classificação de hash foi testada; o ambiente de testes não dispõe de Web Crypto nem TextEncoder, portanto o cálculo nativo de SHA-256 e o fluxo assíncrono real de exportação não foram executados. Testes Python, servidor integral, navegador, impressora virtual do servidor, impressora física e instaladores também não foram executados. Reproduzir os testes de recuperação com `node --test PROGRAMA/web/printer-setup.test.mjs`. Nenhuma retomada física habilitada.

Próximos passos: testes de integração do diário e identidade real do equipamento, execução do fluxo em simulador do servidor, comparação de telemetria e posição, aprimoramento do modelo mecânico e homologação antes de habilitar qualquer recuperação física. Não liberar descida automática contra a peça.

---

## Reconstrução modal e aproximação virtual — trigésima quinta etapa experimental (12/12/2026)

Depois da avaliação de referências compatíveis, o assistente de recuperação oferece a reconstrução de um subconjunto linear, cartesiano e de ferramenta única do G-code Marlin. Lê o arquivo inteiro, registra o estado nominal na última deposição da camada indicada e imediatamente antes/depois da primeira deposição da camada seguinte. Reconstrói XYZ/E, modo absoluto/relativo, velocidade, alvos térmicos, ventilação, fatores de velocidade/fluxo e parâmetros de aceleração reconhecidos. Estados não declarados permanecem desconhecidos. Não assume que esses estados correspondam à posição física da máquina. Não gera comandos executáveis de recuperação.

A análise recusa sintaxe ou parâmetros não compreendidos, arcos, macros, origem XYZ alterada, homing parcial, unidades em polegadas, coordenadas fora do volume, deposição não planar, camadas fora de ordem e retração pendente ao depositar. Exige origem de extrusão explicitamente definida, referencial nominal inicial, alvos térmicos e velocidade conhecidos no limite. Limites de 20 milhões de caracteres e um milhão de comandos. Pode rejeitar arquivos válidos de outros perfis ou mesmo arquivos Marlin com comandos adicionais. A classificação da deposição é nominal, não mede fluxo ou material. Não verifica todas as capacidades ou estados persistentes do firmware. Nenhuma retomada automática, mesmo quando a reconstrução for concluída.

A aproximação virtual utiliza a caixa delimitadora de todas as deposições até a camada indicada (incluindo outras peças presentes no arquivo), altura física declarada, raio XY e extensão abaixo da ponta informados pelo operador, e margem mínima de 5 mm. A representação mostra uma elevação hipotética e deslocamento horizontal acima do topo, sem descida. A análise sinaliza coordenadas fora da mesa, elevação inicial próxima da caixa e falta de margem Z. É uma triagem conservadora de caixa, não um verificador de colisão tridimensional da máquina; não contempla grampos, cabos, acessórios, cinemática ou objetos físicos não representados. Os limites XY representam a ponta nominal, não a ocupação mecânica integral. A figura SVG apresenta os pontos e suas alturas; não movimenta o cabeçote nem se comunica com a impressora virtual do servidor. Os resultados são incorporados ao JSON existente, sem criar arquivo de documentação adicional.

**Homologação parcial:** 24 novos casos JavaScript de reconstrução modal, limites, modos relativos, rejeição de comandos ambíguos, retração e aproximação virtual. Total de 1.191 casos aprovados em JavaScript adaptado, zero falhas finais. Sintaxe de app.js verificada sem imports. Não foram executados Node nativo, navegador real, testes Python, transporte USB, impressora virtual do servidor ou impressora física. Instaladores não reconstruídos. Próximos passos: fortalecer parser e vincular SHA-256 ao plano, identificar estados não reconstruíveis, testar com arquivos reais dos perfis suportados, modelar envoltória física e validar em simulador do servidor antes de propor qualquer retomada supervisionada.

---

## Alinhamento físico assistido para recuperação — trigésima quarta etapa experimental (12/12/2026)

Abra Continuar de onde parou ou Avaliar recuperação de impressão. Carregue o G-code original registrado ou importe o arquivo correto. Escolha a camada de referência e leia seus contornos. O motor separa ciclos fechados dos segmentos classificados como perímetro externo na prévia, excluindo outras camadas, purga e suportes. Não identifica automaticamente qual ciclo corresponde à peça física. Contornos abertos, duplicados, ramificados ou sem área são recusados; não há soldagem aproximada de vértices. Limites: 100 mil segmentos externos e 128 contornos por camada. O modelo de visualização não é uma reconstrução física certificada, e a validade dos segmentos depende do leitor de G-code existente.

Selecione o contorno correto. A vista superior mostra pontos A, B, C e D sugeridos, quando disponíveis, em vértices reais. Também permite seleção manual de três ou quatro vértices distintos e não colineares. Registre as coordenadas físicas correspondentes na origem conhecida da mesa. O ajuste rígido XY calcula rotação, translação, resíduo e desvio da posição nominal, sem escala ou reflexão. Uma peça girada ou deslocada pode ter geometria compatível, mas não recebe confirmação de alinhamento nominal. A simetria pode ocultar orientação incorreta; a correspondência física dos pontos continua responsabilidade do operador. A tolerância inicial de 0,25 mm é um parâmetro de avaliação, não uma precisão garantida de impressão.

Informe a altura medida e a última camada realmente completa confirmada visualmente. O sistema compara o Z nominal, informa a próxima camada e verifica se há margem nominal de pelo menos 5 mm acima da altura informada dentro do volume Z. A tolerância inicial de altura é 0,1 mm, ajustável de 0,01 a 0,5 mm; não se infere automaticamente a última camada pela medida nem se afirma que a margem elimina colisões. Confirme origem/dimensões, orientação, fixação e camada completa. O relatório JSON registra as medidas, resultados, confirmações e retomada_autorizada=false. Alterações invalidam o resultado; mudança de arquivo ou mesa impede a exportação do plano antigo.

**Homologação parcial:** 17 novos testes JavaScript, incluindo contornos isolados, múltiplos ciclos, seleção manual, translação, rotação, reflexão, escala, colinearidade, tolerâncias e altura. O primeiro teste de reflexão revelou orientação matematicamente indeterminada; a implementação passou a retornar rejeição explícita. Reaplicada a bateria de 1.150 casos anteriores: 1.167 aprovados em JavaScript adaptado, zero falhas finais. Sintaxe do aplicativo verificada com imports removidos. Não foram executados nesta rodada os testes Python, os eventos SVG em navegador real, o servidor HTTP integral, impressão física nem instaladores. O plano é somente avaliação, sem deslocamento do bico, homing, aquecimento, alteração de origem ou emissão de G-code de retomada.

Próximos passos: reconstrução verificável do estado modal do arquivo original no limite da camada confirmada, prévia da trajetória de aproximação com envoltória do cabeçote, confirmação da identidade do arquivo e do equipamento, e testes de recuperação em máquina virtual antes de qualquer habilitação física. Não retomar automaticamente depois de perda de energia.

---

## Assistente inicial de impressora e diário de recuperação — trigésima terceira etapa experimental (12/12/2026)

O código publicado na rodada anterior passou a inventariar passivamente as portas seriais a cada quatro segundos no servidor local, com notificação de novas portas na interface. Sondagem ativa pelo botão ou configuração opt-in; abrir uma porta pode reiniciar a placa. Conexão exige seleção explícita e confirmação do perfil físico. O painel oferece leitura M115/M105/M114, testes supervisionados de 2 mm por eixo com homing previamente realizado pelo operador e bico elevado, e teste de alimentação de 2 mm com confirmação de temperatura, bico livre e material. O pré-aquecimento é realizado pelo painel da impressora. Comandos ativos do assistente limitados a Marlin cartesiano. Os sintomas de diagnóstico do teste universal incluem movimento no canto, bico alto sem material e interrupção de fluxo.

O envio físico USB passa pelo verificador estático de G-code e dimensões configuradas na conexão; arquivos experimentais, comandos não aceitos e alertas bloqueiam a impressão. A verificação não certifica limites mecânicos reais, origem física, colisões ou estado térmico. Cancelamento não ordena mais elevação automática de Z. O assistente usa bloqueios do servidor, mas o transporte e as condições de concorrência ainda precisam de integração real.

O diário SQLite local guarda G-code original, SHA-256, identidade informada da impressora, número de comandos confirmados a cada 25 comandos e estado do envio. A posição física pode divergir das confirmações por causa da fila de movimentos; até 24 confirmações podem não estar persistidas em uma interrupção abrupta, além de falhas de gravação. O último envio, inclusive completo, pode ser consultado. Impressora virtual não gera diário físico. Limite do arquivo registrado: 20 milhões de caracteres; política de retenção ainda pendente. O gerador legado de retomada direta foi substituído por avaliação sem comandos, por risco de alteração de origem e movimento contra a peça.

A rodada 33 registrou 1.150 testes JavaScript aprovados em ambiente adaptado e adicionou 19 testes Python do assistente e diário. Nesta consolidação os 19 casos Python não foram reexecutados; não se confirma o funcionamento da máquina real, do servidor integral ou dos instaladores. Reproduzir com `python -m unittest test_printer_setup` a partir de PROGRAMA e `node --test PROGRAMA/web/printer-setup.test.mjs` a partir da raiz. Nenhuma retomada física automática está habilitada.

---

## Cache de BVH e retomada de posições — trigésima segunda etapa experimental (12/12/2026)

O motor de triagem reutiliza as árvores de volumes delimitadores (BVH) e os representantes de cascas previamente preparados para buffers idênticos durante a mesma tarefa. O cache LRU tem limite de 60 mil triângulos preparados; esse limite não corresponde à memória RAM total. As malhas e árvores não são modificadas durante as verificações. O cache de referenciais anterior continua limitado a 24 MiB de buffers. Nenhum dado é reutilizado entre tarefas independentes.

Na análise de grupos, depois da primeira passagem, o saldo global disponível pode ser distribuído entre os pares que ficaram incompletos. A retomada começa após a última posição concluída; a posição interrompida precisa ser recalculada e todas as operações já gastas continuam contabilizadas. Na análise de sequências, ocorrências posteriores do mesmo par e movimento podem continuar o prefixo concluído, sem tratar um resultado parcial como cache completo. Os relatórios anteriores não são reescritos retroativamente. As métricas distinguem árvores preparadas, reutilizações e posições adicionais por retomada. A barra de progresso de grupos contabiliza a primeira passagem por pares, não as operações internas de retomada.

**Comparativo executado:** rosca gerada com 26.780 triângulos nas duas peças, seguida de um par distante, 21 posições e orçamento global de 2 milhões de operações. A quota inicial de 1 milhão permitiu 15 posições na rosca; a segunda passagem aproveitou o saldo restante e concluiu 18/21 posições, três adicionais. O limite total de 2 milhões foi respeitado. Houve três construções e três reutilizações de BVH (seis acessos). O resultado continua incompleto e não demonstra redução de tempo real. A ordem invertida (par distante primeiro) já atingia 18 posições na etapa anterior; esta melhoria permite recuperar parte do saldo quando o par denso vem primeiro.

**Homologação parcial:** sete casos novos sobre reutilização, isolamento entre tarefas, limite de triângulos preparados, retomada, preservação dos prefixos, correspondência com a análise sem restrição e orçamento global. Um caso inicial de teste não provocava retomada no orçamento escolhido; o cenário foi corrigido para verificar diversos orçamentos e exigir avanço efetivo. Reaplicados 1.137 casos anteriores: 1.144 aprovados em JavaScript adaptado, zero falhas finais. Sintaxe do aplicativo conferida sem imports. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Navegador, Web Worker real, RAM total, tempos de execução e instaladores não homologados. Paralelismo multinúcleo e distribuição por estimativa de complexidade ainda não implementados nesta etapa. Permanecem as limitações da triagem amostral.

---

## Reaproveitamento de cálculos e orçamento adaptativo — trigésima primeira etapa experimental (12/12/2026)

A comparação de sequências mantém um cache temporário de resultados completos por par orientado macho/fêmea, referencial exato e parâmetros de movimento. Como todas as alternativas utilizam as mesmas malhas de entrada, análises equivalentes podem ser reutilizadas, inclusive na inversão do lado móvel. A classificação de contato final é recalculada de acordo com os vínculos pretendidos de cada etapa. Resultados incompletos nunca são reutilizados; não há cache entre tarefas ou sessões. As malhas transformadas para cada referencial também são reaproveitadas em um cache LRU limitado a 24 MiB de buffers, não de memória total do processo.

O orçamento global de operações permanece limitado a dois milhões por padrão nas triagens de grupos e sequências. A quota de cada par é recalculada pelo saldo dividido pelas comparações restantes; pares baratos, etapas não avaliáveis e resultados recuperados deixam saldo para verificações posteriores. Pares sem saldo ficam explicitamente incompletos. A distribuição ainda segue a ordem de processamento, não retorna aos primeiros pares incompletos e não garante uma distribuição ótima. A tela de comparação informa operações realmente executadas, pares e referenciais reaproveitados. O algoritmo geométrico, tolerâncias, quantidade de amostras e ressalvas de segurança permanecem.

**Comparativos executados no ambiente JavaScript adaptado:**

| Cenário | Antes | Depois | Resultado |
|---|---:|---:|---|
| Duas ordens distintas de três peças, com obstáculo | 654 operações | 474 operações | 27,5% menos operações; dois pares reaproveitados; mesma classificação relativa |
| Mesma ordem de três peças repetida (controle de cache) | 390 operações | 195 operações | 50% menos operações; três pares reaproveitados |
| Grupo com obstáculo distante e rosca gerada (13.326 + 13.454 triângulos), 21 amostras e orçamento global de 2 milhões | 15/21 posições da rosca com quota fixa de 1 milhão | 18/21 com redistribuição | 20% mais posições concluídas; ainda incompleto |

No cenário de rosca, o par distante consumiu 21 operações. O total subiu de 1.000.021 para 2.000.000 operações, aproveitando o saldo antes ocioso. Não significa redução de tempo; a execução avaliou mais posições dentro do mesmo teto global. A redução de operações nos outros exemplos não equivale necessariamente à redução de tempo de parede ou de RAM total. Não se alterou a geometria da rosca.

**Homologação parcial:** oito casos novos, incluindo reaproveitamento, direção relativa inversa, separação de referenciais, proibição de reutilização de resultados incompletos, isolamento entre tarefas, limite do cache de buffers, redistribuição e controle do orçamento. Total de 1.137 casos aprovados em JavaScript adaptado, zero falhas finais. Sintaxe do aplicativo conferida sem imports. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Comparativos são de operações e posições, não de tempo real. Navegador, Web Worker real, RAM total, impressão e instaladores não homologados. Paralelismo entre vários núcleos dentro da mesma tarefa permanece pendente.

Pendências: distribuição por custo estimado e retomada de pares incompletos, cache das árvores BVH, teste real de memória e tempo, paralelismo limitado e homologação de distribuição. Não certifica colisões contínuas nem montagem física.

---

## Triagem de colisões em trabalhador dedicado — trigésima etapa experimental (12/12/2026)

As três operações de triagem (par individual, grupos completos e alternativas de sequência) agora são despachadas para um Web Worker de módulo, separado da thread da interface, reutilizando o motor geométrico existente. As malhas são copiadas pelo mecanismo de mensagens, sem transferir a propriedade dos buffers originais. O cálculo de preparação das malhas na interface continua síncrono; a geração de conectores não foi transferida nesta rodada. Não há fallback silencioso para executar a triagem pesada na interface quando o trabalhador não estiver disponível.

O progresso representa posições concluídas na análise individual, pares processados na análise de grupos e etapas processadas na comparação de sequências. Um par/etapa processado pode ter resultado incompleto ou indeterminado; a barra não representa certificação geométrica nem estimativa de tempo. Os botões de triagem ficam desabilitados enquanto a tarefa correspondente está ativa. Cancelar encerra o trabalhador e descarta resultados pendentes; recalcular, mudar parâmetros, trocar grupo/restrições ou fechar/substituir o diálogo invalida a tarefa. Eventos atrasados são ignorados. Uma nova análise cancelada não publica resultados parciais; resultados anteriormente concluídos para a mesma sequência podem permanecer no mapa. Erros de inicialização e comunicação são apresentados na interface. Não altera a mesa de impressão.

**Homologação parcial:** nove casos adicionais de despacho equivalente, progresso real, orçamento incompleto, operação desconhecida, resposta do trabalhador simulado, cancelamento, evento tardio, erro e falha de inicialização. Bateria total de 1.129 casos aprovados em JavaScript adaptado, incluindo testes assíncronos aguardados, sem falhas finais. Sintaxe do aplicativo conferida com imports removidos e import.meta substituído no ambiente de teste. Reproduzir em Node com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. O protocolo do cliente foi testado com trabalhador simulado; criação de Web Worker no navegador/WebView, responsividade real, empacotamento do novo módulo, impressão e instaladores não homologados. Não há medição real de ganho de velocidade nem execução simultânea em múltiplos núcleos dentro de uma análise.

Pendências: cache de pares e referenciais, redistribuição de orçamento, benchmarks com roscas e montagens densas, redução de cópias de malhas, testes reais no navegador e distribuição. Limites de amostragem e ausência de certificação física permanecem.

---

## Animação nominal por etapa — vigésima nona etapa experimental (12/12/2026)

No Mapa de montagem 3D, planeje a sequência e escolha uma etapa com memória geométrica compatível. Em Movimento, selecione Trajetória nominal. O progresso manual e os controles Reproduzir/Pausar permitem acompanhar inserção axial, deslizamento, giro helicoidal e baioneta. Velocidades relativas de 0,5×, 1× e 2× sobre uma duração nominal de quatro segundos. A transformação rígida é calculada no referencial de montagem, inclusive para planos inclinados; quando a peça nova é fêmea, aplica-se a inversa da transformação relativa macho. As peças instaladas permanecem fixas, as futuras ocultas. Os pontos de conexão são esferas indicativas sobre as âncoras da peça atual, acompanhando a transformação; podem ser ocultados. A vista explodida permanece disponível. A troca de etapa ou fechamento interrompe a reprodução.

O resolvedor de memória geométrica foi centralizado e reutilizado pelo motor de triagem, evitando duplicação das regras de compatibilidade. Sem registro válido, com cópias/escala alterada ou operações simultâneas incompatíveis, a trajetória não é oferecida. Os alertas vermelhos representam os resultados da triagem da etapa, não uma detecção em tempo real. Não se simula deformação, torque ou força. O manual HTML continua com vistas explodidas ilustrativas, e tenta restaurar o modo e o progresso anteriores depois da captura. Não modifica a geometria, os vínculos ou as posições de impressão.

**Homologação parcial:** 17 novos testes, abrangendo os onze perfis individuais e composição mista, equivalência de poses inversas em cinco posições, eixo inclinado, retorno à identidade, resolução de registros, legado, operações incompatíveis e entradas inválidas. Reaplicados 1.103 casos anteriores: 1.120 aprovados em JavaScript com assert adaptado, zero falhas finais. Sintaxe do aplicativo conferida sem imports. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Reprodução real, renderização WebGL, enquadramento de movimentos longos, exportação HTML, impressão e instaladores não homologados. Não certifica a montagem física.

Pendências: executar a triagem em trabalhador dedicado, cancelamento e progresso, cache e redistribuição do orçamento, indicação temporal dos resultados amostrados e validação gráfica real.

---

## Manual visual de montagem — vigésima oitava etapa experimental (12/12/2026)

No Mapa de montagem 3D, planeje uma sequência e selecione uma alternativa. O painel Manual visual de montagem permite percorrer as etapas com os botões Anterior/Próxima ou com o controle deslizante; a posição zero retorna à visão geral. As peças já instaladas ficam verdes, a atual ciano, as peças de conexão douradas e os pares com alertas vermelhos; as peças futuras ficam ocultas. A separação da peça atual usa o controle de vista explodida existente. É uma separação radial ilustrativa, não a trajetória nominal do encaixe. Os IDs das conexões, perfis e peças envolvidas aparecem no texto da etapa. Quando a triagem geométrica tiver sido executada, a alternativa selecionada recebe os resultados correspondentes; resultados de outra ordem não são utilizados.

O botão **Exportar manual ilustrado (HTML)** gera um arquivo local independente com a ordem escolhida, instruções por etapa, identificadores, situação da triagem, alertas e imagens PNG incorporadas, capturadas da própria cena WebGL quando disponíveis. Não usa imagens externas ou geradas artificialmente. O arquivo pode ser aberto no navegador e impresso ou salvo como PDF por meio do diálogo de impressão. Se a captura gráfica estiver indisponível, o manual mantém o texto e sinaliza as imagens ausentes. A exportação tenta restaurar a etapa, a separação e a câmera originais. Não modifica a geometria, os vínculos ou a mesa de impressão. Os dados e o mapa JSON anteriores permanecem.

**Homologação parcial:** nove novos testes de estados por etapa, visão geral, etapa final, correspondência com triagem, rejeição de resultados desatualizados, múltiplos pinos, avisos, imutabilidade, entradas inválidas e resultados inconclusivos. Bateria acumulada: 1.103 casos aprovados em JavaScript com assert adaptado, zero falhas finais. Sintaxe do aplicativo conferida sem imports. A interface WebGL real, as capturas PNG, o download HTML e a impressão/PDF pelo navegador não foram executados nesta etapa. Não foram homologados a impressão física e os instaladores. Não certifica a montagem. Reproduzir os testes com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`.

Pendências: animação nominal de cada etapa, marcadores tridimensionais dos centros de encaixe, execução da triagem em trabalhador dedicado, cache e redistribuição do orçamento, validação de navegador e distribuição compilada.

---

## Triagem geométrica das sequências — vigésima sétima etapa experimental (12/12/2026)

No Mapa de montagem 3D, após Planejar sequência, use **Comparar trajetórias das alternativas**. O motor reconstrói cada movimento nominal a partir dos dados persistidos nos vínculos, transforma as malhas para o referencial da operação e verifica a peça que está sendo acrescentada contra todas as peças já instaladas, não somente seu par de encaixe. A movimentação do lado fêmea é avaliada pela transformação relativa equivalente do lado oposto. Vários pinos da mesma operação podem compartilhar uma trajetória; movimentos simultâneos de operações diferentes ou referenciais divergentes são inconclusivos, sem tentativa de adivinhar a direção.

Cada passo informa base, possível interferência, revisão necessária, análise inconclusiva ou ausência de cruzamento detectado nas amostras. O relatório por par indica posição de cruzamento ou contenção, contatos antecipados e orçamento esgotado. Contato na posição final de um par conectado não é automaticamente tratado como colisão. Encaixes elásticos exigem revisão mesmo quando a triagem rígida não detecta cruzamentos. As alternativas são ordenadas para revisão pelo número de interferências, depois de etapas inconclusivas e de revisões necessárias; não se afirma que a primeira é ótima ou fisicamente viável. O JSON do mapa inclui a triagem realizada, mantendo geometricValidated=false.

Limites: 32 peças, 20 mil triângulos por peça, 200 mil no conjunto, até dez alternativas no motor (três na interface), 21 posições por padrão e dois milhões de operações compartilhadas igualmente entre os pares de todas as alternativas. O orçamento não utilizado de pares simples não é redistribuído nesta etapa. Malhas densas, especialmente roscas, podem resultar em triagem incompleta. A análise é síncrona, não altera a cena, não verifica colisões contínuas, deformação, contenção simultânea a contatos, ferramentas externas nem movimentos de subconjuntos. Registros legados, cópias e escalas alteradas não recebem conclusão geométrica positiva.

**Homologação parcial:** 15 novos casos, incluindo comparação de alternativas diante de obstáculo previamente instalado, inserção macho/fêmea, legado, orçamento global, movimentos simultâneos, múltiplos pinos de mesma operação e quatro perfis básicos com malhas realmente geradas em referencial inclinado e transladado nos dois sentidos. Bateria anterior de 1.079 casos reaplicada com 11 casos novos (1.090 aprovados); em seguida, a suíte de colisões com mais quatro casos passou integralmente (57/57). Total combinado: 1.094 casos distintos aprovados em JavaScript com assert adaptado, zero falhas nas execuções finais. Sintaxe do aplicativo conferida sem imports. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Não foram homologados os eventos do navegador, a exportação real, a impressão física ou os instaladores.

Pendências: reaproveitamento de orçamento e cache, execução em trabalhador dedicado, visualização dos passos com peças já montadas, busca de alternativas geométricas e manual ilustrado.

---

## Memória geométrica de encaixes — vigésima sexta etapa experimental (12/12/2026)

Novos cortes com conectores e novas uniões de peças existentes registram uma memória versionada (trajectory.version=1) em cada vínculo macho/fêmea, sem mudar a versão do esquema de sessão existente. Os dados incluem ID da operação conjunta, perfil nominal, centro de rotação, três eixos ortonormais no referencial local da peça, raio e profundidade globais e individuais, folga e parede mínima. Para trilhos, guarda eixo e comprimento; para roscas, passo; para baionetas, giro nominal de 90°. Pinos de composição mista guardam o mesmo pivô e identificador de operação, com dimensões individuais. Não é um registro completo de todas as características de fabricação ou elasticidade.

O mapa compara os registros dos dois lados no referencial de montagem, não nas posições de impressão. Indica trajetória registrada, legado sem memória, memória parcial, divergência de referenciais ou conexão incompleta. Projetos antigos continuam legíveis, sem estimar dados ausentes. Recortes preservam os registros dos vínculos mantidos, convertendo os eixos e o pivô para as novas coordenadas locais. Uniões de grupos mantêm as memórias locais anteriores. Validação rejeita trajetórias inválidas, escalas e reflexões na transformação de referenciais; matrizes rígidas são exigidas para transformar a memória. A sessão, os snapshots e o JSON do mapa reutilizam os mecanismos existentes de serialização; não foi criado arquivo de estado adicional.

**Homologação parcial:** 40 novos casos, incluindo os onze perfis individuais e composição mista gerados pelo motor de geometria, equivalência de deslocamento e rotação nominais em quatro posições, transformação inclinada, recorte, união de grupos, legado, divergência e rejeição de dados inválidos. Reaplicados 1.039 casos anteriores: 1.079 aprovados em JavaScript com assert adaptado, zero falhas finais. Sintaxe do aplicativo conferida sem imports. Reproduzir em Node com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Os testes de recorte e união verificam transformação e metadados no motor, não eventos reais do Three.js. A persistência pelo navegador, impressão, instaladores e validação física não foram homologadas.

Pendências: reconstrução de trajetória a partir dos registros no referencial global, verificação geométrica das etapas do planejador e tratamento de vínculos múltiplos com movimentos incompatíveis. Não certifica uma ordem de montagem.

---

## Planejador estrutural de sequência — vigésima quinta etapa experimental (12/12/2026)

No **Mapa de montagem 3D → Sequência de montagem**, escolha uma peça base ou deixe a escolha automática. Informe opcionalmente uma precedência por linha, por exemplo `P3 -> P5` significa instalar P3 antes de P5. Use os IDs reais apresentados no mapa. Restrições de acesso ou interferências observadas podem ser registradas manualmente como precedências. Clique em Planejar sequência e selecione uma das até três alternativas. Cada passo identifica a peça, as peças já instaladas às quais ela se conecta, os IDs dos vínculos, os perfis e o lado macho/fêmea. Encaixes avançados e conexões simultâneas recebem alerta de revisão. O botão existente Exportar mapa JSON inclui a alternativa selecionada e as restrições, sem mudar o formato dos metadados persistentes. Trocar o grupo, a base ou as restrições invalida a proposta anterior.

O motor cria um grafo não direcionado de vínculos completos, ignora vínculos incompletos com aviso e identifica componentes desconectados e ciclos. Múltiplos pinos entre duas peças contam como uma única adjacência, mantendo todos os identificadores. A busca começa por uma base válida e acrescenta somente peças adjacentes à montagem parcial com precedências satisfeitas. Prioriza maior conectividade, com desempate determinístico por ID, e faz retrocesso limitado. Não afirma ordem ótima. Detecta precedências circulares, conflito com a base, ausência de sequência conectada e limite de busca, distinguindo impossibilidade estrutural de busca inconclusiva. Limites de 32 peças, 2048 vínculos, 256 precedências, 20 mil estados por padrão e três alternativas na interface. O motor não altera a cena ou as peças.

Os registros antigos não contêm orientação e parâmetros completos de cada trajetória de encaixe; portanto esta proposta não realiza verificação automática de colisões por passo, não demonstra acessibilidade física, não otimiza força ou tempo e não resolve a montagem simultânea de subconjuntos. Os alertas são informativos, não garantias. A geometria deve ser verificada separadamente; a exportação marca geometricValidated como false. Não há armazenamento persistente das restrições além do JSON exportado.

**Homologação parcial:** 28 novos casos, incluindo cadeia de cinco peças, inversão de base, alternativas com precedências, grafo desconectado, ciclos, múltiplos pinos, perfis avançados, limite de busca, avisos de cópias, entradas inválidas e cadeia de 32 peças. Reaplicados 1.011 casos anteriores: 1.039 aprovados em JavaScript com assert adaptado, zero falhas finais. Sintaxe do aplicativo conferida sem imports. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Eventos DOM, exportação real do navegador, WebGL, impressão e instaladores não homologados.

Pendências: persistência dos referenciais e parâmetros de trajetória por vínculo, verificação geométrica das etapas propostas, alternativas de subconjuntos, visualização coletiva e manual de montagem ilustrado.

---

## Verificação cruzada de grupos de montagem — vigésima quarta etapa experimental (12/12/2026)

Em **Conectar peças existentes → Configurar encaixes**, após calcular e verificar, o novo botão **Verificar grupos completos** analisa todos os pares entre o grupo móvel (lado macho) e o grupo fixo (lado fêmea). O alinhamento planejado da união é convertido para o referencial local da face, inclusive inclinada. As duas malhas calculadas substituem apenas as peças selecionadas na triagem; as outras são obtidas das geometrias existentes e dos referenciais planejados de montagem. Os membros móveis compartilham a mesma translação e rotação em torno do centro do conector. Nenhuma alteração na mesa, geometria original ou mapa é realizada durante a triagem.

O relatório identifica cada par por ID, posições avaliadas, primeiro possível cruzamento e primeira contenção, contatos e casos indeterminados. Não compara membros de um mesmo grupo. A análise é amostral, com 41 posições por padrão e transição da baioneta quando necessário. Limites conservadores: 32 membros, 64 pares cruzados, 20 mil triângulos por peça, 200 mil no total e orçamento global de dois milhões de operações, repartido entre os pares. Pares incompletos ou não avaliados são explicitados. A repartição é igualitária, sem reaproveitar saldo de um par; pode encerrar cedo em roscas densas. Não bloqueia a aplicação do encaixe. A visualização 3D continua mostrando somente o par selecionado; ainda não anima os demais membros. Não verifica montagem contínua, elasticidade, colisões internas do grupo ou sequência alternativa.

**Homologação parcial:** onze novos casos, incluindo um conjunto de cinco peças com seis pares cruzados, obstáculo entre membros não selecionados, contenção, rotação da baioneta, exclusão de pares internos, equivalência com análise individual, orçamento compartilhado, preservação das entradas e rejeição de entradas inválidas. Reaplicada a bateria anterior: 1.011 testes aprovados em JavaScript com assert adaptado, zero falhas finais. A sintaxe do aplicativo foi conferida sem imports. O fluxo de transformação Three.js e os eventos reais da interface não foram executados; a simulação de cinco peças testa o motor com coordenadas já alinhadas. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Node nativo, navegador, impressão e instaladores não homologados.

Pendências: planejamento de sequência por vínculos e interferências, animação de grupos, reaproveitamento do orçamento, trabalhador dedicado e certificação de intervalos.

---

## Contenção volumétrica e otimização da triagem — vigésima terceira etapa experimental (12/12/2026)

A ferramenta **Verificar superfícies na trajetória** passa a investigar contenção quando as superfícies não apresentam interseção e as caixas se sobrepõem. Para malhas com arestas fechadas e orientações consistentes, testa um vértice representativo de cada componente conexo nos dois sentidos, usando paridade de raios em três direções e descartando resultados ambíguos de borda. Uma peça dentro de uma cavidade vazia não deve ser confundida com matéria sólida. Malhas abertas ou resultados de raios inconclusivos são classificados como indeterminados. Não calcula volume de interseção; não investiga contenção simultânea com contatos de superfície, autointerseções ou topologia arbitrária. Não certifica montagem.

A busca de superfícies agora utiliza duas hierarquias de caixas (BVH), com transformação conservadora das caixas móveis e transformação dos triângulos somente quando necessários, reutilizada dentro de cada posição. Foram comparadas folhas de 2, 4 e 8 triângulos. Escolhida folha de 4 pelo número de posições completas no cenário denso de 41 amostras. Em rosca de raio 5 mm, profundidade 8 mm e folga 0,15 mm, com orçamento de 2 milhões de verificações, o motor anterior completava 4/5 e 22/41 posições; o novo completa 5/5 (899.958 verificações) e 30/41. As outras configurações completaram 29/41 e 27/41. A métrica é contagem de operações do respectivo algoritmo, não tempo de execução. O limite padrão da interface continua 600 mil operações; a rosca densa ainda pode ficar incompleta. O cálculo continua síncrono e amostral.

**Homologação parcial:** seis novos testes de contenção nos dois sentidos, múltiplos componentes, cavidade, malha aberta e movimento rotativo; duas expectativas antigas adaptadas para resultado indeterminado em malha aberta e encerramento por orçamento com posições iniciais concluídas. 1.000 casos aprovados em JavaScript com assert adaptado, zero falhas finais. Sintaxe do aplicativo conferida sem imports. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Navegador real, Node nativo, impressão, instaladores e colisões contínuas não homologados.

Pendências: análise de membros adicionais de grupos, orçamento por etapa, execução em trabalhador dedicado, certificação de intervalos e validação física.

---

## Triagem de superfícies durante a montagem — vigésima segunda etapa experimental (12/12/2026)

Após Calcular e verificar, clique em **Verificar superfícies na trajetória**, abaixo da prévia 3D. A ferramenta move virtualmente a malha macho em relação à fêmea, no mesmo referencial local e com as mesmas transformações da trajetória nominal, incluindo inclinação do plano, translação, trilhos, rosca e baioneta. Não modifica peças, mapa de montagem ou posições de impressão. Alterações dos parâmetros invalidam a triagem anterior.

São avaliadas 41 posições uniformes (incluindo extremos e, quando necessário, a transição da baioneta aos 70%). A hierarquia de caixas da malha fixa reduz candidatos e o teste dos eixos separadores dos triângulos distingue ausência de interseção detectada, possível contato e possível cruzamento transversal. A tolerância padrão é 0,0001 mm. O relatório informa a primeira posição amostrada com cruzamento transversal, quantidade de posições com contato e número de posições sem interseção detectada. Contato coplanar na posição final pode ser normal. O limite padrão de 600 mil verificações de nós/pares e 20 mil triângulos por peça protege o cálculo; se o orçamento acabar, a análise fica explicitamente incompleta. O cálculo é síncrono, podendo causar pausa na interface.

A triagem não é detecção contínua, não detecta contenção completa sem interseção de superfícies, não certifica penetração volumétrica nem ausência de colisões entre amostras. Não verifica outros membros de grupos, obstáculos externos, deformação, torque ou resistência. Não bloqueia aplicação dos encaixes, pois contatos e interferências previstas em cliques exigem interpretação. Não use ausência de cruzamentos detectados como garantia de montagem.

**Homologação parcial:** 25 novos testes, incluindo separação, contato coplanar, cruzamento, caixas sobrepostas sem contato, orçamento esgotado, rejeição de dados e uso das malhas reais dos onze perfis individuais. A rosca helicoidal excedeu o orçamento de dois milhões em uma primeira execução; a regressão revisada exige que a análise incompleta seja relatada corretamente, não que a rosca esteja livre de colisões. 969 testes anteriores reaplicados: 994 aprovados com assert adaptado em JavaScript, zero falhas finais. Sintaxe do aplicativo conferida por compilação da fonte sem imports. Reproduzir em Node: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs PROGRAMA/web/connector-collision.test.mjs`. Node nativo, navegador, impressão e instaladores não homologados.

Próximas etapas: otimizar malhas de roscas, verificar contenção, ampliar a triagem para todos os membros do grupo, analisar intervalos entre amostras e executar em trabalhador dedicado.

---

## Reconhecimento aprimorado de faces inclinadas — vigésima primeira etapa experimental (12/12/2026)

Em **Conectar duas peças existentes → Configurar encaixes → Buscar faces correspondentes**, a busca automática agora considera as normais ponderadas por área de ambas as peças. Direções opostas com áreas agrupadas semelhantes (razão de pelo menos 98%) são priorizadas antes de consumir o limite de candidatos; a comparação também considera os compartimentos vizinhos de quantização. A classificação é uma heurística: a validação exata dos contornos e da área permanece obrigatória. Isso favorece faces de encontro pequenas quando as faces laterais de segmentos com comprimentos diferentes são maiores. A seleção explícita, alternativa manual, limite de 20 mil triângulos por peça e orçamento de 12 candidatos por padrão permanecem. A busca não gira os objetos nem modifica as malhas; não é exaustiva, não reconhece faces internas arbitrárias e não corrige diferenças de subdivisão dos contornos.

Sete novos casos exercitam reconhecimento com limite de dois candidatos (inclinações 0°, 22°, 45°, 90° em dois azimutes, 135° e 180°), seguido de geração e auditoria de ambas as malhas para quatro perfis básicos em cada orientação (28 gerações). Corrigido também o zero assinado na transição de inserção da baioneta, detectado durante a regressão. A bateria de 969 casos foi executada em JavaScript com assert adaptado (comparações estritas de escalares e serialização para estruturas); zero falhas após a correção. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Não executados nesta etapa: Node nativo, navegador real, ensaio físico, colisões e instaladores. Nenhuma nova distribuição binária homologada.

---

## Trajetórias nominais de montagem — vigésima etapa experimental (12/12/2026)

Na prévia calculada do editor de conectores, selecione Trajetória nominal de montagem. O controle de progresso vai de 0% (posição inicial separada) a 100% (posição final de referência). Reproduzir/Pausar percorre o movimento automaticamente; o controle permite examinar posições intermediárias. A vista explodida anterior permanece disponível. O macho em ciano se move e a fêmea em verde permanece fixa, no referencial local do plano, inclusive para cortes inclinados.

Os pinos básicos e mistos usam translação axial. Trilhos percorrem o eixo X ou Y conforme selecionado. A rosca direita combina avanço axial e rotação de acordo com seu passo nominal, girando em torno do centro do encaixe. A baioneta inicia com as linguetas rotacionadas em 90°, avança axialmente e gira até a posição final. Os três cliques usam representação rígida ilustrativa: não simulam flexibilidade. A prévia utiliza as malhas reais produzidas pelo motor; não altera a geometria, os vínculos, a mesa de impressão ou o mapa salvo. Alterar parâmetros invalida o cálculo anterior e interrompe a reprodução.

A trajetória é uma referência cinemática, não prova que as peças possam ser montadas. Não há detecção de colisão, esforço, torque, deformação, atrito ou percurso otimizado. O recurso representa o par calculado, não a movimentação de todos os membros dos grupos. A confirmação de aplicação continua sujeita às auditorias anteriores.

**Homologação parcial:** 32 novos testes: 11 perfis reais gerados (101 posições por perfil), quatro casos de trilhos, três passos de rosca e pivô, um caso de etapas da baioneta, dois modos mistos e 11 rejeições de dados inválidos. Reaplicados 930 casos anteriores: 962 aprovados, zero falhas na bateria executada em JavaScript com assert equivalente ao Node. Sintaxe do aplicativo e módulo de prévia conferida. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Eventos de navegador, animação WebGL, trajetória física, colisões, impressão, instaladores e tradução integral não homologados.

Pendências: detecção de colisões ao longo da trajetória, simulação de grupos, calibração, validação gráfica, internacionalização e distribuição compilada.

---

## União de grupos de montagem — décima nona etapa experimental (12/12/2026)

Em Conectar duas peças existentes, selecione duas peças independentes, uma peça e um grupo, ou duas peças de grupos diferentes. A lista identifica o grupo atual de cada objeto. Oriente as faces correspondentes, escolha os encaixes, calcule e confirme. O sistema preserva os identificadores das partes e os vínculos anteriores; transfere rigidamente os referenciais dos membros para um grupo comum. Quando A pertence a um grupo, seu referencial é mantido; caso contrário, mantém-se o referencial de B se B já pertencer a um grupo. Nenhuma posição de impressão é alterada. Apenas as duas geometrias selecionadas recebem novos encaixes; as demais peças conservam sua geometria e suas posições relativas dentro do grupo. O mapa de montagem passa a apresentar a estrutura unificada.

O planejamento verifica matrizes rígidas, identificadores em conflito, limite de 128 vínculos por peça, cópias e escala 100% em todos os membros. Rejeita a interseção do plano com zonas protegidas de encaixes existentes e, na integração do aplicativo, sobreposição entre envoltórias de proteção antigas e novas. A alteração é planejada antes da confirmação, recalculada ao aplicar e precedida pelo registro de desfazer. Não fecha ciclos dentro do mesmo grupo. Não certifica colisões entre corpos completos de grupos diferentes, acessibilidade da trajetória nem resistência física.

**Exercício:** use cinco segmentos independentes com faces compatíveis e comprimento suficiente para separar os encaixes e suas zonas protegidas. Conecte A–B, C–D, depois B–C e D–E. Confira os cinco membros e os quatro pares no mapa de montagem. A posição de impressão deve permanecer inalterada. Tente conectar duas peças do mesmo grupo ou invadir uma zona protegida: a operação deve ser rejeitada. A cadeia de cinco peças foi testada no planejamento de metadados, não na interface gráfica com cinco malhas completas.

**Homologação parcial:** 31 novos testes: 16 combinações de referenciais e origem dos grupos, 1 vizinho com rotação relativa preservada, 1 cadeia de cinco peças, 7 rejeições e 6 verificações de zonas protegidas. Reaplicados 899 anteriores: 930 aprovados, zero falhas na bateria final executada. Ambiente JavaScript com assert equivalente ao Node; sintaxe do aplicativo conferida. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Não testados nesta etapa: execução do DOM/Three.js, união completa de malhas na interface, undo/redo real, colisões de grupos, montagem física, fatiamento, impressão e instaladores. Não constitui homologação final.

Pendências: simulação de trajetórias, colisões entre corpos, calibração, validação gráfica, internacionalização e distribuição compilada.

---

## Reconhecimento de faces correspondentes — décima oitava etapa experimental (12/12/2026)

Em Conectar duas peças existentes → Configurar encaixes, use Buscar faces correspondentes. O motor agrupa as normais dos triângulos de A, pondera a direção por área e avalia até 12 direções candidatas (limite de 20 mil triângulos por peça no reconhecimento). Para cada direção, verifica a correspondência das faces extremas opostas, incluindo as arestas dos contornos e a área líquida com furos. A lista mostra inclinação, azimute, área e quantidade de furos. A escolha permanece explícita, pois peças simétricas podem apresentar várias correspondências. Selecionar uma sugestão preenche os ângulos e calcula a prévia; somente Aplicar modifica as peças. O modo manual permanece disponível. A procura não gira as peças, não identifica faces internas ou arbitrárias e não resolve diferenças de tesselação. A geração e auditoria do encaixe continuam obrigatórias.

**Homologação parcial:** três configurações exploratórias de placas com quatro furos inclinadas foram inicialmente rejeitadas. A normal média ponderada por área e a tolerância dimensional de convexidade corrigiram essas rejeições sem alterar as paredes mínimas de projeto. 40 novos casos (36 combinações de quatro geometrias e nove orientações, com translação e preservação das entradas; quatro casos de alternativas, incompatibilidade e parâmetros inválidos). Reaplicados os 859 testes anteriores: 899 aprovados, zero falhas na bateria final executada em JavaScript com assert equivalente ao Node. Sintaxe do aplicativo conferida. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Os casos de reconhecimento verificam a direção e translação sugeridas, não certificam a geração de conectores em todas as sugestões. Interface real, WebGL, fatiamento, impressão e instaladores não homologados.

Pendências: ligação entre grupos existentes, simulação de trajetórias, calibração, internacionalização e distribuição compilada.

---

## Planos inclinados — décima sétima etapa experimental (12/12/2026)

A interface já contém os campos de inclinação e azimute da normal do plano. Nesta etapa foi verificada essa implementação existente e corrigido o motor: tolerância de convexidade proporcional às arestas e teste de interseção real entre cada triângulo candidato e a caixa de proteção, em vez de rejeitar todo triângulo cuja caixa delimitadora se sobreponha. A parede mínima e a profundidade continuam protegidas. A primeira bateria exploratória apresentou 16 rejeições em 32 combinações; após as correções, as 32 passaram com posicionamento manual central.

Em Cortar + conectores, indique a altura e os ângulos do plano. Inclinação 0° e azimute 0° mantém o corte horizontal; 90° e 0° define normal +X; 90° e 90° define normal +Y. O plano passa pelo centro XY da caixa da peça na altura selecionada. Para conectar peças existentes, informe a normal comum das faces extremas correspondentes. As coordenadas de posicionamento são relativas ao referencial local do plano. A orientação das peças para impressão deve ser revisada após aplicar; não há reconhecimento automático de faces arbitrárias.

**Homologação parcial:** 44 testes adicionais, incluindo 32 cortes inclinados de quatro perfis, 5 transformações de ida e volta, 3 transformações de pares alinhados, rejeição de profundidade excessiva, dois parâmetros inválidos e extremos do plano. 815 testes anteriores reaplicados: 859 aprovados, zero falhas na bateria final. A verificação utilizou JavaScript com assert equivalente ao Node e rotina de recorte real com tampas antigas omitidas. Os testes de pares transladados verificam a transformação do resultado, não o fluxo completo da interface. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Navegador real, fatiamento, impressão física, resistência e instaladores não homologados.

---

## Múltiplos encaixes em superfícies complexas — décima sexta etapa experimental (12/12/2026)

Nas ferramentas Cortar + conectores e Conectar duas peças existentes, seções côncavas simples ou vazadas passam a aceitar 2 ou 4 pinos axiais, iguais ou mistos, desde que existam regiões convexas distintas com espaço suficiente. Os quatro perfis básicos (circular, quadrado, hexagonal e cônico) podem ser combinados, com diâmetros e profundidades individuais no modo misto. Os nove perfis localizados continuam disponíveis para encaixes individuais. Os trilhos mantêm a restrição a prismas sólidos retangulares. Os limites de contornos e furos anteriores não mudaram.

O motor gera partições alternativas, seleciona candidatos com margem para a cavidade fêmea e parede mínima e procura uma atribuição de cada pino a uma célula distinta. A busca é limitada a 32 candidatos por perfil, 4096 passos e 32 soluções por partição, com até 64 configurações finais verificadas. Pinos iguais com dimensão automática recebem o menor raio adequado à combinação encontrada. As medidas explícitas são respeitadas ou rejeitadas. Pontos manuais não são deslocados silenciosamente. A reconstrução preserva as células não utilizadas e audita as costuras e volumes das duas malhas completas. A busca não é exaustiva: pode rejeitar uma solução fisicamente possível quando a partição não oferece regiões adequadas. Não garante quatro pinos em qualquer geometria côncava.

**Exercício:** use duas metades de uma placa vazada de 90 × 90 mm, cada uma com espessura de 15 mm e quatro furos quadrados de 10 mm centrados em (±25,±25). Escolha composição mista com dois ou quatro pinos, diâmetros de 4,0 a 4,6 mm, profundidades de 4,0 a 4,6 mm e folga de 0,25 mm. Calcule automaticamente, examine a prévia, copie as posições automáticas para ajuste manual e recalcule. O mapa conserva os perfis individuais. Não é um ensaio físico.

**Homologação parcial:** 92 novos testes (75 combinações de perfis, quantidade, geometria e altura; 5 dimensionamentos automáticos; 5 reaproveitamentos manuais; 1 conexão transladada; 6 rejeições). Dos 723 testes anteriores, 717 mantêm o comportamento esperado original; seis antigas rejeições de múltiplos pinos foram substituídas por rejeições de posições coincidentes ou dimensões inviáveis, devido à ampliação intencional de capacidade. Total da bateria revisada: 815 aprovados, zero falhas. Foram conferidos volumes, bordas, preservação de vazios quadrados, reentrâncias, medidas e posições. Ambiente JavaScript com assert equivalente ao Node; sintaxe dos módulos de interface conferida, sem execução real de navegador. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Não testados: WebGL e eventos reais, fatiamento, desempenho de produção, impressão física, resistência, instalação multiplataforma e tradução integral. Não constitui homologação final.

Pendências: faces inclinadas, conexão entre grupos existentes, trajetórias, calibração, internacionalização, validação gráfica e distribuição compilada.

---

## Múltiplos furos internos — décima quinta etapa experimental (12/12/2026)

O motor aceita até quatro furos convexos, separados e inteiramente contidos em uma borda externa convexa. Continua limitado a um conector localizado por face. Para duas a quatro aberturas, o limite é de 128 vértices somados nas bordas; o modo anterior de um furo mantém o limite de 512. Furos em contato, sobrepostos, aninhados ou fora da borda são rejeitados. As faces correspondentes precisam conservar as mesmas arestas, mas a ordem dos furos não precisa coincidir.

A nova triangulação constrói um grafo planar com arestas de contorno obrigatórias e diagonais que não cruzam as restrições nem atravessam outros vértices. Duas ordens de seleção de diagonais são avaliadas. As faces internas dos furos são excluídas; as costuras e a área líquida são verificadas antes de combinar regiões convexas e aplicar o encaixe. O editor existente já representa todos os contornos com preenchimento par-ímpar. A interface informa a quantidade de furos preservados. Os nove perfis localizados permanecem disponíveis, com posicionamento automático ou manual. Não é um algoritmo universal para regiões côncavas com furos ou ilhas separadas.

**Exercício:** use duas metades de uma placa de seção quadrada 90 × 90 mm, com quatro aberturas quadradas de 10 × 10 mm centradas em (-25,-25), (25,-25), (-25,25), (25,25), em milímetros. Cada metade tem espessura de 15 mm. Use um pino circular de diâmetro 4 mm e profundidade 4 mm, folga 0,25 mm, posição manual (0,0). Calcule e confira as quatro aberturas na prévia. A posição (-25,-25) deve ser rejeitada. Exemplo geométrico, sem comprovação de resistência física.

**Homologação parcial:** 52 novos casos: 36 combinações de quantidade de furos, perfil e altura; 5 perfis avançados; 1 posição manual; 1 conexão transladada; 1 extração visual de contornos; 8 rejeições. Reaplicados 671 testes anteriores: 723 aprovados, zero falhas na bateria final executada. Os testes verificam malhas fechadas, volumes e ausência de preenchimento horizontal nas aberturas quadradas. Ambiente JavaScript com assert equivalente ao Node; sintaxe do aplicativo e módulo visual verificada. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Não testados: navegador, WebGL, desempenho em malhas grandes, furos múltiplos de formatos não quadrados em amostras físicas, impressão, instaladores e traduções completas. Não constitui homologação final.

Pendências: múltiplos encaixes nas seções complexas, contornos côncavos com furos, faces inclinadas, ligação de grupos, trajetórias, calibração, internacionalização e distribuição compilada.

---

## Seções com um furo interno — décima quarta etapa experimental (12/12/2026)

Em Preparar → Cortar + conectores ou Conectar duas peças existentes, o motor aceita uma seção com contorno externo convexo e um furo interno convexo, inteiramente contido no material e sem contato com a borda. O editor de face representa ambos os contornos, inclusive o vazio, usando preenchimento par-ímpar. É possível aplicar um conector localizado, em posição automática ou manual, dentre os nove perfis compatíveis. A posição deve caber em uma região segura de material. Não são aceitos trilhos integrais, múltiplos conectores, furos múltiplos, ilhas separadas ou contornos externo/interno côncavos neste modo. Limite de 512 vértices no conjunto das duas bordas.

O motor extrai os ciclos de arestas separadamente e verifica contenção e convexidade. A correspondência das duas faces inclui as arestas de cada contorno, não só o conjunto de vértices. A triangulação anular preserva as bordas originais e sua área líquida; as células convexas candidatas permitem reutilizar o motor de encaixes. As tampas remanescentes são recompostas sem fechar o furo original, e ambas as malhas completas passam pela auditoria de arestas e volume. A conexão de peças existentes considera a área da face descontando o furo. A busca de regiões é conservadora, não uma operação booleana universal.

**Exercício:** importe duas metades de um tubo de seção quadrada com borda externa de aproximadamente 56,57 mm e abertura quadrada de 14,14 mm, espessura axial de 15 mm em cada metade. Alinhe as faces horizontais correspondentes, selecione pino circular, diâmetro 4 mm, profundidade 4 mm, folga 0,25 mm. Teste posição automática ou manual (0,-18) mm em relação ao centro da face. A posição (0,0) dentro do furo deve ser rejeitada. Confira o vazio no editor e na prévia calculada. Exemplo geométrico, não ensaio físico.

**Homologação parcial:** 43 casos novos (24 combinações de contornos quadrados/poligonais, perfis e alturas; 5 perfis avançados; 3 posicionamentos e conexões existentes; 7 rejeições de parâmetros; 3 rejeições de contornos incompatíveis; 1 inspeção do contorno visual). Reaplicados 628 casos anteriores: 671 aprovados, zero falhas na bateria final. Os testes de preservação do vazio recortam faces horizontais contra o polígono do furo e verificam ausência de área de preenchimento acima da tolerância numérica. Ambiente JavaScript com assert equivalente ao Node, sintaxe dos módulos visuais conferida. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Não testados: navegador real, eventos DOM, WebGL, fatiamento, impressão, resistência, instaladores multiplataforma e tradução integral. Não constitui homologação final.

Pendências: múltiplos furos, contornos côncavos com furos, múltiplos encaixes em seções complexas, faces inclinadas, ligação de grupos existentes, trajetórias, calibração, internacionalização e distribuição compilada.

---

## Seções côncavas simples — décima terceira etapa experimental (12/12/2026)

O motor passa a aceitar seções côncavas simples, como uma peça em L, para um conector localizado por face. Funciona tanto em Cortar + conectores como em Conectar duas peças existentes, mantendo as restrições anteriores de alinhamento e correspondência das bordas. No editor, o contorno mostra a reentrância real; escolha posicionamento automático ou manual. São aceitos os nove perfis localizados, quando as dimensões e espessura permitem. Trilhos continuam restritos a prismas retangulares; múltiplos conectores e composição mista em seções côncavas são rejeitados nesta etapa.

O algoritmo extrai um único contorno fechado, rejeita autointerseções em seções côncavas, triangula preservando a borda e tenta reunir triângulos em regiões convexas. Avalia até oito ordens de triangulação em seções menores e até 32 candidatos, priorizando a margem disponível. Insere o conector em uma região segura e recompõe as demais tampas sem preencher o vazio da concavidade. A auditoria final verifica arestas orientadas e volume das peças. Limite experimental: 512 vértices no contorno côncavo; acima de 128 triângulos a fusão de células é omitida. O método conservador pode rejeitar pontos válidos geometricamente caso as regiões candidatas sejam inadequadas. Não suporta furos, múltiplos contornos ou faces arbitrariamente inclinadas; não equivale a um motor booleano universal.

**Exercício:** seção em L com vértices em milímetros (-30,-30), (30,-30), (30,-5), (-5,-5), (-5,30), (-30,30), extrudada 40 mm. Corte a 20 mm, selecione pino circular, diâmetro 4 mm, profundidade 4 mm. Teste posição automática e manual (-18,12) ou (12,-18). O ponto (15,15) está fora do material e deve ser rejeitado. Confira a prévia e o mapa. Nenhuma prova de resistência física é implicada.

**Homologação parcial:** na primeira tentativa de partição, quatro das 36 configurações exploratórias foram rejeitadas; após ampliar as ordens de triangulação, todas as 36 passaram. Bateria final: 49 novos casos (36 combinações de perfis básicos, alturas e posições, 5 perfis avançados, 1 par existente transladado, 7 rejeições); 579 casos anteriores reaplicados: 628 aprovados, zero falhas na bateria final executada. Ambiente JavaScript com assert equivalente ao Node; análise sintática do aplicativo e módulo visual. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Não testados nesta rodada: navegador real, renderização WebGL, integração real com Three.js, fatiamento, desempenho em grandes malhas, impressão, resistência, instaladores e traduções completas. Não é homologação final.

Pendências: múltiplos conectores em seções côncavas, furos e contornos múltiplos, faces inclinadas, ligação entre grupos existentes, trajetórias de montagem, calibração, internacionalização e distribuição compilada.

---

## Composição mista de conectores — décima segunda etapa experimental (12/12/2026)

Em Preparar → Cortar + conectores ou Conectar duas peças existentes, selecione **Composição mista — pinos axiais**. Escolha dois ou quatro conectores e configure individualmente o perfil circular, quadrado, hexagonal ou cônico, diâmetro circunscrito e profundidade (zero = proposta automática). Folga e parede mínima são comuns. Use distribuição automática ou coordenadas manuais, inclusive o editor de face por clique e arraste. Calcule e verifique antes de aplicar; o resultado lista as medidas individuais e a prévia usa as malhas geradas. Cada conexão conserva seu tipo real e a própria envoltória de proteção no mapa.

O motor avalia partições convexas e associa os perfis às regiões distintas, testando até 4! atribuições por orientação e priorizando margem mínima após reservar os raios das fêmeas e a parede. As dimensões explícitas são preservadas ou rejeitadas. As automáticas são calculadas por região. A geometria final é auditada como duas peças completas, com costuras internas verificadas. A estratégia é conservadora e não garante encontrar todas as distribuições possíveis. Somente perfis de inserção axial básicos são combinados; não mistura roscas, baionetas, cliques nem trilhos, pois a montagem simultânea exigiria validação específica. Não se certifica encaixe físico simultâneo.

**Exercício:** prisma 40 × 40 × 40 mm, corte a 20 mm, composição mista com quatro pinos. Escolha circular, quadrado, hexagonal e cônico; diâmetros respectivos de 3,0 / 3,2 / 3,4 / 3,6 mm e profundidades de 2,0 / 2,5 / 3,0 / 3,5 mm; folga 0,25 mm; parede 1,6 mm. Teste a distribuição automática e a manual nos centros (-10,-10), (10,-10), (10,10), (-10,10). Calcule, confira a lista e a prévia; aplique e abra o mapa. Compare a geometria com quatro pinos iguais. Ctrl+Z desfaz. Não é teste físico de resistência.

**Homologação parcial:** 51 novos casos (36 combinações de quantidade, altura, posicionamento e folga; 2 casos de dimensões automáticas; 1 conexão existente transladada; 11 rejeições; 1 persistência dos tipos individuais). Reaplicados os 528 anteriores: 579 aprovados, zero falhas na bateria executada. Ambiente JavaScript com assert equivalente ao Node; análise sintática do aplicativo e módulo visual. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Não testados: navegador real, eventos DOM, WebGL, fatiamento, impressão, montagem física, desempenho em malhas grandes e instaladores multiplataforma. A distribuição compilada anterior permanece sem este incremento.

Pendências: faces arbitrárias, compatibilidade com seções complexas, conexão de grupos existentes, trajetórias, calibração, tradução integral, testes de interface e distribuição compilada. Não é homologação final.

---

## Editor visual e prévia de conectores — décima primeira etapa experimental (12/12/2026)

Em Preparar → Cortar + conectores ou Conectar duas peças existentes, a janela apresenta uma vista superior SVG do contorno real da seção, em proporções físicas X/Y, e uma prévia tridimensional das duas malhas calculadas. No modo Manual X/Y, escolha o ponto ativo, clique sobre a superfície ou arraste um dos centros numerados. As coordenadas são atualizadas em passos de 0,1 mm. Os campos numéricos continuam disponíveis. Os círculos são envoltórias indicativas, não a forma exata de todos os perfis. Verde representa o cálculo aprovado, âmbar representa uma edição ainda não validada. Alterações desabilitam Aplicar e invalidam a prévia anterior. Calcule novamente antes de confirmar.

A prévia usa as geometrias indexadas reais geradas pelo motor, macho em ciano e fêmea em verde, sem alterar os objetos da mesa. Permite orbitar, ampliar, enquadrar e alterar a separação visual. A separação é exclusivamente ilustrativa, não a trajetória física de inserção. O WebGL é opcional: se indisponível, mantém-se a auditoria e o editor 2D. O contorno vem da rotina de extração da seção, não da caixa externa do objeto. As limitações anteriores de convexidade, paredes, número de conectores e compatibilidade permanecem. Trilhos integrais não são arrastáveis.

**Exercício:** use o prisma 40 × 40 × 40 mm, corte a 20 mm, selecione circular e dois pinos, diâmetro 4 mm e profundidade 4 mm. Calcule automaticamente, altere para Manual e copie os centros automáticos; arraste um ponto, recalcule e examine a prévia com diferentes ângulos e separações. Aproxime os pontos até obter rejeição e confira que Aplicar permanece desabilitado. Não é ensaio físico.

**Homologação parcial:** 30 novos casos de projeção proporcional, ida/volta XY, contorno real recortado, face transladada, seleção, arredondamento, transformação SVG simulada e rejeições. Reaplicados 498 anteriores: 528 aprovados, zero falhas na bateria executada. Ambiente JavaScript com assert equivalente ao Node; análise sintática do app e módulo visual. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connector-preview.test.mjs`. Eventos de navegador, renderização WebGL, fluidez de arraste, captura de tela real, impressão, tradução integral e instaladores não foram homologados nesta rodada. Não se apresenta prévia sintética como captura real.

Pendências: interação validada em navegador, perfis mistos, faces arbitrárias, grupos existentes, calibração, trajetórias, internacionalização e distribuição compilada.

---

## Posicionamento manual de conectores — décima etapa experimental (12/12/2026)

Em Preparar → Cortar + conectores ou Conectar duas peças existentes, selecione Posicionamento → Manual X/Y. Informe um deslocamento em milímetros por conector, relativo ao centro da caixa delimitadora da face de corte, nos eixos da bancada. O resultado informa os centros calculados. Para começar com uma distribuição existente, calcule no modo Automático, mude para Manual e clique Usar posições automáticas como ponto de partida; os valores são copiados com arredondamento de 0,1 mm e precisam de nova validação.

O posicionamento manual funciona com um conector dos nove perfis localizados; os dois trilhos de seção inteira não aceitam deslocamento. Para pinos circular, quadrado, hexagonal e cônico, são possíveis 1, 2 ou 4 pontos. O motor preserva as coordenadas pedidas ou rejeita o cálculo sem substituí-las silenciosamente. Para vários pontos, avalia as 16 orientações de partição existentes e as atribuições de pontos às regiões distintas, escolhendo a maior margem mínima. A divisão conservadora pode rejeitar posições geometricamente possíveis em um algoritmo mais geral. A primeira bateria exploratória mostrou oito rejeições em 36 combinações com raio 3 mm; reduzindo para raio 2 mm, as 36 passaram. Isso é uma limitação de cobertura da partição, não demonstração de que o raio maior seja fisicamente impossível. Não foram relaxadas as paredes de segurança.

**Exercício:** prisma 40 × 40 × 40 mm; corte a 20 mm; circular; quatro pinos, diâmetro 4 mm, profundidade 4 mm, folga 0,25 mm e parede 1,6 mm. Defina (-10,-10), (10,-10), (10,10), (-10,10). Calcule, verifique os centros, aplique e examine o mapa. Tente aproximar dois pontos e verifique a rejeição. Ctrl+Z desfaz. O exemplo não comprova resistência ou impressão física.

**Homologação parcial:** 53 novos testes (36 combinações de pontos, perfis e alturas; 5 perfis individuais adicionais; 1 par existente transladado; 10 rejeições; 1 reutilização dos centros automáticos). Reaplicados os 445 anteriores: 498 aprovados, zero falhas na bateria final registrada. Ambiente JavaScript com assert equivalente ao Node; recorte real com tampas antigas omitidas no teste; análise sintática do app. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`. Não testados: interface em navegador, WebGL, impressão, instaladores ou traduções completas. As oito rejeições exploratórias acima não foram escondidas nem contabilizadas como aprovações da bateria final.

Pendências: posicionamento gráfico por clique/arraste, prévia tridimensional, mistura de perfis, reconhecimento de faces arbitrárias, conexão de grupos existentes, calibração e trajetória de montagem, internacionalização e distribuição compilada. Não é homologação final.

---

## Conectar peças existentes — nona etapa experimental (12/12/2026)

Na bancada Preparar, o novo botão **Conectar duas peças existentes** abre a seleção de A (macho) e B (fêmea). Oriente antes as peças para que a face superior de A e a inferior de B sejam as superfícies de encontro horizontais. Escolha duas peças independentes, de escala 100%, sem cópias ou vínculos prévios. Clique Configurar encaixes, selecione um dos onze perfis anteriores, escolha dimensões e calcule. Para pinos circular, quadrado, hexagonal e cônico, pode selecionar 1, 2 ou 4 unidades. Aplicar nas duas peças modifica as malhas existentes sem alterar seus identificadores, nomes ou transformações na mesa. Abra Mapa de montagem para visualizar o alinhamento de referência; Ctrl+Z desfaz.

O motor verifica as malhas fechadas, a orientação e área de cada tampa extrema e o contorno convexo. Alinha a face inferior de B à superior de A por translação calculada a partir da caixa da borda, exige perímetros coincidentes inclusive subdivisão, e reutiliza o gerador de conectores. A aplicação transforma as novas geometrias para as coordenadas locais de cada objeto, cria uma montagem com matrizes de referência e vínculos próprios e guarda o estado de undo antes de alterar ambas as peças. Rejeita geometrias abertas, faces inclinadas, diferentes, invertidas ou com furos. Não procura automaticamente pares de faces arbitrárias nem modifica ou une grupos de montagem preexistentes. Não detecta rotação ótima ou diferenças de tesselação. A trajetória física de inserção ainda precisa ser verificada.

**Exercício:** importe ou crie dois prismas retangulares sólidos congruentes na seção, com espessura suficiente, oriente-os horizontalmente e deixe-os separados na mesa. Escolha A e B; pino circular, diâmetro automático, profundidade compatível, folga 0,25 mm; calcule e aplique. Verifique que o mapa mostra o encaixe na posição de referência, sem mover as peças na bancada. Compare com o fluxo Cortar + conectores. Não é ensaio de impressão.

**Homologação parcial:** 48 novos casos (33 combinações de onze perfis e três translações, 8 combinações de múltiplos pinos, 7 rejeições), mais 397 casos anteriores reaplicados: 445 aprovados, zero falhas no conjunto executado. Ambiente JavaScript com assert equivalente ao Node; análise sintática do app; sem navegador WebGL, Three.js em execução, persistência HTTP real, fatiamento, impressão física ou instalação multiplataforma. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`. Os testes de translação não certificam a integração gráfica ou o funcionamento de undo na interface. Os instaladores anteriores não foram recompilados.

Pendências: faces arbitrárias, malhas côncavas e diferenças de tesselação, conexão a grupos existentes, posicionamento manual, mistura de perfis, prévia antes de aplicar, trajetória, calibração, tradução integral e distribuição compilada. Não é entrega final homologada.

---

## Múltiplos conectores por face — oitava etapa experimental (12/12/2026)

Em Preparar → Cortar + conectores, a opção **Quantidade por face** permite escolher 1, 2 ou 4 pinos circulares, quadrados, hexagonais ou cônicos. Selecione o perfil, quantidade e dimensões; Calcular e verificar apresenta o número de conectores e as dimensões propostas. Aplicar gera duas peças únicas, com todos os machos na metade inferior e todas as cavidades correspondentes na superior. Cada par possui identificação individual no mapa de montagem, com âncora e zona de proteção próprias. Desfazer/refazer e checkpoints utilizam os metadados existentes. Os outros sete modelos permanecem disponíveis individualmente; múltiplos encaixes com rotação ou trilho são rejeitados porque podem exigir trajetórias incompatíveis.

O motor preserva a superfície lateral original e particiona apenas a tampa de corte convexa em regiões convexas, utilizando vértices existentes da borda e, para quatro regiões, um centro interno. Avalia 16 orientações candidatas, selecionando a maior margem mínima entre as regiões válidas. Propõe centros e dimensões comuns, verifica a distância às bordas e às divisões internas e usa as verificações anteriores de espessura. A união das superfícies é auditada integralmente, incluindo as costuras internas. Não cria cilindros sobrepostos como objetos separados, não modifica o contorno original e rejeita dimensões inviáveis. A estratégia é conservadora, não garante encontrar a melhor distribuição possível. A distribuição depende da discretização da borda. Ainda não existe posicionamento manual, quantidade arbitrária, mistura de perfis na mesma face, suporte a seções côncavas ou verificação física de inserção simultânea.

**Exercício:** prisma sólido 40 × 40 × 40 mm, corte a 20 mm, pino circular, 2 ou 4 conectores, diâmetro e profundidade automáticos, folga 0,25 mm e parede 1,6 mm. Calcule, aplique, examine as duas peças e compare o mapa de montagem com um corte de conector único. Aumente a largura até obter uma rejeição e use Ctrl+Z para desfazer. O exercício não comprova resistência nem tolerância física.

**Relatório de homologação parcial:** 93 novos casos (72 combinações de perfil, quantidade, altura e folga; 8 subdivisões; 10 rejeições; 1 equivalência do conector único; 2 vínculos múltiplos). Reaplicados os 304 testes anteriores: **397 aprovados, zero falhas no conjunto executado**. Ambiente JavaScript com assert equivalente ao Node; recorte real com tampas antigas omitidas no teste; análise sintática da aplicação. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`. Não testados: navegador WebGL, indexação Three.js em execução, fatiamento, persistência HTTP real nesta rodada, impressão, resistência, instaladores e plataformas. Não é homologação final.

Pendências: conectores sobre peças previamente cortadas, posicionamento manual, prévia 3D antes de aplicar, combinações de perfis, malhas complexas, calibração física, trajetórias, internacionalização integral e distribuição compilada.

---

## Trava anular unidirecional — sétima etapa experimental

O catálogo passa de dez para onze modelos. Em Preparar → Cortar + conectores, selecione **Trava unidirecional — montagem sem rampa de retorno**, ajuste diâmetro máximo, profundidade, folga, parede e interferência radial, calcule e aplique. O macho possui ponta cônica de entrada e ombro perpendicular de retenção; a fêmea possui lábio e cavidade correspondentes, sem rampa de saída. A intenção é uma união que não seja desmontada durante o uso normal. Não constitui garantia de irreversibilidade: a inserção depende da deformação elástica, e a retirada pode deformar ou quebrar a peça. Não utilizar em união crítica sem ensaio específico.

A geometria tem ombro real de 90°, com anéis de raios distintos à mesma altura, unidos por faces planas; a cavidade inicia atrás do lábio e termina com folga axial. Verificações incluem profundidade mínima de 6 mm, pescoço mínimo de 1,8 mm de raio, interferência de 0,05–0,5 mm, espessura do lábio e expansão radial nominal de até 3% (triagem geométrica, não limite de deformação de material). A auditoria de malha, o mapa de montagem e a proteção contra cortes permanecem ativos. Não há simulação mecânica, previsão de força, ou comprovação de travamento permanente.

**Exercício:** prisma sólido 40 × 40 × 40 mm, corte a 20 mm, diâmetro 16 mm, profundidade 7 mm, folga 0,25 mm, parede 1,6 mm e interferência 0,1 mm. Compare a face do ombro com os modelos removível e reforçado; observe as diferenças nas rampas. Use amostra descartável para eventual teste físico; não force a montagem de material rígido e não reutilize peças danificadas.

**Homologação parcial:** 39 novos casos (27 combinações de altura, folga e interferência; 10 rejeições; 1 verificação da geometria do ombro e lábio; 1 persistência). Os 265 anteriores foram reaplicados: 304 aprovados, zero falhas no conjunto executado. Ambiente JavaScript com assert equivalente ao Node; recorte real com tampas antigas omitidas no teste; sintaxe do app conferida. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`. Não testados: inserção e retirada física, forças, fadiga, impressão, WebGL real, instaladores e plataformas. Os pacotes anteriores não foram recompilados. Não equivale à homologação final.

Pendências: múltiplos conectores por face, edição de peças previamente cortadas, ampliação de seções aceitas, calibração, simulação de trajetórias, testes físicos e empacotamento.

---

## Baioneta de quarto de volta — sexta etapa experimental

O catálogo passa de nove para dez modelos. Em Preparar → Cortar + conectores, selecione **Baioneta — inserção + 90°**, ajuste diâmetro máximo, profundidade, folga e parede, calcule e aplique. O macho possui duas linguetas opostas; a fêmea possui dois canais de entrada deslocados em 90° em relação à orientação original e uma câmara anular interna. Para montar, alinhe os canais, insira axialmente e gire um quarto de volta até a orientação de referência. Para separar, retorne à orientação de entrada. Não há batente angular, detente ou trava antirretorno: a retenção é axial e geométrica, não um travamento permanente.

O motor verifica a profundidade mínima de 6 mm, garganta, espessura do lábio, folga radial, parede externa e região de proteção da conexão. Usa 64 amostras angulares, perfis com transições progressivas e auditoria de arestas orientadas e volume. Os canais e a câmara são geometria real, não somente rótulos. A seção ainda deve ser convexa e a envoltória precisa caber na peça. O grafo conserva o tipo e a região de proteção no checkpoint.

**Exercício:** prisma sólido 40 × 40 × 40 mm, corte a 20 mm, diâmetro 16 mm, profundidade 8 mm, folga 0,25 mm, parede 1,6 mm. Compare o macho e a fêmea com um pino circular. Observe os canais da fêmea e explique por que a orientação de inserção é diferente da montagem final. Não force a montagem; verifique o espaço para girar a peça inteira e faça uma amostra física. A cavidade pode precisar de suporte interno difícil de remover.

**Homologação parcial:** 37 novos casos (27 combinações de altura, profundidade e folga; 8 rejeições; 1 inspeção das coordenadas das linguetas, canais e câmara em 64 direções; 1 persistência). Os 228 anteriores foram reaplicados: 265 aprovados, nenhuma falha no conjunto executado. Ambiente JavaScript com funções assert equivalentes ao Node; recorte real com tampas antigas omitidas no teste; sintaxe do app conferida. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`. Não testados: renderização WebGL, colisão contínua entre sólidos, resistência, impressão física, instalação e compilação de pacotes. Não há garantia de inserção física ou de retenção contra torque acidental. A distribuição compilada anterior não contém este incremento.

Pendências: trava permanente, batentes de baioneta, múltiplos conectores, edição posterior de faces, calibração e compatibilidade ampliada. O protocolo universal exige homologação das plataformas e evidências reais antes da entrega final.

---

## Rosca helicoidal — quinta etapa experimental (12/12/2026)

A biblioteca passa de oito para nove perfis com **Rosca helicoidal — giro**. Na bancada, selecione uma peça com seção de corte convexa, mantenha ambas as metades e abra Cortar + conectores. Selecione Rosca helicoidal, defina diâmetro, profundidade, folga, parede mínima e passo (0 = proposta automática; manual de 1,5 a 6 mm). Calcule e verifique; aplique somente após a auditoria. A montagem de referência fica no mapa; o usuário deve verificar se há espaço para girar toda a peça e imprimir amostras antes do modelo definitivo.

Implementação: hélice direita de uma entrada, perfil radial triangular não padronizado, 64 amostras angulares e pelo menos 32 subdivisões axiais por volta. A cavidade acompanha a fase helicoidal e recebe margem radial para folga e discretização; o início de inserção do macho tem alívio progressivo. Profundidade mínima de 1,5 passos geométricos (a ponta aliviada reduz o comprimento efetivamente engatado). A auditoria verifica a geometria de cada sólido e o volume, e rejeita dimensões incompatíveis, parede insuficiente e excesso de tesselação. O mapa preserva o tipo de conector e a região de proteção. Não há padrão ISO, certificação mecânica, simulação contínua de inserção ou garantia de intercambialidade. O passo e a folga são parâmetros de projeto, não medidas homologadas.

**Modo aula — exercício:** use um prisma sólido com seção 40 × 40 mm e altura 40 mm. Escolha corte a 20 mm, diâmetro 16 mm, profundidade 7 mm, passo 3 mm e folga 0,25 mm; calcule, aplique, observe o macho e a fêmea e abra o mapa. Compare com um pino circular e explique por que a geometria helicoidal exige avanço axial combinado com giro. Ctrl+Z desfaz o corte. O exemplo é geométrico, não recomendação de resistência nem prova de impressão. Revise orientação, suportes e compatibilidade do filamento.

**Relatório:** 38 verificações novas (27 combinações de corte, passo e folga; 8 rejeições; 1 passo automático; 1 mudança de fase helicoidal; 1 persistência). 190 verificações anteriores reaplicadas; total 228 aprovadas, zero falhas no conjunto executado. Ambiente JavaScript com assert equivalente ao Node, recorte real com tampas omitidas no teste; análise sintática de app.js. Não testado: WebGL em navegador real, inserção física, fatiador real, instaladores Windows/Linux/macOS, desempenho em malhas grandes. Reproduzir com `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`. A avaliação não equivale a homologação geral.

Pendências desta etapa: baioneta, clique irreversível, múltiplos conectores, edição de faces já cortadas, trilhos em malhas arbitrárias, ensaio de montagem e distribuição recompilada. Os instaladores anteriores continuam identificados como anteriores no portal.

---

## Trilhos laterais — quarta etapa experimental (11/12/2026)

A biblioteca passa de seis para oito perfis: **Cauda de andorinha — trilho lateral** e **Trilho em T — deslizante**, além dos seis anteriores. Na bancada: adicione um cubo ou importe um prisma retangular sólido → selecione Cortar → mantenha as duas partes → Cortar + conectores → selecione o perfil → eixo X ou Y → largura máxima (0 = proposta automática), profundidade, folga e parede → Calcular e verificar → Aplicar. A cavidade é aberta nas duas extremidades, com seção transversal constante; o macho entra lateralmente sem deformação intencional. A garganta é mais estreita que a cabeça, dificultando a separação normal ao plano; não há batente longitudinal. Verifique espaço de montagem e faça amostras físicas de tolerância.

Implementação: o motor só recria prismas retangulares comprovados por orientação de faces, área por face, contorno retangular, incidência de arestas e volume. Rejeita geometria inclinada, incompleta ou com detalhes incompatíveis em vez de substituí-la pela caixa envolvente. O perfil em T usa ombro com folga horizontal e vertical; o de andorinha usa folga normal na rampa. As duas geometrias são extrudadas ao longo do eixo escolhido, trianguladas e auditadas por volume e arestas. A proteção esférica do grafo foi ampliada para abranger o comprimento inteiro do trilho. A direção da vista explodida permanece ilustrativa, não uma simulação da trajetória de inserção.

**Relatório desta etapa:** 56 novos casos (36 combinações de tipo, eixo, altura e folga; 18 casos de rejeição, subdivisão e prisma não quadrado; 2 de persistência). 134 casos anteriores reaplicados. Total: 190 aprovados, zero falhas na execução do conjunto registrado. Ambiente: JavaScript com assert equivalente e rotina de recorte real com tampa antiga omitida no teste; análise sintática de app.js. Não testado: interface WebGL, fatiamento real, interferência física, resistência, instalação Windows/Linux/macOS. Não representa homologação geral do Mesa 3D. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`.

Pendências: trilhos em malhas arbitrárias, batente axial, roscas, clique irreversível, múltiplos conectores, edição de faces já cortadas, calibração física e reconstrução dos instaladores. A documentação e o portal identificam os incrementos como código-fonte experimental, não como nova distribuição compilada.

---

## Conectores de clique anular — terceira etapa experimental (11/12/2026)

A biblioteca passa de quatro para seis perfis: além dos pinos anteriores, **Clique anular — removível** e **Clique anular — retenção reforçada**. Em Preparar → Cortar + conectores, escolha um dos perfis e configure interferência radial (0,05–0,5 mm), folga, diâmetro circunscrito e profundidade. O motor cria uma saliência anular com rampa de entrada no macho e uma garganta com cavidade anular correspondente na fêmea. O perfil reforçado tem ombro de saída mais íngreme; não é uma trava irreversível certificada. A retenção real depende de material, orientação, paredes, tolerância e deformação elástica. Não force peças rígidas. Faça amostras e ensaios não estruturais antes de usar.

Validação geométrica: profundidade mínima de 5 mm, raio mínimo do pescoço de 1,5 mm, expansão radial nominal limitada a 3% por triagem experimental (não limite admissível do material), folga em todos os pontos de mudança do perfil assentado, paredes e espessura pelo guardião anterior, arestas orientadas e volume positivo. A inserção tem interferência intencional; a montagem assentada tem folga. Não há FEA, previsão de força, deformação, fadiga, teste físico nem garantia de abertura ou permanência. Os perfis são registrados no grafo e nos checkpoints. O encaixe lateral, múltiplos conectores, roscas e edição retroativa continuam pendentes.

Testes: 69 casos novos (54 combinações de perfil/corte/folga/interferência, 12 rejeições, 1 comparação de ombro, 2 persistências), mais 65 anteriores: 134 verificações aprovadas em JavaScript com assert equivalente; sintaxe do app conferida. Não houve execução de navegador, teste real do fatiador ou impressão física. Reproduzir: `node --test PROGRAMA/web/connectors-core.test.mjs PROGRAMA/web/assembly-core.test.mjs`. Instaladores antigos não foram recompilados.

Referências técnicas: https://formlabs.com/blog/designing-3d-printed-snap-fit-enclosures/ ; https://www.hubs.com/knowledge-base/how-design-snap-fit-joints-3d-printing/ . A geometria foi implementada no projeto; não se declara que os parâmetros satisfaçam limites de materiais desses guias.

---

## Montagem 3D — segunda etapa (11/12/2026)

**Acesso:** Preparar → Cortar + conectores → botão Mapa de montagem na barra lateral. O painel apresenta as peças e pares macho/fêmea, com identificadores estáveis, sinalização de par ausente, vista tridimensional colorida, rotação/zoom, controle de vista explodida e exportação de mapa JSON. A visualização usa matrizes de referência calculadas no corte, independente das posições na mesa para imprimir; não altera a malha ou o fatiamento. O JSON é um relatório de montagem, não um modelo 3D importável.

Em cortes sucessivos sobre partes já vinculadas, o programa transfere os vínculos anteriores para a metade correspondente e recusa planos dentro de uma região esférica conservadora de proteção. As duas partes devem ser mantidas e a escala da parte deve estar em 100% para novo corte. As matrizes e vínculos são preservados em desfazer/refazer, recuperação manual e autosave (o servidor existente conserva os objetos da sessão). Sessões antigas sem metadados continuam legíveis; não é possível reconstruir automaticamente vínculos de cortes anteriores à atualização. Cópias ou mudanças de escala são sinalizadas no mapa; reparos e divisão por componentes de peças vinculadas foram bloqueados para evitar perda de conectores. Excluir uma peça sinaliza os pares remanescentes incompletos.

Limites: é um mapa dos pares gerados com a ferramenta, não um grafo de contatos arbitrários. Cortes simples não adicionam vínculos novos. Identificadores automáticos Pn e Jn; renomear objetos não altera os vínculos. Não há simulação física de montagem, verificação de interferência durante inserção, edição retroativa das faces, clique removível/permanente, encaixe lateral ou calibração física. Os quatro perfis geométricos anteriores permanecem. Instaladores ainda não atualizados.

Verificações executadas: 25 casos da lógica de metadados, pares completos/incompletos, cadeia com três partes, limites de proteção e persistência por serialização; 40 casos de regressão do motor anterior. Sintaxe da aplicação verificada. Testes executados em JavaScript com funções de assert equivalentes, sem renderização WebGL nem servidor HTTP em execução nesta rodada. Reproduzir em Node: `node --test PROGRAMA/web/assembly-core.test.mjs PROGRAMA/web/connectors-core.test.mjs`. O teste de checkpoint verifica serialização, não o servidor real.

---

## Incremento experimental — conectores de montagem (11/12/2026)

**Acesso:** Preparar → selecione o modelo → Cortar → conserve as duas partes → **Cortar + conectores**. Escolha pino circular, quadrado, hexagonal ou cônico guiado, ajuste diâmetro circunscrito/profundidade (0 = proposta automática), folga por face e parede mínima. Calcule e verifique. Só depois de passar na auditoria, aplique. O par é marcado Jn-A (macho inferior) e Jn-B (fêmea superior). Ctrl+Z desfaz o corte e retorna ao original. O corte comum permanece disponível.

O motor recria as tampas no plano XY com triangulação de anel, acrescenta o pino ao sólido inferior e cria a cavidade no superior. Não são meros objetos sobrepostos: as faces fazem parte das malhas enviadas ao fatiador existente. A auditoria verifica arestas incidentes, orientação, volume positivo, seção convexa e margem conservadora contra faces próximas; não é uma certificação de ausência de toda autointerseção nem resistência mecânica. A folga inicial de 0,25 mm por face é ajustável, não uma garantia dimensional. Ajuste orientação, suportes e parâmetros; faça uma amostra com o material e máquina antes de imprimir objetos completos.

Limites desta entrega: um conector centrado por corte horizontal; seção simples convexa sem furos, até 200 mil faces por metade e 4096 vértices de contorno; cortes sucessivos são manuais; não existe ainda grafo persistente de montagem, edição posterior de faces já separadas, clique removível/permanente, encaixe deslizante lateral, múltiplos conectores por face, nem simulação de flexão. Não utilizar como união estrutural ou de segurança sem ensaio físico. O motor do fatiador e as restrições de exportação experimental anteriores não foram alterados.

Validação: 24 combinações de perfis/folga/subdivisão, 12 cortes de prismas com a rotina real de recorte (tampas antigas omitidas no teste) e 4 rejeições; executados no ambiente JavaScript desta revisão. Regressão reproduzível: `node --test PROGRAMA/web/connectors-core.test.mjs`. A interface foi verificada por análise sintática; não foi aberta em navegador nem homologada em impressora. Os binários e instaladores publicados anteriormente não foram recompilados.

---

## Alterações da 3.2C.2

A janela WebView2 é a tentativa padrão no Windows. Se falhar, o programa pergunta antes de iniciar Edge em modo aplicativo, com perfil exclusivo, extensões e sincronização desativadas. O atalho navegador é uma escolha explícita. Nenhuma extensão pessoal é removida. A trava Windows evita duas instâncias do host nativo iniciadas pelo mesmo usuário; o Edge alternativo tem gerenciamento próprio. Para diagnóstico, consulte `%LOCALAPPDATA%/Mesa3D/mesa3d-desktop.log` e `mesa3d-inicializacao.log`. Não se confirmou a origem exata da página AdBlock observada.

Barras: novos atalhos de duplicação, primitivas, ciclo de seleção, padrões; alinhamento, assentamento, reset, rotação de 90° nos três eixos, ajuste de tamanho à mesa e deslocamento de 1 mm; câmera à direita com sete vistas, enquadrar, zoom, grade, arame, painel e tela cheia. Mantidos os comandos anteriores. Cabeçalho em fluxo normal e barras roláveis; aviso de inicialização gráfica em vez de tela vazia silenciosa. Cores azul/ciano e verde neon.

Instalação: EXE da raiz e BATs instalam; o atalho instalado inicia. Feche o servidor com segurança antes de atualizar, sem interromper impressão ativa. WebView2 e dependências opcionais podem precisar de internet. A instalação Windows/macOS e a renderização visual não estão homologadas.

## Referências desta correção
- https://learn.microsoft.com/en-us/microsoft-edge/webview2/reference/winrt/microsoft_web_webview2_core/corewebview2environmentoptions
- https://pywebview.flowrl.com/api/


---

## Histórico: 2.1

# Mesa 3D 2.1 — continuidade (09/12/2026)
Base: aplicação 2.0 recebida; manual de Engenharia e Continuidade, itens 22 e 22B. O ESTADO.md de 07/12 prevalece sobre o histórico de fusão com SCAN3D.

## Executar
Windows: instalar Python 3, abrir INICIAR_IMPRESSORA_3D.bat. Linux/macOS: `./iniciar.sh` e abrir http://127.0.0.1:8862/. Sem acesso remoto; USB nativo somente Windows. O servidor fica limitado ao loopback. Para encerrar, feche o terminal do servidor.

## Dependências
O fatiador real continua externo, não estava no RAR. Defina IMP3D_SCAN3D para a pasta PROGRAMA do SCAN3D antes de iniciar. Instale as dependências do SCAN3D conforme seu manual. IMP3D_PERFIS aponta para o bundle de perfis original; o fallback local foi derivado do INI plano existente no pacote e deve ser conferido antes de imprimir. IMP3D_PRUSA aponta para o executável CLI do PrusaSlicer instalado separadamente. IMP3D_AUTO_SONDA=1 reativa sondagem automática de portas; desligada por padrão para evitar sondar dispositivos desconhecidos. Não houve teste físico. Não use G-code sem verificar dimensões, temperaturas, limites e calibração.

## Alterações
Painel recolhível, CSS adaptável, barras horizontais roláveis, diagnóstico do motor, inicialização sem caminho pessoal de Python, perfis locais, 13 peças STL de fallback, inicialização em sistemas não Windows sem USB físico. Preservados código original, telas históricas, amostras e bibliotecas web. Não incluídos os 42.594 itens de MATERIAL_BASE (acervo de referência); conserve o RAR original. Ícones de origem PrusaSlicer permanecem como no original, com aviso de origem; revisar licença antes de redistribuir.

## Pendências
Motor externo, comparação CLI e GEP não validados; não há instaladores nativos, PIN/QR, acesso remoto, esteira funcional, ensaio físico de resistência, fotogrametria autônoma nem teste visual em aparelho real. Não se declara compatibilidade universal de impressoras. Os recursos originais de retomada e calibração exigem revisão e validação física antes de uso.


---

## Histórico: 2.2

# Mesa 3D 2.2 — expansão experimental
Abra a aplicação normalmente e clique em Central universal.
23 referências pesquisadas, cadastro local multimarcas, backup/restauração JSON de perfis, checklist de instalação, cálculo de rotação e projeções de esteira, mapa manual 3×3.
Não implementa conectores físicos novos, instalação automática, backup de firmware, fatiamento especial ou rastreio automático. Não envia G-code. Catálogo não significa licença validada ou código incorporado. Perfis ficam no navegador; exporte antes de limpar dados. Mantém dependência anterior do fatiador SCAN3D.


---

## Histórico: 2.3

# Mesa 3D 2.3 — 09/12/2026
Continuação da 2.2. Abra INICIAR_IMPRESSORA_3D.bat, Central universal, Diagnóstico de rede. Informe protocolo, IP privado literal e porta; opcionalmente chave API com permissão de leitura. Não exponha a aplicação na Internet. HTTP não cifra a chave. HTTPS exige certificado confiável. Não há descoberta automática ou gravação de chaves.
- OctoPrint: GET /api/version, /api/printer, /api/job.
- Moonraker: GET /printer/info, /printer/objects/query com temperaturas, estado, progresso e bed_mesh. A malha é exibida como JSON, não aplicada.
- Exportador CSV helicoidal: raio efetivo, passo, voltas, velocidade; amostragem de 5 graus ou menor. Coordenadas virtuais, não comandos físicos.
- Testes: python -m unittest test_frota_api -v (4 testes com mocks); node --check dos novos JS; py_compile. Sem teste de hardware ou renderização visual real.
- Backup de perfis da 2.2 mantido; firmware e rollback reais pendentes. Outros adaptadores, fatiamento especial e SCAN3D independente pendentes. Nenhum flash ou movimento novo.
Referências: https://docs.octoprint.org/en/main/api/index.html ; https://moonraker.readthedocs.io/en/stable/external_api/printer/ ; https://moonraker.readthedocs.io/en/stable/external_api/introduction/


---

## Histórico: 2.4

# Mesa 3D v2.4
Painel de frota com consulta manual individual ou em lotes de quatro, histórico temporário e credenciais apenas na sessão da página. Recarregue perfis após cadastrar máquinas. Diagnóstico assistido por IP informado, sem varredura automática. Novas rotas GET: PrusaLink (API key; Digest não implementado), Duet DSF /machine/status (sem login específico), Repetier listPrinter/stateList (compatibilidade de slug/versão a validar). Não há movimentação nem flashing. Telemetria em JSON bruto, não normalizada. Testes mockados, sem hardware. Referências: https://github.com/prusa3d/Prusa-Link-Web/blob/master/spec/openapi.yaml ; https://docs.duet3d.com/User_manual/Reference/Developers ; https://www.repetier-server.com/manuals/programming/API/index.html . Limitações anteriores preservadas.


---

## Histórico: 2.5

# Mesa 3D 2.5
Central universal > Instalação e recuperação. Crie snapshots de perfis e arquivos selecionados (máximo 1 MiB por snapshot para arquivos). Compare, verifique SHA-256, exporte, importe e restaure perfis. Antes de restaurar, o perfil atual é arquivado. Não grava firmware, EEPROM nem drivers. Hash verifica integridade, não autoria. Armazenamento local do navegador pode ser apagado; exporte cópias. Não arquive credenciais. Requer localhost ou HTTPS para Web Crypto. Instalação física continua dependente dos procedimentos do fabricante. Testes: sintaxe JS, compilação Python e testes preexistentes da frota; interface não testada em navegador real.


---

## Histórico: 2.6

# Mesa 3D v2.6 — bancada
Base: v2.5. Central universal > Rastreio avançado da bancada. Consulta explícita, somente leitura, da malha Moonraker ativa (pontos medidos ou interpolados), importação CSV numérico, edição manual, mapa de calor e superfície em perspectiva, amplitude, RMS em torno da média, ajuste de plano e amplitude residual. Exportação JSON. Exemplo inicial simulado. Dimensões são da área medida, não necessariamente da mesa. Tolerância escolhida pelo usuário, não certificação de segurança. Exagero vertical visual não representa escala física; nenhuma compensação aplicada. Não controla BLTouch, Eddy, câmeras ou motores; não há teste físico nem teste visual em navegador. Referências: https://www.klipper3d.org/Status_Reference.html#bed_mesh e https://moonraker.readthedocs.io/en/latest/printer_objects/ . Testes: 8 verificações matemáticas/importação e 4 testes de adaptadores com mocks.


---

## Histórico: 2.7

# Mesa 3D v2.7 — Fatiamento radial paramétrico
Na Central universal, abra Fatiamento radial paramétrico. Informe diâmetro do mandril, comprimento axial, espessura radial, camada, largura, filamento, velocidade e limites de RPM e fluxo. Escolha hélice ou anéis, calcule e exporte CSV.
Motor: N=ceil(H/h); espessura final ajustada; raio central de cada camada; passo axial=L/ceil(L/w). Comprimento de volta helicoidal=sqrt((2*pi*r)^2+passo^2); anel=2*pi*r. Volume aproximado=distância*passo*espessura; filamento=volume/área do filamento. Velocidade limitada por RPM e fluxo. Modelo retangular ideal, sem compensação de sobreposição ou calibração. Tempo exclui reposicionamentos, aquecimento e aceleração. CSV marca reposicionamentos obrigatórios; não é G-code. Não há importação de malha arbitrária, planejamento de colisão ou controle de hardware. Visualização esquemática, sem escala axial real.
Testes: 12 verificações radiais, 8 de bancada e 4 de frota; sintaxe JS validada. Sem teste em navegador ou máquina física.


---

## Histórico: 2.8

# Mesa 3D 2.8 — esteira inclinada
Central universal > Fatiamento inclinado paramétrico. Calcula interseções de planos oblíquos com prisma retangular e linhas raster X, com repetição longitudinal e intervalo. Transformação ortonormal q=y sin(a)+z cos(a), t=y cos(a)-z sin(a). O ângulo descreve a normal do plano, não necessariamente o ângulo mecânico da máquina. CSV com posição virtual, extrusão acumulada estimada e marcações de reposicionamento. Limites de fluxo e orçamento conservador de 200 mil trajetórias. O tempo exclui deslocamentos sem deposição. Não importa STL, não produz G-code, não calcula aderência, suportes, perímetros, aceleração ou colisões. Não comanda hardware. Testes: 11 verificações novas, 12 radiais, 8 bancada e 4 API; sintaxe JS. Sem teste em navegador ou impressora física.


---

## Histórico: 2.9-alpha

# Mesa 3D 2.9-alpha — primeira leva
Extraia o ZIP inteiro em uma pasta gravável. Execute Mesa3D.exe (Windows x64). Requer Python 3 instalado e navegador padrão. O EXE inicia o servidor local oculto e abre o navegador; não é instalador nem janela desktop nativa. O ícone está incorporado no EXE e nas páginas, mas a barra de tarefas do navegador usa o ícone do próprio navegador. O EXE não está assinado; foi compilado em Linux, não executado em Windows. Logs em mesa3d-servidor.log. A porta local é 8862; o servidor continua em execução após fechar o navegador. Os BATs originais permanecem como alternativa.

## Alterações
- Ícone próprio SVG/PNG/ICO, substituindo a marca PrusaSlicer no cabeçalho e favicon. Paleta azul/ciano/verde neon nas telas principais, central e manual. Cores funcionais de advertência preservadas.
- Laboratório experimental acessível na Central universal: entrada JSON de trajetória XYZ, limites e obstáculos AABB, margem conservadora, interseção contínua segmento/caixa e projeção isométrica com destaque de segmentos; relatório limitado a 1000 ocorrências detalhadas, total integral. Não envia comandos físicos. Não representa a geometria completa da extrusora.
- Versão de API atualizada para 2.9-alpha. Código anterior preservado.

## Testes efetivamente realizados
35 verificações anteriores aprovadas (8 bancada, 11 esteira, 12 radial, 4 frota); 8 novas verificações de colisão aprovadas; 6 consultas HTTP locais bem-sucedidas (estado, home, central, SVG, dois JS). EXE compilado para PE32+ x64 e recursos de ícone inspecionados. Sem teste de execução Windows, renderização visual de navegador, impressora física ou instalador.

## Pendências
V2.9 ainda incompleta: OBB, esfera, cápsula, cilindro, cinemática multieixos, limites dinâmicos, gêmeo 3D completo e integração automática aos motores e perfis. V3.0 ainda pendente: instalador, runtime autônomo, janela nativa, PIN/QR, plataformas adicionais, dependências e fatiador SCAN3D (ausente neste ambiente), atualização do documento mestre (não fornecido). Pesquisa adicional e homologação física pendentes. Não usar o relatório de colisão como autorização física. 


---

## Histórico: 2.9-beta

# Mesa 3D 2.9-beta — Distribuição e volumes de colisão
A leva amplia a versão alpha sem substituir a arquitetura existente. A interface azul/ciano/verde neon e o ícone próprio foram preservados.

## Distribuição
- Index da raiz e adaptação desktop/celular. A bancada original funciona no modo demonstração com perfis estáticos; os comandos físicos são bloqueados.
- Seleção do sistema no botão de download. Web Serial getPorts consulta permissões existentes, não confirma uma impressora física nem envia comandos. Se não houver confirmação, recomenda versão local. Windows x64 disponível; Linux DEB genérico e macOS ZIP assistido.
- Instalador EXE autoextraível Windows x64: executável real com ícone; interface PowerShell/WinForms, pacote interno; consulta runtime privado, baixa instalador oficial do Python quando necessário, verifica Authenticode, faz teste de importação, instalação por usuário em `%LOCALAPPDATA%\Programs\Mesa3D`, atalhos desktop e menu iniciar, registro em Aplicativos Instalados, desinstalador. Dados ficam em `%LOCALAPPDATA%\Mesa3D`. Python e dados são preservados na desinstalação. CSS/JS e Three.js já são arquivos locais, sem instalação separada. Se servidor ativo, atualização é bloqueada.
- Linux: pacote DEB com dependências declaradas. macOS: .app com .command, requer Python 3.10+; não é instalador nativo assinado. USB físico não implementado fora do Windows.
- GitHub: README, workflow Pages, guia e referências históricas de telas. O e-mail não foi fornecido.

## Motor de colisões
AABB, OBB por inversão de rotação Euler em graus, esfera, cilindro de eixo arbitrário e cápsula por união de cilindro e esferas. Interseções contínuas dos segmentos; margem de segurança conservadora nas caixas e cilindros. Exemplo de objetos em JSON:
```json
[{"type":"obb","center":[100,100,20],"half":[15,10,20],"rotation":[0,0,45]}, {"type":"sphere","center":[100,100,20],"radius":15}, {"type":"cylinder","a":[0,0,0],"b":[100,0,0],"radius":10}, {"type":"capsule","a":[0,0,0],"b":[100,0,0],"radius":10}]
```
A prévia isométrica desenha caixas envolventes para formas não AABB, sem pretender ser o modelo visual exato. O ponto de colisão é calculado no segmento. Não há ainda validação do volume articulado inteiro, integração automática com fatiadores, OBB dinâmica, limites de aceleração/rotação, gêmeo digital 3D completo ou pós-processador multieixos.

## Limitações
O ambiente não executa Windows/macOS e não conseguiu baixar dependências pela rede nem renderizar Chromium por política administrativa. Os instaladores foram construídos, mas não foram executados em seus sistemas-alvo. Primeira instalação Windows requer internet para Python e pode depender da permissão de execução do sistema. Não há assinatura Authenticode própria; não há PKG assinado macOS. O SCAN3D externo e suas dependências científicas não estão no ZIP; fatiamento convencional ainda depende dele. PrusaSlicer é opcional externo. Não foi realizado teste físico. A janela e a barra de tarefas ainda são do navegador. A versão 2.9 final e 3.0 continuam pendentes.


---

## Histórico: 2.9

# Mesa 3D 2.9 — fechamento da leva, experimental
Autoria do projeto: Douglas. Identidade azul/ciano/verde neon preservada.

## Uso
Abra o programa e selecione Central universal → Gêmeo digital 3D. Importe G-code ou use o exemplo; no laboratório radial ou de esteira, calcule o plano e clique em Enviar ao gêmeo digital. Confirme origem, limites, obstáculos, margens e velocidades. O botão BLU-3 V2 aplica a caixa nominal 235×235×280 do perfil existente, não uma medição. Revalide após alterar parâmetros. Gire/zoome com mouse, use reprodução por segmentos, controle de taxa e exporte relatório JSON. O modo web é demonstrativo e não controla impressoras.

## Arquitetura
`twin-core.js`: adaptadores para G-code linear (G0/G1, G90/G91, G20/G21, G92, M82/M83), radial e esteira; integração com collision-core e bancada-core. O parser interrompe a confiança no estado após comandos não modelados (homing, macros, arcos etc.). Mantém coordenadas nominais e offsets G92. As lacunas de reposicionamento não são inventadas. A geometria radial representa a peça (não o movimento físico completo do cabeçote); a esteira usa transformação ortonormal de referência, não firmware específico. `twin-ui.js`: Three.js local, OrbitControls, volumes AABB/OBB/esfera/cilindro/cápsula, grade, linhas coloridas, cursor animado, mandril/esteira de referência, exportação. O cabeçote é aproximado por envelope conservador esférico, e a bancada pelo máximo de altura da matriz, não uma compensação. Limites de velocidade nominal, rotação e motores XYZ/CoreXY são verificações preliminares. Os perfis são editáveis no simulador; não alteram firmware. O relatório tem três estados, nenhum autoriza impressão real.

## Limitações
Sem simulação completa de aceleração, fluxo dinâmico, colisão entre peças móveis, auto-colisão, arcos/homing, cinemática 5/6 eixos ou gêmeo completo com todos componentes. Limites de Z individuais de firmware não são inferidos; velocidade é teto genérico. Os movimentos de reposicionamento dos motores especiais continuam não planejados. Não há intertravamento com a impressão física. A integração convencional ocorre por importação de G-code, não por aprovação automática do fatiador. SCAN3D continua externo. Não há homologação em hardware nem execução dos instaladores nos sistemas alvo. E-mail de contato não informado. Os instaladores continuam abrindo navegador, janela nativa fica para a v3.0.

Referências consultadas em 09/12/2026: https://www.klipper3d.org/Kinematics.html (CoreXY); https://marlinfw.org/docs/gcode/G000-G001.html e https://marlinfw.org/docs/gcode/G092.html (coordenadas e origem); https://marlinfw.org/docs/gcode/ (comandos). Implementação própria, sem incorporar código dessas referências. Three.js já fazia parte do projeto, licença em vendor/three/LICENSE.


---

## Histórico: 3.0A

# Mesa 3D v3.0A — autonomia inicial

- Fatiador geométrico Python local, sem bibliotecas externas: interseção plano-triângulo, fechamento por grafo de segmentos, contornos e raster alternado com regra par/ímpar. Somente prévia; não gera arquivo físico, não possui offset, suportes, paredes múltiplas, topo/base, retração ou validação mecânica. Os botões de exportar/imprimir ficam bloqueados e a API recusa o marcador experimental. O SCAN3D existente continua opcional no modo automático, quando disponível; foto 3D e comparação/inversão ainda externas.
- Central de motores: inventário e disponibilidade, registro declarativo de plugins (não execução), conferência manual SHA-256 de pacote e encerramento autorizado para atualizar.
- Sessões: salva geometria e transformações explicitamente em DADOS/gerencia/session.json, mantém uma anterior, substituição atômica, limite 24 MiB. Não é retomada de impressão física; não restaura perfil, câmera ou fila. Sem autosave nesta entrega.
- Windows: inicializador EXE abre Edge em modo aplicativo com perfil separado quando instalado, caso contrário navegador padrão. Ainda não é um host WebView2 próprio nem garante ícone próprio na barra de tarefas. Atalho e instalador mantêm ícone. O perfil separado não migra automaticamente localStorage do navegador antigo; arquivos existentes são preservados.
- Mantém distribuição GitHub, aviso no celular, pacotes Windows, Debian/Ubuntu e macOS assistido. A primeira instalação do Python ainda exige rede. CSS/Three.js locais; nenhuma dependência Python nova.
- Referências técnicas: Minetto et al., Computer-Aided Design 92 (2017), https://www.inf.ufpr.br/murilo/public/CAD-slicing.pdf ; CGAL Polygon Mesh Processing https://doc.cgal.org/6.1/Polygon_mesh_processing/index.html ; Microsoft WebView2 distribuição https://learn.microsoft.com/microsoft-edge/webview2/concepts/distribution . Implementação própria; não copiado código destas fontes.
- Sem testes físicos nem execução Windows/macOS. Pendente: fatiador de produção, janela nativa, runtime offline integrado, atualização automática autenticada, plugins executáveis isolados, recuperação completa, PIN/QR.


---

## Histórico: 3.0B

# Mesa 3D 3.0B — continuidade local e distribuição (09/12/2026)
- Salvamento automático opt-in da geometria, a cada 30 segundos enquanto a aba está visível, com revisão, deduplicação e cópia anterior separadas dos checkpoints manuais. Para iniciar, clique Auto: iniciar; para recuperar clique Recuperar auto ou Auto anterior. Ao detectar conflito entre janelas, o auto pausa. Não inclui estado físico da impressora, não garante salvar antes de uma interrupção, limite 24 MiB.
- Laboratório de vinculação no menu Motores: PIN aleatório de seis dígitos, válido 120 segundos, cinco tentativas, uso único, token temporário por 30 minutos, revogação, escopo somente status. O servidor continua 127.0.0.1. Não há acesso pelo celular, QR, TLS ou autorização remota nesta versão. Não exponha a porta 8862 na rede/internet.
- Instalador Windows 10/11 x64 mantém atalhos, desinstalador e atualização preservando dados. Para instalação sem internet, coloque o instalador oficial `python-3.13.17-amd64.exe` ao lado do Setup antes de executar; a assinatura Authenticode é conferida. O pacote Python NÃO está incorporado; se ausente, tenta download oficial. Se runtime já existe e passa verificação, dispensa download. Edge modo aplicativo permanece; não há WebView2 nativo compilado.
- Linux DEB Debian/Ubuntu e macOS ZIP assistido reconstruídos. Não houve teste em Windows/macOS ou impressora física. SCAN3D continua necessário para fatiamento físico convencional e foto 3D; prévia local é independente, não exporta G-code físico. Plugins declarativos e verificação manual SHA-256 permanecem.
- Documentação do GitHub preservada, sem e-mail inventado. Celular público continua mostrando aviso para usar o computador.

Referências: https://www.python.org/downloads/release/python-31317/ ; https://learn.microsoft.com/en-us/microsoft-edge/webview2/concepts/distribution .


---

## Histórico: 3.0C

# Mesa 3D 3.0C — Conhecimento local

Base 3.0B preservada. Abra a bancada local e clique em **Conhecimento** (ou Aprendizado). Selecione impressora, material, sintoma e evidências; consulte hipóteses, faça as verificações do fabricante com segurança e registre o resultado observado. A pontuação é a quantidade de evidências coincidentes; não é uma probabilidade. Histórico só é comparado com a mesma impressora e material, até 2.000 relatos recentes. Sem alteração automática de firmware, temperatura, movimento ou impressão.

## Engenharia
- `PROGRAMA/conhecimento.py`: SQLite com transações, episódios, nós tipados, relações, contadores; sem biblioteca externa. Registros operacionais existentes passam também ao grafo local; o histórico JSONL anterior continua intacto, sem migração retroativa. Relatos podem incluir perfil, expectativa, correção, resultado, observação e evidência textual. Relatos são autodeclarados; não comprovam causalidade.
- `PROGRAMA/web/conhecimento.html` e `.js`: interface local e exportação JSON. Dados exibidos como texto, não HTML interpolado.
- API local `/api/conhecimento`, `/api/conhecimento/catalogo`, POST `/api/conhecimento/diagnostico`, `/api/conhecimento/caso`, `/api/conhecimento/exportar`. `/api/grafo` inclui o novo grafo e, se disponíveis, os grafos GEP externos antigos.
- Banco em `MESA3D_DATA/DADOS/conhecimento.sqlite` (ou PROGRAMA/DADOS em modo fonte). Não distribuído no pacote público. Exportação manual limitada a 1000 episódios, 10000 nós, 20000 arestas; totais acompanham o JSON. Revisar antes de compartilhar. O esquema `mesa3d.knowledge.v1` é de intercâmbio; importação no NERAEL exige adaptador e validação do contrato GEP real, que não está disponível neste pacote.

## Fontes e limites
Cinco referências Prusa Knowledge Base, registradas em `web/mimetismo.json` com URLs, data de consulta e finalidade. Regras escritas para Mesa 3D; não incorporam código de terceiros. Guias de Prusa não substituem o manual do modelo instalado.

Permanecem pendentes: QR e acesso remoto seguro, plugins executáveis, WebView2, runtime Python incorporado, fatiamento físico independente, homologação Windows/Linux/macOS e impressoras. GitHub Pages continua demonstração sem controle físico. Não há capturas reais novas. E-mail do autor ainda não fornecido.


---

## Histórico: 3.1A

# Mesa 3D v3.1A — fatiamento geométrico avançado

Autor do projeto: Douglas. Continuidade da v3.0C. Selecione **Local avançado — paredes e topo/base (prévia)** na bancada. O modo simples anterior e o SCAN3D permanecem disponíveis. Não é fatiador homologado para operação física.

## Motor
- Seções triangulares do motor anterior; polígonos por paridade, furos e ilhas internas.
- Deslocamento interno do centro das linhas: `(i + 0,5) × largura`, com buffer negativo; união, diferença e interseção de polígonos. Aceita concavidades e separação de regiões estreitas. Malhas com seções inválidas e peças sobrepostas são recusadas.
- Paredes: 0–12; topo/base: 0–30 camadas. Regiões sólidas locais são calculadas pela falta de cobertura nos próximos/anteriores N cortes, não apenas pelo índice global da camada. Preenchimento raster alternado 0–100%; topo e base com passo nominal igual à largura de linha. Áreas estreitas podem ficar sem preenchimento; não há gap fill ou largura adaptativa.
- Comprimento por tipo, estimativas de material/tempo, aviso de paredes não geradas. Estimativas idealizadas, sem aceleração, sobreposição calibrada, retração, suporte, fluxo real ou compensação.
- O texto de trajetória continua marcado como SIMULACAO_NAO_IMPRIMIR; envio e exportação pelo programa são bloqueados. Não remover a marcação nem enviar à máquina.

## Dependências opcionais
Shapely 2.1.2 (testado), distribuído separadamente via pip; não copiamos seu código/bibliotecas para o repositório. Shapely tem licença BSD-3-Clause e utiliza GEOS (LGPL); consulte as licenças dos pacotes instalados e NumPy. O Setup Windows tenta instalar automaticamente via pip; se falhar, conserva o modo simples e mostra aviso. Requer internet quando não instalado. Para reparar manualmente no PowerShell: `& "$env:LOCALAPPDATA\Mesa3D\runtime\python.exe" -m ensurepip --upgrade` e depois `& "$env:LOCALAPPDATA\Mesa3D\runtime\python.exe" -m pip install --only-binary=:all: shapely==2.1.2`. Linux Debian/Ubuntu: `sudo apt install python3-shapely` (versão da distribuição, não homologada). macOS: o instalador tenta ambiente virtual em Application Support. Outros sistemas: instale Shapely no mesmo Python que inicia o servidor. Sem dependência, o novo motor recusa a operação com orientação; demais motores continuam disponíveis.

## Referências
- https://help.prusa3d.com/article/layers-and-perimeters_1748 — paredes e camadas sólidas; conceitos, sem copiar código.
- https://shapely.readthedocs.io/en/stable/reference/shapely.buffer.html — operação buffer e deslocamentos negativos.
- https://github.com/shapely/shapely — biblioteca e licença.

## Limitações e próxima leva
Sem suporte convencional ou em árvore, padrões Gyroid/Honeycomb/Voronoi, reparação de malha ou emissão de G-code físico. Janela WebView2, QR remoto, instalação integralmente offline, homologação Windows/macOS/Linux de destino e impressora física continuam pendentes. Nenhuma captura visual nova foi produzida.


---

## Histórico: 3.1B

# Mesa 3D v3.1B — suportes experimentais
Autor: Douglas. Continuidade da v3.1A, sem remover os motores existentes. Selecionar **Local avançado** na bancada, abrir **Suportes locais experimentais**, escolher Convencional ou Ramificado e clicar em Fatiar agora. Desativado é o padrão; os controles do painel substituem as opções do perfil apenas para este motor. A página GitHub é demonstração; requer servidor local para fatiar.

## Algoritmo e parâmetros
- Detecção por cortes: B[k] = S[k] − buffer(S[k−1], r), com r = h / tan(ângulo medido da horizontal). Diferença geométrica identifica balanços. Não analisa pontes, orientação de faces nem anisotropia real.
- A folga Z vira ceil(folga/h) camadas vazias. A projeção do balanço k inicia em k−1−gap; se negativa, registra área sem cobertura. A folga XY é aplicada ao modelo por buffer; o envelope é recortado aos limites da mesa. A exclusão considera também cortes acima/abaixo até o gap Z.
- Convencional: propagação vertical de regiões de suporte de cima para baixo. Ramificado: erosão moderada da seção e deslocamento limitado em direção ao vizinho próximo; mantém seção mínima heurística e pode unir regiões. Não é um algoritmo orgânico completo; não há otimização global ou resistência mecânica.
- Em ambos, somente componentes com sobreposição positiva com suporte conectado à mesa são preservados. Suporte sobre o modelo não foi implementado. Não há desvio completo em torno de obstáculos. A interface é estimada por projeção das sementes nas últimas N camadas de suporte e preenchida com raster denso; corpo em raster espaçado. O modo ramificado inclui contorno adicional. Centro das linhas recuado meia largura para evitar extrusão fora do envelope. Regiões estreitas podem ficar sem trajetórias.
- Ângulo do balanço 5–90°, densidade 5–100%, folgas XY/Z 0–5 mm, interface 0–10 camadas, ângulo de ramo 0–45° a partir da vertical. O alcance do ramo é h*tan(ângulo). A estimativa de volume é o envelope, não o material extrudado. A área sem cobertura é soma geométrica por camada de contato, não garantia de suporte de linhas, estabilidade ou aderência.
- Resumo contém `suportes`: tipo, balanços, área total e sem cobertura, número de camadas, volume do envelope e gap Z. Tipos de trajetória `Support material` e `Support material interface` aparecem na legenda existente.
- G-code marcado SIMULACAO_NAO_IMPRIMIR: exportação/envio físico bloqueados pelo programa. Não retirar marcação. Sem validação física, não use para imprimir.

## Dependências e distribuição
Shapely 2.1.2 testado; mesma dependência opcional da v3.1A (ver LEIA-ME_3.1A.md). O instalador tenta obter a dependência, sem promessa de instalação offline integral. Sem Shapely, o motor simples continua disponível. Windows/Linux/macOS reconstruídos; execução em seus sistemas de destino não homologada. WebView2, QR remoto, plugins executáveis e instalação totalmente offline permanecem pendentes. Capturas reais novas não produzidas.

## Referências conceituais (sem copiar código)
- https://help.prusa3d.com/article/support-material_1698
- https://help.prusa3d.com/article/organic-supports_480131
- https://shapely.readthedocs.io/en/stable/reference/shapely.buffer.html

Próxima etapa: padrões Gyroid, Honeycomb, Voronoi e outros preenchimentos.


---

## Histórico: 3.1C

# Mesa 3D v3.1C — Preenchimentos locais avançados

Base v3.1B preservada. Autoria do programa: Douglas. Identidade azul/ciano e verde neon preservada.

## Uso
1. Instale a versão local e abra a bancada. Carregue uma malha válida.
2. Selecione o motor Local avançado e abra **Preenchimentos locais experimentais**.
3. Selecione o padrão (ou use o perfil), configure a densidade no perfil e, para Voronoi, a semente inteira de 0 a 2147483647.
4. Fatie e consulte a visualização e o relatório do preenchimento. As trajetórias são somente de simulação. Não exporte nem envie à impressora.

## Engenharia
- Linhas alternadas: raster anterior preservado. Grade: duas famílias perpendiculares. Triângulos: três famílias 0/60/120 graus. A distância entre linhas de cada família é largura * número de famílias / fração de densidade.
- Honeycomb: hexágonos regulares, com arestas compartilhadas emitidas uma única vez; lado 2w/(sqrt(3)f). Mesma fase XY entre camadas.
- Gyroid: aproximação nodal da superfície triperiódica sin(X)cos(Y)+sin(Y)cos(Z)+sin(Z)cos(X)=0, X=2πx/P e análogos, P=3.2w/f (heurística de densidade), amostragem P/20, Marching Squares com avaliação do centro em casos ambíguos. Varia com Z. Não é superfície mínima exata nem algoritmo homologado.
- Voronoi: sementes em grade com perturbação pseudoaleatória determinística por célula, espaçamento 2w/f, diagrama 2D via GEOS/Shapely. Mantém a fase global; não é Voronoi volumétrico.
- Concêntrico: anéis de deslocamento interno, passo w/f.
- Recorte geométrico no núcleo esparso de cada camada, preservando furos. Paredes, topo/base e suportes não usam esses padrões; permanecem no motor anterior. A 100% usa linhas; 0% não gera núcleo. Cúbico de perfil ainda recua para linhas com aviso; opção inválida explícita é rejeitada.
- Densidade estimada = soma (comprimento × largura × espessura) / volume do núcleo. Não desconta interseções ou sobreposição; não mede resistência. Sinaliza camadas internas sem linhas. Há limites de complexidade por camada e limite acumulado de amostragem Gyroid.
- Sem otimização de ancoragem, retração, pressão, resistência mecânica, FEM ou calibração física. Requer Shapely (testado com 2.1.2); o motor simples segue disponível. G-code virtual marcado, exportação/envio bloqueados pela aplicação; não é um arquivo para máquina.

## Referências estudadas (implementação própria)
- Prusa: https://help.prusa3d.com/article/infill-patterns_177130 — categorias de preenchimento, documentação consultada; sem cópia de código.
- Shapely: https://shapely.readthedocs.io/en/stable/reference/shapely.voronoi_polygons.html — biblioteca geométrica BSD-3-Clause, operação Voronoi; usa API shapely.ops.voronoi_diagram por compatibilidade.
- https://doi.org/10.1080/15376494.2023.2276837 — aplicação de diagramas de Voronoi a estruturas celulares, apenas referência conceitual.

Instaladores reconstruídos; dependências continuam assistidas, não incorporadas. Sem homologação em Windows, Linux/macOS de destino ou impressora. WebView2 e instalação totalmente offline pendentes. Consulte docs/TESTES.md e os logs da versão.


---

## Histórico: 3.1D

# Mesa 3D v3.1D — Editor de preenchimento por regiões
Autoria do projeto: Douglas. Base v3.1C, sem substituir os motores anteriores.

## Uso local
1. Importe a peça na bancada e ajuste a posição. Escolha **Local avançado** no seletor de motor.
2. Abra **Preenchimentos locais experimentais > Desenhar padrões / regiões**.
3. Desenhe traços com mouse ou toque na célula quadrada, informe nome e passo em mm a 20%, salve. É possível editar, limpar, desfazer o último traço e excluir desenhos não utilizados.
4. Escolha o desenho salvo no seletor global ou crie regiões: arraste no mapa XY da mesa (as caixas cinza representam os objetos), ajuste X/Y/Z mínimos e máximos, selecione padrão, densidade e ângulo; clique Adicionar região. Edite ou exclua regiões na lista. A última região adicionada tem prioridade em sobreposições. Regiões são volumes retangulares absolutos, não acompanham automaticamente peças movidas. Z é avaliado pelo centro de cada camada.
5. Defina uma direção de carga XY para o relatório; o botão Alinhar linhas à carga XY configura linhas direcionais para a região em edição. Isso é somente uma heurística geométrica. Não calcula forças, tensões ou resistência real.
6. Feche a janela e fatie. O relatório mostra comprimento, volume estimado por região, densidade nominal/estimada e alinhamento; paredes, topo/base e suportes mantêm regras anteriores. A 100% usa linhas; a 0% não há linhas esparsas. A biblioteca e regiões são persistidas no armazenamento do navegador local, não no checkpoint de geometria.

## Algoritmo
Particiona o núcleo esparso por interseção e diferença, em ordem inversa da lista. Repetição de traços normalizados no plano XY, recorte por região e furos. Passo efetivo = passo de referência × 20/densidade. Linhas coincidentes são deduplicadas entre regiões; contato mecânico e ancoragem entre padrões não são garantidos. Limites de 24 desenhos, 100 traços e 3000 pontos por desenho, 32 regiões. A análise calcula o tensor de orientação XY ponderado pelo comprimento e A=Σ l cos²(theta-carga)/Σ l, entre 0 e 1. Não há análise de elementos finitos, carga em newtons, compressão, flexão, fadiga ou certificação estrutural. Valores de densidade personalizada não calibrados. Não há pintura 3D livre de volumes ou visualização colorida por padrão no G-code nesta versão; o mapa mostra regiões coloridas e caixas dos objetos.

## Referências (conceitos; não código copiado)
- https://help.prusa3d.com/article/modifiers_1767 — modificadores locais.
- https://help.prusa3d.com/article/infill-patterns_177130 — padrões e preenchimento sólido.
- https://www.mdpi.com/2073-4360/13/19/3368 — anisotropia e influência da orientação, material e parâmetros.

## Limites de distribuição
Shapely é necessário no motor avançado. A prévia permanece bloqueada para exportação e envio físico. GitHub Pages é demonstração, sem motor Python local. WebView2 e runtime offline completo continuam pendentes. Nenhuma homologação física/Windows real foi realizada nesta leva.


---

## Histórico: 3.1E

# Mesa 3D v3.1E — Diagnóstico e reparação de malhas
Autoria do projeto: Douglas. Continuação da v3.1D.

## Uso
Importe STL/OBJ/3MF na bancada. Em Extras, escolha **Diagnóstico e reparação avançada**. Selecione a peça, configure a tolerância de soldagem (0 = posições idênticas; máximo 0,1 mm em coordenadas do modelo). Clique Diagnosticar / preparar reparo. Compare contagens antes/depois e a projeção isométrica amostrada de arestas (laranja abertas, vermelho não-manifold, lilás orientação). Opcionalmente marque fechamento de buracos e limite o diâmetro (10 mm padrão). Clique Aplicar proposta para substituir a geometria mantendo as transformações; Ctrl+Z restaura. Exporte o relatório JSON. A ferramenta legada de abertura de STL truncado continua disponível separadamente.

## Algoritmo e limites
Motor JS local e estático, sem dependência nova: soldagem espacial determinística, remoção de faces degeneradas/duplicadas, orientação de vizinhos por paridade de arestas, diagnóstico de arestas, componentes por aresta e leques de faces desconectados. Uma casca fechada única invertida pode ser reorientada para fora; cascas aninhadas não são orientadas globalmente. Tampas opcionais apenas em laços simples, com até 128 vértices e desvio planar máximo de 0,01 mm; projeção dominante e triangulação ear clipping sem novo vértice, rejeição de laços cruzados e verificação de incidências após a proposta. Limite de 32 tampas por execução e 300 mil faces/vértices de entrada. A prévia é amostrada, não renderização completa de interseções. Não detecta auto-interseções 3D gerais, espessura, choque das tampas com superfícies internas, ou buracos intencionais. Não reconstrói regiões complexas faltantes, não remalha e não garante que o modelo possa ser impresso. O reparo pode alterar detalhes, especialmente ao aumentar a tolerância. Volume assinado não é volume confiável em malhas abertas. O cálculo síncrono pode demorar em malhas grandes. O fechamento vem desmarcado.

## Regiões de preenchimento
No editor de desenhos/regiões selecione Retângulo, Elipse ou Polígono livre. Arraste retângulos e elipses; no polígono clique 3 a 128 vértices em ordem no mapa XY, ajuste Z e salve. O fatiador valida polígonos e recorta o núcleo pelas geometrias extrudadas; a última região tem prioridade. Padrões, densidades, ângulos e desenhos anteriores permanecem compatíveis. A interface não tem pincel 3D na superfície nem transformação vinculada ao objeto; regiões usam coordenadas da mesa. Fatiador independente ainda restrito à simulação, Shapely opcional.

## Referências
- https://doc.cgal.org/latest/PMP_Mesh_repair/ — conceitos de orientação e reparo topológico; não foi incorporado código do CGAL.
- https://threejs.org/docs/pages/ShapeUtils.html — referência de triangulação de polígonos; o motor usa algoritmo próprio.

## Distribuição
Identidade visual e atalhos preservados, pacotes reconstruídos. WebView2 e runtime offline completo permanecem pendentes. Sem homologação Windows ou impressora física. Consulte docs/TESTES.md e logs da versão.


---

## Histórico: 3.2A

# Mesa 3D v3.2A — Cinemáticas e pacote único

- ZIP único sem pasta externa: `index.html`, `README.md`, `.github/workflows/pages.yml`, `Mesa3D.exe` e `downloads/` na raiz. O EXE na raiz é o instalador, ambos os BAT chamam esse arquivo. O executável instalado é um inicializador diferente e mantém os dados em `%LOCALAPPDATA%\Mesa3D`.
- Placa 3D azul profundo (#123e60), linhas menores azul (#1685b6), principais verde neon (#38ff9c), volume ciano (#20c9ff). Cores de alertas e eixos XYZ preservadas. Gêmeo digital também tem grade azul/verde.
- Central de engenharia > Laboratório multieixos: seis cinemáticas com trajetórias JSON [X,Y,Z,A,B,t], parâmetros físicos, amostragem e limites de velocidades e aceleração aproximada. Delta usa três torres simétricas; SCARA usa dois elos planares; Polar usa raio e ângulo contínuo; XYZAB compensa a ponta da ferramenta via rotação Rx(A)Ry(B). Nenhum comando físico é emitido. Coordenadas e ângulos são nominais, sem calibração de hardware, firmware, colisões entre elos ou planejamento dinâmico. O relatório é JSON, não G-code.
- O laboratório tem gráficos dos eixos e não substitui o gêmeo digital de colisão existente. Não é fatiamento multieixos de malhas; ainda faltam modelos reais de 6 eixos, compensações, integração de obstáculos e firmware.
- Instalação Windows por usuário, com internet para Python/Shapely se ausentes; WebView2 nativo, assinatura do instalador, testes Windows e físicos pendentes. A primeira instalação offline completa não foi implementada. O GitHub Pages é uma demonstração estática; no celular mostra o aviso de desktop. Linux DEB e macOS assistido permanecem.
- As versões anteriores preservam os históricos privados. Este pacote não contém dados, arquivos de saída, logs de utilização ou cópias de trabalho antigas. O e-mail no README continua a preencher pelo autor.

Referências: https://www.klipper3d.org/Kinematics.html ; https://marlinfw.org/docs/settings/kinematics.html ; https://marlinfw.org/docs/settings/stepper_drivers.html . Implementação independente, sem copiar firmware.

## Validação desta entrega
120 testes Python; 123 verificações JavaScript (17 novas); 55 verificações HTTP; 5 verificações de distribuição. Total: 303. Relatórios em `docs/TESTES_*_3.2A.txt`. O teste do pacote extraiu o ZIP embutido no instalador e confirmou o inicializador distinto, os novos módulos e as cores atualizadas. Não houve teste visual nem execução do instalador em Windows real.


---

## Histórico: 3.2B

# Mesa 3D v3.2B — Telemetria e calibração assistida

Autor do projeto: Douglas. Continuidade de v3.2A, sem alterações nos materiais neon da bancada e mantendo ZIP único para GitHub Pages.

## Uso
1. Instale pelo `Mesa3D.exe` da raiz ou pelo download correspondente ao sistema operacional.
2. Abra a Central universal e procure **Telemetria e calibração**.
3. Escolha Moonraker, OctoPrint ou PrusaLink, informe o endereço IP privado autorizado e a chave, se exigida. Clique em Consultar sensores. A chave permanece no campo da sessão e não é exportada nem persistida pelo novo módulo. HTTP sem TLS transmite a chave sem criptografia na LAN; prefira HTTPS com certificado válido quando disponível.
4. Consulte os valores, o horário de recebimento e as falhas. Um objeto anunciado pelo firmware não comprova a existência, calibração ou funcionamento físico do sensor. A posição é a reportada pelo firmware, não medida independente. O painel faz consultas manuais, não monitoramento contínuo.
5. Na calibração assistida, informe o eixo, uma referência conhecida e pelo menos três medições independentes. A média, desvio amostral, amplitude e erro relativo são calculados. O fator nominal/média e os passos hipotéticos são apenas estimativas, não comandos. Não altere passos de motores com base somente nas dimensões de uma peça impressa: contração, fluxo, folga e outros erros podem explicar o desvio. Para E, meça comprimento real de filamento.
6. Exporte o último relatório em JSON, sem credenciais. Não há escrita de firmware nem acionamento de componentes pelo novo painel.

## Implementação
- `PROGRAMA/sensores.py`: normalização de três APIs, inventário de objetos Moonraker com lista de tipos permitidos, cálculos dimensionais.
- `PROGRAMA/web/sensores-ui.js`: painel na Central universal.
- `POST /api/sensores/consulta` e `POST /api/sensores/calibracao`: servidor local, restrito a loopback; consultas remotas somente a IPv4 privado, sem redirecionamentos.
- `PROGRAMA/test_sensores.py`: testes com respostas simuladas; nenhuma consulta a equipamento real.
- A consulta bruta de Duet e Repetier da versão anterior permanece disponível. Autenticação Digest do PrusaLink não foi implementada no novo módulo; apenas configurações que aceitam a chave usada pelo adaptador anterior são candidatas à compatibilidade. Sensores USB independentes, câmeras, acelerômetros, leitura física direta de fins de curso, calibração automática, firmware e compatibilidade com cada modelo real continuam pendentes.
- Modo web público continua demonstração, sem acesso à impressora; no celular aparece aviso de uso em computador.

## Referências consultadas
- Moonraker: https://moonraker.readthedocs.io/en/latest/external_api/printer/ e https://moonraker.readthedocs.io/en/latest/printer_objects/
- OctoPrint: https://docs.octoprint.org/en/main/api/printer.html
- PrusaLink: https://github.com/prusa3d/Prusa-Link-Web/blob/master/spec/openapi.yaml
Implementação própria, sem copiar código de terceiros. Versões/compatibilidade física e licenças do conjunto de dependências ainda exigem auditoria antes da distribuição pública definitiva.

## Pendências de distribuição
WebView2 nativo e runtime totalmente offline ainda não implementados. Instaladores cross-build não homologados nos sistemas-alvo. Sem teste físico de impressora ou visual de navegador nesta rodada. Veja relatórios em `docs/`.


---

## Histórico: 3.2C.1

# Mesa 3D 3.2C.1 — correção de instalação
Windows: extraia o ZIP inteiro, execute Mesa3D.exe ou um BAT da raiz. Se falhar, envie `%LOCALAPPDATA%\Mesa3D\mesa3d-instalacao.log`. Para falha de abertura após instalar, envie `mesa3d-inicializacao.log`, `mesa3d-launcher.log`, `mesa3d-servidor.log` e `mesa3d-desktop.log` na mesma pasta. Não apague dados nem interrompa impressão ativa. O instalador reaproveita Python compatível, tenta ambiente isolado para extras, valida o pacote oficial se precisar baixar Python e mantém backup dos arquivos antigos. WebView2 e Shapely são opcionais; internet pode ser necessária. Se atalhos falharem, consulte o log e abra `%LOCALAPPDATA%\Programs\Mesa3D\Mesa3D.exe`.
Linux Debian/Ubuntu: execute `sh iniciar.sh` em terminal (autorize sudo). Outras distribuições: instale Python 3.10+ e execute `sh DISTRIBUICAO/unix-launch.sh`. macOS: `sh iniciar.sh` em terminal ou extraia o ZIP macOS e execute o .command; Se Python estiver ausente, o instalador oferece download oficial verificado e instalação com autorização administrativa. Pode exigir aprovação do app não assinado. Não desative Gatekeeper globalmente. Nenhum instalador é assinado pelo autor.
A inicialização compartilhada verifica versão/porta, rejeita serviços estrangeiros, registra erros e mantém servidor ativo ao fechar janela para não interromper impressões. Nenhum comando físico é enviado pelos testes.


---

## Histórico: 3.2C

# Mesa 3D 3.2C — distribuição e desktop

Desenvolvido por Douglas. Continuidade da 3.2B, com código e executáveis no mesmo ZIP público. Extraia tudo e execute Mesa3D.exe (instalador Windows x64). A instalação é por usuário em `%LOCALAPPDATA%\Programs\Mesa3D`; dados e dependências ficam em `%LOCALAPPDATA%\Mesa3D`. Os atalhos da raiz chamam o instalador, enquanto o atalho instalado chama o aplicativo.

## Nova janela Windows
O inicializador tenta executar `desktop_windows.py` usando pywebview 6.2.1, WinForms e Edge WebView2; sem API Python exposta ao JavaScript. O host verifica a versão do servidor local, tenta aplicar o ICO oficial na janela nativa, configura AppUserModelID e usa perfil persistente separado. Se a execução falhar, abre Edge em modo aplicativo e depois o navegador padrão, como antes. O atalho Mesa 3D (navegador) permite acessar o perfil Edge anterior, sem apagar preferências ou desenhos já salvos nele. As configurações de navegador NÃO migram automaticamente para o perfil WebView2. Fechar a janela não encerra uma impressão ou servidor. Use a tela de distribuição para encerrar o servidor antes de atualizar, somente com a impressora parada.

## Dependências
O instalador verifica o Python privado (>=3.10), instala o Python oficial 3.13.17 x64 quando necessário, valida Authenticode, verifica Shapely e tenta instalar pywebview. Verifica WebView2 no registro e, quando ausente, usa o bootstrapper oficial Microsoft com assinatura validada. Se as bibliotecas opcionais falharem, mantém os modos anteriores. CSS e JavaScript já fazem parte do aplicativo; não são programas a instalar.

Para preparação offline, coloque ao lado do EXE `python-3.13.17-amd64.exe` oficial, `MicrosoftEdgeWebView2RuntimeInstallerX64.exe` oficial (Evergreen Standalone x64) e uma pasta `wheelhouse` contendo wheels Windows compatíveis com o Python instalado e todas as dependências transitivas de `DISTRIBUICAO/requirements-windows.txt`. Use um PC Windows conectado para executar `py -3.13 -m pip download --only-binary=:all: -r DISTRIBUICAO/requirements-windows.txt -d wheelhouse`. Revise a procedência e os hashes desses arquivos antes de copiar. Quando a pasta existe, pip usa apenas os wheels locais. O instalador não inclui esses binários/wheels: rede indisponível no ambiente de compilação. O modo totalmente offline depende desse preparo ou das dependências instaladas.

## GitHub
Suba todo o conteúdo extraído na raiz, incluindo `.github`, `.nojekyll`, `README.md` e `index.html`. Habilite GitHub Actions em Settings > Pages. O celular exibe aviso de uso no computador. No desktop a versão web é demonstrativa; download encaminha ao pacote adequado quando detectado. Windows x64, Linux Debian/Ubuntu e macOS com instalação assistida. Não contém dados privados. E-mail de contato ainda não informado.

## Referências
- https://pywebview.flowrl.com/api/ e https://pywebview.flowrl.com/guide/web_engine
- https://pypi.org/project/pywebview/6.2.1/
- https://learn.microsoft.com/microsoft-edge/webview2/concepts/distribution
- https://www.python.org/downloads/release/python-31317/

## Limites
Executáveis não assinados pelo autor; SmartScreen pode alertar. A janela nativa e seu ícone na barra de tarefas, a instalação/atualização em Windows real e os equipamentos físicos não foram homologados. Fatiador independente continua experimental, sem envio à impressora. Linux/macOS preservam o modo anterior. O uso offline após instalação é distinto da instalação offline completa. Não representa encerramento de todas as metas do manual original.


---

## Registro: BROWSER_3.0B

```text
Traceback (most recent call last):
  File "/mnt/data/mesa30b/Mesa3D/DISTRIBUICAO/test_browser.py", line 15, in <module>
    page.goto('http://127.0.0.1:8765/');page.frame_locator('#workbench').locator('#tela3d').wait_for();frame=page.frame_locator('#workbench');page.wait_for_timeout(2200);assert frame.locator('#tela3d').is_visible();assert page.locator('#desktop').is_visible();page.screenshot(path=shots/'01-portal-desktop.png');print('PASS portal desktop')
    ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/sync_api/_generated.py", line 9050, in goto
    self._sync(
    ~~~~~~~~~~^
        self._impl_obj.goto(
        ^^^^^^^^^^^^^^^^^^^^
            url=url, timeout=timeout, waitUntil=wait_until, referer=referer
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        )
        ^
    )
    ^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_sync_base.py", line 115, in _sync
    return task.result()
           ~~~~~~~~~~~^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_page.py", line 552, in goto
    return await self._main_frame.goto(**locals_to_params(locals()))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_frame.py", line 153, in goto
    await self._channel.send(
        "goto", self._navigation_timeout, locals_to_params(locals())
    )
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_connection.py", line 69, in send
    return await self._connection.wrap_api_call(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<3 lines>...
    )
    ^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_connection.py", line 559, in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
playwright._impl._errors.Error: Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:8765/
Call log:
  - navigating to "http://127.0.0.1:8765/", waiting until "load"


```

---

## Registro: BROWSER_3.1E

```text
Traceback (most recent call last):
  File "/mnt/data/mesa31e/Mesa3D/DISTRIBUICAO/test_browser.py", line 15, in <module>
    page.goto('http://127.0.0.1:8765/');page.frame_locator('#workbench').locator('#tela3d').wait_for();frame=page.frame_locator('#workbench');page.wait_for_timeout(2200);assert frame.locator('#tela3d').is_visible();assert page.locator('#desktop').is_visible();page.screenshot(path=shots/'01-portal-desktop.png');print('PASS portal desktop')
    ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/sync_api/_generated.py", line 9050, in goto
    self._sync(
    ~~~~~~~~~~^
        self._impl_obj.goto(
        ^^^^^^^^^^^^^^^^^^^^
            url=url, timeout=timeout, waitUntil=wait_until, referer=referer
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        )
        ^
    )
    ^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_sync_base.py", line 115, in _sync
    return task.result()
           ~~~~~~~~~~~^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_page.py", line 552, in goto
    return await self._main_frame.goto(**locals_to_params(locals()))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_frame.py", line 153, in goto
    await self._channel.send(
        "goto", self._navigation_timeout, locals_to_params(locals())
    )
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_connection.py", line 69, in send
    return await self._connection.wrap_api_call(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<3 lines>...
    )
    ^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_connection.py", line 559, in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
playwright._impl._errors.Error: Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:8765/
Call log:
  - navigating to "http://127.0.0.1:8765/", waiting until "load"


```

---

## Registro: BROWSER_3.2C

```text
Traceback (most recent call last):
  File "/tmp/m32c/DISTRIBUICAO/test_browser.py", line 15, in <module>
    page.goto('http://127.0.0.1:8765/');page.frame_locator('#workbench').locator('#tela3d').wait_for();frame=page.frame_locator('#workbench');page.wait_for_timeout(2200);assert frame.locator('#tela3d').is_visible();assert page.locator('#desktop').is_visible();page.screenshot(path=shots/'01-portal-desktop.png');print('PASS portal desktop')
    ~~~~~~~~~^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/sync_api/_generated.py", line 9050, in goto
    self._sync(
    ~~~~~~~~~~^
        self._impl_obj.goto(
        ^^^^^^^^^^^^^^^^^^^^
            url=url, timeout=timeout, waitUntil=wait_until, referer=referer
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        )
        ^
    )
    ^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_sync_base.py", line 115, in _sync
    return task.result()
           ~~~~~~~~~~~^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_page.py", line 552, in goto
    return await self._main_frame.goto(**locals_to_params(locals()))
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_frame.py", line 153, in goto
    await self._channel.send(
        "goto", self._navigation_timeout, locals_to_params(locals())
    )
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_connection.py", line 69, in send
    return await self._connection.wrap_api_call(
           ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    ...<3 lines>...
    )
    ^
  File "/opt/pyvenv/lib/python3.13/site-packages/playwright/_impl/_connection.py", line 559, in wrap_api_call
    raise rewrite_error(error, f"{parsed_st['apiName']}: {error}") from None
playwright._impl._errors.Error: Page.goto: net::ERR_BLOCKED_BY_ADMINISTRATOR at http://127.0.0.1:8765/
Call log:
  - navigating to "http://127.0.0.1:8765/", waiting until "load"


```

---

## Registro: GITHUB

# Como publicar
1. Crie um repositório e extraia o conteúdo do ZIP único na raiz (não deixe uma pasta Mesa3D adicional entre a raiz e index.html).
2. Revise licença e autoria, substitua o campo de e-mail no README.md pelo endereço autorizado. Confira se não há dados de clientes, arquivos de aprendizado, projetos particulares ou tokens.
3. Envie arquivos para a branch main. O README.md será a apresentação automática do repositório.
4. Em Settings > Pages > Build and deployment, escolha GitHub Actions. Execute o workflow Mesa 3D Pages. Ele publica apenas a seleção pública: index, portal, interface, modelos STL de demonstração e instaladores, sem o servidor e sem dados privados.
5. Abra o endereço publicado pelo GitHub Pages em um computador e em um celular. O botão identifica o sistema, verifica portas previamente autorizadas e oferece o pacote. A escolha do navegador não é prova de conexão física. Windows x64 é o instalador disponível; arquiteturas não reconhecidas têm seleção manual. Não é necessário um URL fixo de repositório para os downloads relativos.
6. Opcionalmente publique os instaladores também em Releases. Antes de cada atualização, encerre o servidor local pelo botão Instalação; não interrompa uma impressão.

O GitHub Pages não executa Python. A demonstração mantém a interface de preparação e dados de perfis locais de exemplo; APIs físicas e operações de servidor são bloqueadas. O site não tenta acessar clandestinamente a rede local. O servidor instalado escuta apenas no loopback. A v3.0B contém um laboratório local de PIN, sem pareamento remoto nem QR.

Fontes técnicas: https://docs.github.com/en/pages/getting-started-with-github-pages/configuring-a-publishing-source-for-your-github-pages-site ; https://developer.mozilla.org/en-US/docs/Web/API/Web_Serial_API ; https://www.python.org/getit/windows/ .

## Integrações locais anteriores
Os caminhos externos podem ser configurados por variáveis de ambiente: `IMP3D_SCAN3D`, `IMP3D_PRUSA`, `IMP3D_PERFIS`, `IMP3D_GEP`, `IMP3D_GEP_SCAN`, `IMP3D_FORJA_GEP`, `IMP3D_PECAS_TESTE`. A persistência padrão instalada usa a pasta de dados do usuário, e não caminhos específicos de outro computador. Para restaurar os históricos anteriores, copie seus dados após fazer backup e com o programa fechado. O ZIP único não contém o histórico de aprendizado nem G-code de saída do usuário. Revise também as referências históricas e os direitos dos ícones antes de publicar.

A partir da v3.2A o `Mesa3D.exe` na raiz é uma cópia do instalador em `downloads/`. O executável instalado é outro binário, incorporado no pacote, e abre a bancada. Não publique o conteúdo da pasta de dados local. Envie todos os arquivos extraídos, incluindo `.github` e `.nojekyll`.


---

## Registro: HTTP_2.9

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: HTTP_3.0A

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS central motores
PASS inventário
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: HTTP_3.0B

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS central motores
PASS inventário
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: HTTP_3.0C

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: HTTP_3.1A

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: HTTP_3.1B

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS bloqueio suporte experimental HTTP
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: HTTP_3.1C

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS controles preenchimento HTTP
PASS preenchimento HTTP giroide
PASS preenchimento HTTP colmeia
PASS preenchimento HTTP voronoi
PASS bloqueio preenchimento experimental HTTP
PASS bloqueio suporte experimental HTTP
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: REGRESSAO_3.0A

```text
### PROGRAMA/web/test_bancada.cjs
8 testes aprovados
### PROGRAMA/web/test_belt.cjs
11 verificações belt OK
### PROGRAMA/web/test_collision.cjs
8 verificações collision OK
### PROGRAMA/web/test_collision_shapes.cjs
12 verificações shapes OK
### PROGRAMA/web/test_radial.cjs
12 verificações radiais aprovadas
### PROGRAMA/web/test_twin.cjs
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
### DISTRIBUICAO/test_portal.cjs
9 verificações de plataforma OK
....
----------------------------------------------------------------------
Ran 4 tests in 0.002s

OK

```

---

## Registro: REGRESSAO_JS_3.0B

```text
8 testes aprovados
11 verificações belt OK
8 verificações collision OK
12 verificações shapes OK
12 verificações radiais aprovadas
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
9 verificações de plataforma OK

```

---

## Registro: RELATORIO_3.2C.1

# Relatório hotfix
- Falha original `exit status 1`: etapa desconhecida por falta de log; não foi reproduzida em Windows real.
- Corrigidos BATs que não aguardavam, ausência de diagnóstico persistente, descoberta de Python instalado, fallback de dependências opcionais, staging no mesmo volume, backup de atualização, identificação de serviço e timeout de inicialização.
- 10.000 ciclos de injeção de falhas nas funções compartilhadas: 3.334 Windows, 3.333 Linux, 3.333 macOS. São casos simulados com seed fixa, não instalações de SO.
- Regressão: 137 Python, 123 JS, 59 HTTP e 5 verificações de pacote. Linux: DEB extraído em diretório com espaços, preflight em pasta com acento, inicialização real, reuso do servidor, versão correta, encerramento autorizado, recusa de porta estrangeira real. Não instalou o DEB globalmente.
- Windows EXE cross-compilado, conteúdo incorporado verificado. PowerShell e macOS não executados neste ambiente. Workflow manual criado, não executado. Download de dependências bloqueado por DNS; não são incorporadas. Sem assinatura do autor, sem teste em impressora real.


---

## Registro: RELATORIO_3.2C

# Relatório v3.2C

- 137 testes Python aprovados (5 novos sobre identidade/versão e perfil do desktop).
- 123 verificações JavaScript aprovadas (contagens declaradas pelas suítes).
- 59 verificações HTTP aprovadas.
- 5 grupos de verificações de distribuição aprovados, incluindo comparação dos binários e inspeção do ZIP incorporado.
- Total 324 verificações, segundo as convenções de contagem anteriores.
- Tentativa de teste visual: não concluída, Chromium bloqueou URL local com ERR_BLOCKED_BY_ADMINISTRATOR. Nenhum novo print real.
- Compilação cruzada Go para Windows x64, não execução em Windows. Pacotes Linux e macOS reconstruídos; não homologados em sistemas de destino. Nenhuma impressora física testada.
- Workflow Windows manual disponível, não executado neste ambiente.
- Rede externa indisponível no ambiente de compilação: não foi possível incorporar Python, WebView2 nem wheels. Instalação offline exige preparo separado.
- O cronograma 3.2 termina aqui; a homologação e as pendências do manual de engenharia continuam abertas.


---

## Registro: TESTES

# Relatório de testes — 2.9-beta
## Executados com êxito
- Motor bancada: 8 verificações.
- Motor esteira: 11 verificações.
- Motor radial: 12 verificações.
- Frota: 4 testes Python.
- Colisão AABB: 8 verificações.
- Formas adicionais: 12 verificações.
- Detecção de plataforma: 9 verificações.
Total: 64 verificações unitárias/regressão, sem falhas nesses grupos.
- HTTP: 12 verificações (index estático, marcador público, marcador local, versão, perfis locais, perfis estáticos, 3 downloads, painel local, bloqueio origem externa e encerramento autorizado). Uma execução inicial falhou por servidor ainda indisponível; repetição com espera de prontidão passou.
- Sintaxe JavaScript e Python, compilação PE32+ x64 com recursos de ícone; inspeção de metadados DEB; teste de integridade ZIP macOS.

## Não concluídos
- Chromium foi bloqueado por política administrativa (ERR_BLOCKED_BY_ADMINISTRATOR); não há captura real desta versão nem teste visual completo.
- Não foram executados os instaladores no Windows, Linux instalado ou macOS, nem foi testado o download do Python oficial (rede de execução sem resolução externa). A assinatura do Python será conferida no Windows antes de instalação.
- Nenhuma conexão física com impressora, validação de hardware ou homologação do motor multieixos.
- Nenhum teste de publicação GitHub Pages real: repositório e URL não foram fornecidos.

Scripts reproduzíveis em DISTRIBUICAO e PROGRAMA/web. As verificações não substituem testes de integração com hardware.

## Regressão 2.9
- 64 verificações anteriores aprovadas novamente; 29 cenários novos de integração aprovados (93 no total).
- 14 verificações HTTP aprovadas, incluindo gêmeo digital local e motor público.
- Compilação Windows PE32+ x64, pacote DEB versão 2.9 e ZIP macOS íntegro.
- Sintaxe dos módulos JS novos e compilação Python verificadas.
- Playwright voltou a falhar por ERR_BLOCKED_BY_ADMINISTRATOR; sem captura ou homologação visual.
- Não houve instalação real em Windows/macOS/Linux nem testes físicos.

## v3.0A
- 17 testes Python novos (`PROGRAMA/test_autonomia.py`) aprovados, 93 verificações de regressão aprovadas, 19 verificações HTTP aprovadas. Veja TESTE_AUTONOMIA_3.0A.txt, REGRESSAO_3.0A.txt e HTTP_3.0A.txt.
- Windows x64: Go cross-compilado e recursos ICO incorporados; instalação/execução Windows não ensaiadas. Linux DEB e macOS ZIP reconstruídos, não instalados nos destinos. Nenhuma validação de impressora física ou de interface visual nesta rodada.
- O novo motor usa G-code virtual exclusivamente como formato de visualização. Nenhum arquivo de impressão é produzido. Testes confirmam bloqueio na API de imprimir e salvar texto marcado, mas não constituem garantia contra edição manual fora da aplicação.

## v3.0B
- 16 testes novos de continuidade aprovados; 110 regressões aprovadas (89 JS, 17 autonomia, 4 frota); 25 verificações HTTP aprovadas. Total: 151 verificações. Logs `TESTE_CONTINUIDADE_3.0B.txt`, `TESTE_AUTONOMIA_3.0B.txt`, `TESTE_FROTA_3.0B.txt`, `REGRESSAO_JS_3.0B.txt`, `HTTP_3.0B.txt`.
- `node --check` nos dois JS alterados/adicionados: aprovado. Chromium bloqueado por ERR_BLOCKED_BY_ADMINISTRATOR (BROWSER_3.0B.txt), sem capturas nem homologação visual. Sem teste físico ou em Windows/macOS.

### v3.1B
87 testes Python (14 novos), 89 verificações JavaScript, 37 verificações HTTP, sintaxe do app.js validada. Ver logs TESTES_PY_3.1B.txt, TESTES_JS_3.1B.txt, HTTP_3.1B.txt. Todos aprovados. Sem execução Windows/Linux/macOS de destino, captura visual ou teste físico. Suporte ramificado é protótipo geométrico; apenas prévia. Instaladores recompilados, não homologados.

### v3.1C
101 testes Python (14 novos), 89 verificações JavaScript e 42 verificações HTTP (5 novas): 232 verificações aprovadas. Sintaxe do app.js validada. Logs TESTES_PY_3.1C.txt, TESTES_JS_3.1C.txt, HTTP_3.1C.txt. Testados recorte de furos, ausência de arestas duplicadas na colmeia, equação nodal/variação em Z, reprodução por semente, densidade crescente em amostras, fallback e limites, API e bloqueio de envio físico. Não foram executados testes visuais nem instalações nos sistemas de destino nesta rodada. Nenhuma homologação física. Instaladores reconstruídos; dependência Shapely opcional, não incorporada. Padrões geométricos não certificam resistência.

### 3.1D
115 testes Python aprovados (14 novos), 89 verificações JavaScript anteriores aprovadas, 46 verificações HTTP aprovadas (4 novas). Sintaxe ES modules de app.js e regioes-ui.js verificada. Sem teste visual/gestual em navegador real nesta rodada; sem teste físico ou instalação Windows real. Ver logs TESTES_*_3.1D.txt. O motor regional e a análise direcional são experimentais, não cálculo de resistência.

### v3.1E
120 testes Python (5 novos), 106 verificações JavaScript (17 novas), 51 verificações HTTP (5 novas): 277 aprovadas. Sintaxe de app.js, regioes-ui.js e módulos mesh-repair validada. Cobertura: cubo fechado, faces repetidas/degeneradas/invertidas, soldagem, contorno côncavo, limite de diâmetro, contorno não plano, não-manifold, dados inválidos, elipses/polígonos, prioridade e recorte regional. Teste Playwright tentou abrir a página, mas foi bloqueado por ERR_BLOCKED_BY_ADMINISTRATOR; sem validação visual/gestual. Não houve homologação de instaladores no sistema de destino ou impressão física. Logs TESTES_*_3.1E.txt e BROWSER_3.1E.txt. Instalação offline integral e WebView2 pendentes.


---

## Registro: TESTES_10000_3.2C.1

```json
{
  "seed": 3212026,
  "total": 10000,
  "mode": "fault injection on shared Python code; native OS installation not executed",
  "results": {
    "Windows": {
      "cycles": 3334,
      "passed": 3334,
      "cases": {
        "startup:race": 224,
        "install:valid": 245,
        "startup:foreign": 205,
        "install:no_profiles": 250,
        "startup:late": 178,
        "startup:ready": 191,
        "install:old_python": 209,
        "startup:old": 224,
        "install:import_error": 230,
        "install:disk": 241,
        "startup:crash": 233,
        "install:missing": 248,
        "install:permission": 244,
        "startup:spawn_error": 208,
        "startup:timeout": 204
      }
    },
    "Linux": {
      "cycles": 3333,
      "passed": 3333,
      "cases": {
        "startup:late": 213,
        "install:missing": 220,
        "install:old_python": 261,
        "startup:ready": 203,
        "install:permission": 248,
        "startup:race": 205,
        "install:no_profiles": 242,
        "startup:foreign": 195,
        "install:valid": 231,
        "startup:crash": 212,
        "startup:spawn_error": 202,
        "install:import_error": 241,
        "startup:timeout": 220,
        "install:disk": 223,
        "startup:old": 217
      }
    },
    "macOS": {
      "cycles": 3333,
      "passed": 3333,
      "cases": {
        "startup:late": 209,
        "install:import_error": 230,
        "startup:old": 190,
        "install:missing": 226,
        "startup:crash": 206,
        "install:disk": 259,
        "startup:foreign": 184,
        "install:permission": 251,
        "startup:spawn_error": 230,
        "startup:ready": 210,
        "install:old_python": 250,
        "install:no_profiles": 218,
        "startup:race": 220,
        "startup:timeout": 218,
        "install:valid": 232
      }
    }
  }
}

```

---

## Registro: TESTES_HTTP_3.1D

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS controles preenchimento HTTP
PASS preenchimento HTTP giroide
PASS preenchimento HTTP colmeia
PASS preenchimento HTTP voronoi
PASS editor regional HTTP
PASS desenho e regiões HTTP
PASS análise direcional HTTP
PASS bloqueio regional experimental HTTP
PASS bloqueio preenchimento experimental HTTP
PASS bloqueio suporte experimental HTTP
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: TESTES_HTTP_3.1E

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS painel instalação local
PASS controles reparo e forma regional
PASS módulo e MIME mesh-repair-core.mjs
PASS módulo e MIME mesh-repair-ui.mjs
PASS reparo público
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS controles preenchimento HTTP
PASS preenchimento HTTP giroide
PASS preenchimento HTTP colmeia
PASS preenchimento HTTP voronoi
PASS editor regional HTTP
PASS desenho e regiões HTTP
PASS regiões elípticas e poligonais HTTP
PASS análise direcional HTTP
PASS bloqueio regional experimental HTTP
PASS bloqueio preenchimento experimental HTTP
PASS bloqueio suporte experimental HTTP
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: TESTES_HTTP_3.2A

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS laboratório multieixos local e público
PASS motor multieixos servido
PASS cores da geometria 3D
PASS executável raiz igual instalador
PASS painel instalação local
PASS controles reparo e forma regional
PASS módulo e MIME mesh-repair-core.mjs
PASS módulo e MIME mesh-repair-ui.mjs
PASS reparo público
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS controles preenchimento HTTP
PASS preenchimento HTTP giroide
PASS preenchimento HTTP colmeia
PASS preenchimento HTTP voronoi
PASS editor regional HTTP
PASS desenho e regiões HTTP
PASS regiões elípticas e poligonais HTTP
PASS análise direcional HTTP
PASS bloqueio regional experimental HTTP
PASS bloqueio preenchimento experimental HTTP
PASS bloqueio suporte experimental HTTP
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: TESTES_HTTP_3.2B

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS laboratório multieixos local e público
PASS motor multieixos servido
PASS cores da geometria 3D
PASS executável raiz igual instalador
PASS painel instalação local
PASS controles reparo e forma regional
PASS módulo e MIME mesh-repair-core.mjs
PASS módulo e MIME mesh-repair-ui.mjs
PASS reparo público
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS controles preenchimento HTTP
PASS preenchimento HTTP giroide
PASS preenchimento HTTP colmeia
PASS preenchimento HTTP voronoi
PASS editor regional HTTP
PASS desenho e regiões HTTP
PASS regiões elípticas e poligonais HTTP
PASS análise direcional HTTP
PASS bloqueio regional experimental HTTP
PASS bloqueio preenchimento experimental HTTP
PASS bloqueio suporte experimental HTTP
PASS painel sensores local e público
PASS script sensores servido
PASS calibração HTTP
PASS consulta de sensor IP público recusada
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: TESTES_HTTP_3.2C.1

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS laboratório multieixos local e público
PASS motor multieixos servido
PASS cores da geometria 3D
PASS executável raiz igual instalador
PASS painel instalação local
PASS controles reparo e forma regional
PASS módulo e MIME mesh-repair-core.mjs
PASS módulo e MIME mesh-repair-ui.mjs
PASS reparo público
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS controles preenchimento HTTP
PASS preenchimento HTTP giroide
PASS preenchimento HTTP colmeia
PASS preenchimento HTTP voronoi
PASS editor regional HTTP
PASS desenho e regiões HTTP
PASS regiões elípticas e poligonais HTTP
PASS análise direcional HTTP
PASS bloqueio regional experimental HTTP
PASS bloqueio preenchimento experimental HTTP
PASS bloqueio suporte experimental HTTP
PASS painel sensores local e público
PASS script sensores servido
PASS calibração HTTP
PASS consulta de sensor IP público recusada
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: TESTES_HTTP_3.2C

```text
PASS index estático
PASS HTML público sem marcador local
PASS marcador local
PASS versão API
PASS perfis locais
PASS perfis estáticos
PASS download Mesa3D-Linux.deb
PASS download Mesa3D-Setup-Windows-x64.exe
PASS download Mesa3D-macOS.zip
PASS gêmeo digital local
PASS motor gêmeo digital público
PASS laboratório multieixos local e público
PASS motor multieixos servido
PASS cores da geometria 3D
PASS executável raiz igual instalador
PASS painel instalação local
PASS controles reparo e forma regional
PASS módulo e MIME mesh-repair-core.mjs
PASS módulo e MIME mesh-repair-ui.mjs
PASS reparo público
PASS central motores
PASS inventário
PASS interface conhecimento
PASS catálogo diagnóstico
PASS fatiador avançado HTTP
PASS bloqueio prévia avançada HTTP
PASS suportes HTTP
PASS controles de suporte HTTP
PASS controles preenchimento HTTP
PASS preenchimento HTTP giroide
PASS preenchimento HTTP colmeia
PASS preenchimento HTTP voronoi
PASS editor regional HTTP
PASS desenho e regiões HTTP
PASS regiões elípticas e poligonais HTTP
PASS análise direcional HTTP
PASS bloqueio regional experimental HTTP
PASS bloqueio preenchimento experimental HTTP
PASS bloqueio suporte experimental HTTP
PASS painel sensores local e público
PASS script sensores servido
PASS calibração HTTP
PASS consulta de sensor IP público recusada
PASS diagnóstico HTTP
PASS relato HTTP
PASS contagem conhecimento
PASS exportação HTTP
PASS grafo local HTTP
PASS sessão HTTP
PASS catálogo plugin HTTP
PASS recusa impressão experimental
PASS autosave HTTP
PASS conflito autosave HTTP
PASS vínculo leitura HTTP
PASS revogação HTTP
PASS token revogado bloqueado
PASS host externo bloqueado
PASS bloqueio origem externa
PASS encerramento autorizado

```

---

## Registro: TESTES_JS_3.0C

```text
8 testes aprovados
11 verificações belt OK
8 verificações collision OK
12 verificações shapes OK
12 verificações radiais aprovadas
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.1A

```text
=== PROGRAMA/web/test_bancada.cjs
8 testes aprovados
=== PROGRAMA/web/test_belt.cjs
11 verificações belt OK
=== PROGRAMA/web/test_collision.cjs
8 verificações collision OK
=== PROGRAMA/web/test_collision_shapes.cjs
12 verificações shapes OK
=== PROGRAMA/web/test_radial.cjs
12 verificações radiais aprovadas
=== PROGRAMA/web/test_twin.cjs
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
=== DISTRIBUICAO/test_portal.cjs
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.1B

```text
=== PROGRAMA/web/test_bancada.cjs
8 testes aprovados
=== PROGRAMA/web/test_belt.cjs
11 verificações belt OK
=== PROGRAMA/web/test_collision.cjs
8 verificações collision OK
=== PROGRAMA/web/test_collision_shapes.cjs
12 verificações shapes OK
=== PROGRAMA/web/test_radial.cjs
12 verificações radiais aprovadas
=== PROGRAMA/web/test_twin.cjs
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
=== DISTRIBUICAO/test_portal.cjs
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.1C

```text
8 testes aprovados
11 verificações belt OK
8 verificações collision OK
12 verificações shapes OK
12 verificações radiais aprovadas
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.1D

```text
8 testes aprovados
11 verificações belt OK
8 verificações collision OK
12 verificações shapes OK
12 verificações radiais aprovadas
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.1E

```text
8 testes aprovados
11 verificações belt OK
8 verificações collision OK
12 verificações shapes OK
PASS cubo fechado
PASS diagnóstico sem alteração
PASS duplicatas e degeneradas
PASS faces invertidas localmente
PASS casca invertida
PASS buraco desligado por padrão
PASS buraco plano fechado sem novos vértices
PASS limite de diâmetro
PASS contorno não plano recusado
PASS aresta não manifold reportada
PASS duas cascas tocando num vértice
PASS soldagem exata e tolerância
PASS contorno côncavo
PASS coordenada inválida
PASS índice inválido
PASS malha vazia rejeitada
PASS defeitos coloríveis
17 cenários mesh repair aprovados
12 verificações radiais aprovadas
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.2A

```text
=== PROGRAMA/web/test_bancada.cjs ===
8 testes aprovados
=== PROGRAMA/web/test_belt.cjs ===
11 verificações belt OK
=== PROGRAMA/web/test_collision.cjs ===
8 verificações collision OK
=== PROGRAMA/web/test_collision_shapes.cjs ===
12 verificações shapes OK
=== PROGRAMA/web/test_mesh_repair.cjs ===
PASS cubo fechado
PASS diagnóstico sem alteração
PASS duplicatas e degeneradas
PASS faces invertidas localmente
PASS casca invertida
PASS buraco desligado por padrão
PASS buraco plano fechado sem novos vértices
PASS limite de diâmetro
PASS contorno não plano recusado
PASS aresta não manifold reportada
PASS duas cascas tocando num vértice
PASS soldagem exata e tolerância
PASS contorno côncavo
PASS coordenada inválida
PASS índice inválido
PASS malha vazia rejeitada
PASS defeitos coloríveis
17 cenários mesh repair aprovados
=== PROGRAMA/web/test_multiaxis.cjs ===
PASS XYZ
PASS CoreXY
PASS Delta simetria
PASS Delta fora alcance
PASS Polar unwrap
PASS Polar centro
PASS SCARA FK
PASS SCARA fora alcance
PASS XYZAB zero
PASS XYZAB inclinação 90 B
PASS Rejeita AB inválido
PASS Velocidade por eixo
PASS Amostra singularidade interior
PASS Limites de eixo
PASS Tempo inválido
PASS Limite de amostragem
PASS Aceleração estimada
17 testes
=== PROGRAMA/web/test_radial.cjs ===
12 verificações radiais aprovadas
=== PROGRAMA/web/test_twin.cjs ===
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
=== DISTRIBUICAO/test_portal.cjs ===
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.2B

```text
--- PROGRAMA/web/test_bancada.cjs
8 testes aprovados
--- PROGRAMA/web/test_belt.cjs
11 verificações belt OK
--- PROGRAMA/web/test_collision.cjs
8 verificações collision OK
--- PROGRAMA/web/test_collision_shapes.cjs
12 verificações shapes OK
--- PROGRAMA/web/test_mesh_repair.cjs
PASS cubo fechado
PASS diagnóstico sem alteração
PASS duplicatas e degeneradas
PASS faces invertidas localmente
PASS casca invertida
PASS buraco desligado por padrão
PASS buraco plano fechado sem novos vértices
PASS limite de diâmetro
PASS contorno não plano recusado
PASS aresta não manifold reportada
PASS duas cascas tocando num vértice
PASS soldagem exata e tolerância
PASS contorno côncavo
PASS coordenada inválida
PASS índice inválido
PASS malha vazia rejeitada
PASS defeitos coloríveis
17 cenários mesh repair aprovados
--- PROGRAMA/web/test_multiaxis.cjs
PASS XYZ
PASS CoreXY
PASS Delta simetria
PASS Delta fora alcance
PASS Polar unwrap
PASS Polar centro
PASS SCARA FK
PASS SCARA fora alcance
PASS XYZAB zero
PASS XYZAB inclinação 90 B
PASS Rejeita AB inválido
PASS Velocidade por eixo
PASS Amostra singularidade interior
PASS Limites de eixo
PASS Tempo inválido
PASS Limite de amostragem
PASS Aceleração estimada
17 testes
--- PROGRAMA/web/test_radial.cjs
12 verificações radiais aprovadas
--- PROGRAMA/web/test_twin.cjs
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
--- DISTRIBUICAO/test_portal.cjs
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.2C.1

```text
8 testes aprovados
11 verificações belt OK
8 verificações collision OK
12 verificações shapes OK
PASS cubo fechado
PASS diagnóstico sem alteração
PASS duplicatas e degeneradas
PASS faces invertidas localmente
PASS casca invertida
PASS buraco desligado por padrão
PASS buraco plano fechado sem novos vértices
PASS limite de diâmetro
PASS contorno não plano recusado
PASS aresta não manifold reportada
PASS duas cascas tocando num vértice
PASS soldagem exata e tolerância
PASS contorno côncavo
PASS coordenada inválida
PASS índice inválido
PASS malha vazia rejeitada
PASS defeitos coloríveis
17 cenários mesh repair aprovados
PASS XYZ
PASS CoreXY
PASS Delta simetria
PASS Delta fora alcance
PASS Polar unwrap
PASS Polar centro
PASS SCARA FK
PASS SCARA fora alcance
PASS XYZAB zero
PASS XYZAB inclinação 90 B
PASS Rejeita AB inválido
PASS Velocidade por eixo
PASS Amostra singularidade interior
PASS Limites de eixo
PASS Tempo inválido
PASS Limite de amostragem
PASS Aceleração estimada
17 testes
12 verificações radiais aprovadas
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
9 verificações de plataforma OK

```

---

## Registro: TESTES_JS_3.2C

```text
--- PROGRAMA/web/test_bancada.cjs
8 testes aprovados
--- PROGRAMA/web/test_belt.cjs
11 verificações belt OK
--- PROGRAMA/web/test_collision.cjs
8 verificações collision OK
--- PROGRAMA/web/test_collision_shapes.cjs
12 verificações shapes OK
--- PROGRAMA/web/test_mesh_repair.cjs
PASS cubo fechado
PASS diagnóstico sem alteração
PASS duplicatas e degeneradas
PASS faces invertidas localmente
PASS casca invertida
PASS buraco desligado por padrão
PASS buraco plano fechado sem novos vértices
PASS limite de diâmetro
PASS contorno não plano recusado
PASS aresta não manifold reportada
PASS duas cascas tocando num vértice
PASS soldagem exata e tolerância
PASS contorno côncavo
PASS coordenada inválida
PASS índice inválido
PASS malha vazia rejeitada
PASS defeitos coloríveis
17 cenários mesh repair aprovados
--- PROGRAMA/web/test_multiaxis.cjs
PASS XYZ
PASS CoreXY
PASS Delta simetria
PASS Delta fora alcance
PASS Polar unwrap
PASS Polar centro
PASS SCARA FK
PASS SCARA fora alcance
PASS XYZAB zero
PASS XYZAB inclinação 90 B
PASS Rejeita AB inválido
PASS Velocidade por eixo
PASS Amostra singularidade interior
PASS Limites de eixo
PASS Tempo inválido
PASS Limite de amostragem
PASS Aceleração estimada
17 testes
--- PROGRAMA/web/test_radial.cjs
12 verificações radiais aprovadas
--- PROGRAMA/web/test_twin.cjs
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados
--- DISTRIBUICAO/test_portal.cjs
9 verificações de plataforma OK

```

---

## Registro: TESTES_PACOTE_3.2A

```text
PASS executável raiz é instalador PE
PASS payload incorporado íntegro, atualizado e com inicializador distinto
PASS arquivos GitHub na raiz
PASS executores BAT chamam instalador raiz
PASS checksums dos downloads

```

---

## Registro: TESTES_PACOTE_3.2B

```text
PASS executável raiz é instalador PE
PASS payload incorporado íntegro, atualizado e com inicializador distinto
PASS arquivos GitHub na raiz
PASS executores BAT chamam instalador raiz
PASS checksums dos downloads

```

---

## Registro: TESTES_PACOTE_3.2C.1

```text
PASS executável raiz é instalador PE
PASS payload incorporado íntegro, atualizado e com inicializador distinto
PASS arquivos GitHub na raiz
PASS executores BAT chamam instalador raiz
PASS checksums dos downloads

```

---

## Registro: TESTES_PACOTE_3.2C

```text
PASS executável raiz é instalador PE
PASS payload incorporado íntegro, atualizado e com inicializador distinto
PASS arquivos GitHub na raiz
PASS executores BAT chamam instalador raiz
PASS checksums dos downloads

```

---

## Registro: TESTES_PY_3.0C

```text
test_bad_index (test_autonomia.Geometry.test_bad_index) ... ok
test_contour (test_autonomia.Geometry.test_contour) ... ok
test_density_zero (test_autonomia.Geometry.test_density_zero) ... ok
test_hole (test_autonomia.Geometry.test_hole) ... ok
test_multiple (test_autonomia.Geometry.test_multiple) ... ok
test_nonfinite (test_autonomia.Geometry.test_nonfinite) ... ok
test_open (test_autonomia.Geometry.test_open) ... ok
test_outside (test_autonomia.Geometry.test_outside) ... ok
test_partial_layer (test_autonomia.Geometry.test_partial_layer) ... ok
test_preview (test_autonomia.Geometry.test_preview) ... ok
test_transform (test_autonomia.Geometry.test_transform) ... ok
test_server (test_autonomia.Integration.test_server) ... ok
test_bad_schema (test_autonomia.Management.test_bad_schema) ... ok
test_inventory (test_autonomia.Management.test_inventory) ... ok
test_plugin (test_autonomia.Management.test_plugin) ... ok
test_plugin_path (test_autonomia.Management.test_plugin_path) ... ok
test_save_restore (test_autonomia.Management.test_save_restore) ... ok
test_catalog (test_conhecimento.KnowledgeTest.test_catalog) ... ok
test_concurrency (test_conhecimento.KnowledgeTest.test_concurrency) ... ok
test_dup_evidence (test_conhecimento.KnowledgeTest.test_dup_evidence) ... ok
test_empty (test_conhecimento.KnowledgeTest.test_empty) ... ok
test_export (test_conhecimento.KnowledgeTest.test_export) ... ok
test_failed_experiment (test_conhecimento.KnowledgeTest.test_failed_experiment) ... ok
test_graph (test_conhecimento.KnowledgeTest.test_graph) ... ok
test_history (test_conhecimento.KnowledgeTest.test_history) ... ok
test_invalid_evidence (test_conhecimento.KnowledgeTest.test_invalid_evidence) ... ok
test_invalid_hypothesis (test_conhecimento.KnowledgeTest.test_invalid_hypothesis) ... ok
test_invalid_result (test_conhecimento.KnowledgeTest.test_invalid_result) ... ok
test_invalid_symptom (test_conhecimento.KnowledgeTest.test_invalid_symptom) ... ok
test_missing_outcome (test_conhecimento.KnowledgeTest.test_missing_outcome) ... ok
test_missing_printer (test_conhecimento.KnowledgeTest.test_missing_printer) ... ok
test_no_evidence (test_conhecimento.KnowledgeTest.test_no_evidence) ... ok
test_operational_event (test_conhecimento.KnowledgeTest.test_operational_event) ... ok
test_other_material (test_conhecimento.KnowledgeTest.test_other_material) ... ok
test_persistence (test_conhecimento.KnowledgeTest.test_persistence) ... ok
test_ranking (test_conhecimento.KnowledgeTest.test_ranking) ... ok
test_record (test_conhecimento.KnowledgeTest.test_record) ... ok
test_untested (test_conhecimento.KnowledgeTest.test_untested) ... ok
test_attempts (test_continuidade.Tests.test_attempts) ... ok
test_bad_schema (test_continuidade.Tests.test_bad_schema) ... ok
test_conflict (test_continuidade.Tests.test_conflict) ... ok
test_duplicate (test_continuidade.Tests.test_duplicate) ... ok
test_exchange (test_continuidade.Tests.test_exchange) ... ok
test_expiry (test_continuidade.Tests.test_expiry) ... ok
test_initial (test_continuidade.Tests.test_initial) ... ok
test_new_invalidates (test_continuidade.Tests.test_new_invalidates) ... ok
test_nonfinite (test_continuidade.Tests.test_nonfinite) ... ok
test_pin (test_continuidade.Tests.test_pin) ... ok
test_previous (test_continuidade.Tests.test_previous) ... ok
test_restart (test_continuidade.Tests.test_restart) ... ok
test_revoke (test_continuidade.Tests.test_revoke) ... ok
test_save (test_continuidade.Tests.test_save) ... ok
test_single_use (test_continuidade.Tests.test_single_use) ... ok
test_token_expiry (test_continuidade.Tests.test_token_expiry) ... ok
test_failure (test_frota_api.Tests.test_failure) ... ok
test_ip (test_frota_api.Tests.test_ip) ... ok
test_probe (test_frota_api.Tests.test_probe) ... ok
test_unsupported (test_frota_api.Tests.test_unsupported) ... ok

----------------------------------------------------------------------
Ran 58 tests in 0.179s

OK

```

---

## Registro: TESTES_PY_3.1A

```text
test_bad_index (test_autonomia.Geometry.test_bad_index) ... ok
test_contour (test_autonomia.Geometry.test_contour) ... ok
test_density_zero (test_autonomia.Geometry.test_density_zero) ... ok
test_hole (test_autonomia.Geometry.test_hole) ... ok
test_multiple (test_autonomia.Geometry.test_multiple) ... ok
test_nonfinite (test_autonomia.Geometry.test_nonfinite) ... ok
test_open (test_autonomia.Geometry.test_open) ... ok
test_outside (test_autonomia.Geometry.test_outside) ... ok
test_partial_layer (test_autonomia.Geometry.test_partial_layer) ... ok
test_preview (test_autonomia.Geometry.test_preview) ... ok
test_transform (test_autonomia.Geometry.test_transform) ... ok
test_server (test_autonomia.Integration.test_server) ... ok
test_bad_schema (test_autonomia.Management.test_bad_schema) ... ok
test_inventory (test_autonomia.Management.test_inventory) ... ok
test_plugin (test_autonomia.Management.test_plugin) ... ok
test_plugin_path (test_autonomia.Management.test_plugin_path) ... ok
test_save_restore (test_autonomia.Management.test_save_restore) ... ok
test_bad_params (test_avancado.Advanced.test_bad_params) ... ok
test_concave (test_avancado.Advanced.test_concave) ... ok
test_empty (test_avancado.Advanced.test_empty) ... ok
test_hole_and_island (test_avancado.Advanced.test_hole_and_island) ... ok
test_invalid (test_avancado.Advanced.test_invalid) ... ok
test_local_shelf (test_avancado.Advanced.test_local_shelf) ... ok
test_marker (test_avancado.Advanced.test_marker) ... ok
test_missing_dependency (test_avancado.Advanced.test_missing_dependency) ... ok
test_offset (test_avancado.Advanced.test_offset) ... ok
test_overlap (test_avancado.Advanced.test_overlap) ... ok
test_skins (test_avancado.Advanced.test_skins) ... ok
test_split (test_avancado.Advanced.test_split) ... ok
test_thin (test_avancado.Advanced.test_thin) ... ok
test_touching (test_avancado.Advanced.test_touching) ... ok
test_walls (test_avancado.Advanced.test_walls) ... ok
test_catalog (test_conhecimento.KnowledgeTest.test_catalog) ... ok
test_concurrency (test_conhecimento.KnowledgeTest.test_concurrency) ... ok
test_dup_evidence (test_conhecimento.KnowledgeTest.test_dup_evidence) ... ok
test_empty (test_conhecimento.KnowledgeTest.test_empty) ... ok
test_export (test_conhecimento.KnowledgeTest.test_export) ... ok
test_failed_experiment (test_conhecimento.KnowledgeTest.test_failed_experiment) ... ok
test_graph (test_conhecimento.KnowledgeTest.test_graph) ... ok
test_history (test_conhecimento.KnowledgeTest.test_history) ... ok
test_invalid_evidence (test_conhecimento.KnowledgeTest.test_invalid_evidence) ... ok
test_invalid_hypothesis (test_conhecimento.KnowledgeTest.test_invalid_hypothesis) ... ok
test_invalid_result (test_conhecimento.KnowledgeTest.test_invalid_result) ... ok
test_invalid_symptom (test_conhecimento.KnowledgeTest.test_invalid_symptom) ... ok
test_missing_outcome (test_conhecimento.KnowledgeTest.test_missing_outcome) ... ok
test_missing_printer (test_conhecimento.KnowledgeTest.test_missing_printer) ... ok
test_no_evidence (test_conhecimento.KnowledgeTest.test_no_evidence) ... ok
test_operational_event (test_conhecimento.KnowledgeTest.test_operational_event) ... ok
test_other_material (test_conhecimento.KnowledgeTest.test_other_material) ... ok
test_persistence (test_conhecimento.KnowledgeTest.test_persistence) ... ok
test_ranking (test_conhecimento.KnowledgeTest.test_ranking) ... ok
test_record (test_conhecimento.KnowledgeTest.test_record) ... ok
test_untested (test_conhecimento.KnowledgeTest.test_untested) ... ok
test_attempts (test_continuidade.Tests.test_attempts) ... ok
test_bad_schema (test_continuidade.Tests.test_bad_schema) ... ok
test_conflict (test_continuidade.Tests.test_conflict) ... ok
test_duplicate (test_continuidade.Tests.test_duplicate) ... ok
test_exchange (test_continuidade.Tests.test_exchange) ... ok
test_expiry (test_continuidade.Tests.test_expiry) ... ok
test_initial (test_continuidade.Tests.test_initial) ... ok
test_new_invalidates (test_continuidade.Tests.test_new_invalidates) ... ok
test_nonfinite (test_continuidade.Tests.test_nonfinite) ... ok
test_pin (test_continuidade.Tests.test_pin) ... ok
test_previous (test_continuidade.Tests.test_previous) ... ok
test_restart (test_continuidade.Tests.test_restart) ... ok
test_revoke (test_continuidade.Tests.test_revoke) ... ok
test_save (test_continuidade.Tests.test_save) ... ok
test_single_use (test_continuidade.Tests.test_single_use) ... ok
test_token_expiry (test_continuidade.Tests.test_token_expiry) ... ok
test_failure (test_frota_api.Tests.test_failure) ... ok
test_ip (test_frota_api.Tests.test_ip) ... ok
test_probe (test_frota_api.Tests.test_probe) ... ok
test_unsupported (test_frota_api.Tests.test_unsupported) ... ok

----------------------------------------------------------------------
Ran 73 tests in 0.370s

OK

```

---

## Registro: TESTES_PY_3.1B

```text
test_bad_index (test_autonomia.Geometry.test_bad_index) ... ok
test_contour (test_autonomia.Geometry.test_contour) ... ok
test_density_zero (test_autonomia.Geometry.test_density_zero) ... ok
test_hole (test_autonomia.Geometry.test_hole) ... ok
test_multiple (test_autonomia.Geometry.test_multiple) ... ok
test_nonfinite (test_autonomia.Geometry.test_nonfinite) ... ok
test_open (test_autonomia.Geometry.test_open) ... ok
test_outside (test_autonomia.Geometry.test_outside) ... ok
test_partial_layer (test_autonomia.Geometry.test_partial_layer) ... ok
test_preview (test_autonomia.Geometry.test_preview) ... ok
test_transform (test_autonomia.Geometry.test_transform) ... ok
test_server (test_autonomia.Integration.test_server) ... ok
test_bad_schema (test_autonomia.Management.test_bad_schema) ... ok
test_inventory (test_autonomia.Management.test_inventory) ... ok
test_plugin (test_autonomia.Management.test_plugin) ... ok
test_plugin_path (test_autonomia.Management.test_plugin_path) ... ok
test_save_restore (test_autonomia.Management.test_save_restore) ... ok
test_bad_params (test_avancado.Advanced.test_bad_params) ... ok
test_concave (test_avancado.Advanced.test_concave) ... ok
test_empty (test_avancado.Advanced.test_empty) ... ok
test_hole_and_island (test_avancado.Advanced.test_hole_and_island) ... ok
test_invalid (test_avancado.Advanced.test_invalid) ... ok
test_local_shelf (test_avancado.Advanced.test_local_shelf) ... ok
test_marker (test_avancado.Advanced.test_marker) ... ok
test_missing_dependency (test_avancado.Advanced.test_missing_dependency) ... ok
test_offset (test_avancado.Advanced.test_offset) ... ok
test_overlap (test_avancado.Advanced.test_overlap) ... ok
test_skins (test_avancado.Advanced.test_skins) ... ok
test_split (test_avancado.Advanced.test_split) ... ok
test_thin (test_avancado.Advanced.test_thin) ... ok
test_touching (test_avancado.Advanced.test_touching) ... ok
test_walls (test_avancado.Advanced.test_walls) ... ok
test_catalog (test_conhecimento.KnowledgeTest.test_catalog) ... ok
test_concurrency (test_conhecimento.KnowledgeTest.test_concurrency) ... ok
test_dup_evidence (test_conhecimento.KnowledgeTest.test_dup_evidence) ... ok
test_empty (test_conhecimento.KnowledgeTest.test_empty) ... ok
test_export (test_conhecimento.KnowledgeTest.test_export) ... ok
test_failed_experiment (test_conhecimento.KnowledgeTest.test_failed_experiment) ... ok
test_graph (test_conhecimento.KnowledgeTest.test_graph) ... ok
test_history (test_conhecimento.KnowledgeTest.test_history) ... ok
test_invalid_evidence (test_conhecimento.KnowledgeTest.test_invalid_evidence) ... ok
test_invalid_hypothesis (test_conhecimento.KnowledgeTest.test_invalid_hypothesis) ... ok
test_invalid_result (test_conhecimento.KnowledgeTest.test_invalid_result) ... ok
test_invalid_symptom (test_conhecimento.KnowledgeTest.test_invalid_symptom) ... ok
test_missing_outcome (test_conhecimento.KnowledgeTest.test_missing_outcome) ... ok
test_missing_printer (test_conhecimento.KnowledgeTest.test_missing_printer) ... ok
test_no_evidence (test_conhecimento.KnowledgeTest.test_no_evidence) ... ok
test_operational_event (test_conhecimento.KnowledgeTest.test_operational_event) ... ok
test_other_material (test_conhecimento.KnowledgeTest.test_other_material) ... ok
test_persistence (test_conhecimento.KnowledgeTest.test_persistence) ... ok
test_ranking (test_conhecimento.KnowledgeTest.test_ranking) ... ok
test_record (test_conhecimento.KnowledgeTest.test_record) ... ok
test_untested (test_conhecimento.KnowledgeTest.test_untested) ... ok
test_attempts (test_continuidade.Tests.test_attempts) ... ok
test_bad_schema (test_continuidade.Tests.test_bad_schema) ... ok
test_conflict (test_continuidade.Tests.test_conflict) ... ok
test_duplicate (test_continuidade.Tests.test_duplicate) ... ok
test_exchange (test_continuidade.Tests.test_exchange) ... ok
test_expiry (test_continuidade.Tests.test_expiry) ... ok
test_initial (test_continuidade.Tests.test_initial) ... ok
test_new_invalidates (test_continuidade.Tests.test_new_invalidates) ... ok
test_nonfinite (test_continuidade.Tests.test_nonfinite) ... ok
test_pin (test_continuidade.Tests.test_pin) ... ok
test_previous (test_continuidade.Tests.test_previous) ... ok
test_restart (test_continuidade.Tests.test_restart) ... ok
test_revoke (test_continuidade.Tests.test_revoke) ... ok
test_save (test_continuidade.Tests.test_save) ... ok
test_single_use (test_continuidade.Tests.test_single_use) ... ok
test_token_expiry (test_continuidade.Tests.test_token_expiry) ... ok
test_failure (test_frota_api.Tests.test_failure) ... ok
test_ip (test_frota_api.Tests.test_ip) ... ok
test_probe (test_frota_api.Tests.test_probe) ... ok
test_unsupported (test_frota_api.Tests.test_unsupported) ... ok
test_angle (test_suportes.Supports.test_angle) ... ok
test_area_bounds (test_suportes.Supports.test_area_bounds) ... ok
test_blocked (test_suportes.Supports.test_blocked) ... ok
test_branch_reduces_envelope (test_suportes.Supports.test_branch_reduces_envelope) ... ok
test_clearance (test_suportes.Supports.test_clearance) ... ok
test_connected (test_suportes.Supports.test_connected) ... ok
test_floating (test_suportes.Supports.test_floating) ... ok
test_gap_too_large (test_suportes.Supports.test_gap_too_large) ... ok
test_integration (test_suportes.Supports.test_integration) ... ok
test_interface_disabled (test_suportes.Supports.test_interface_disabled) ... ok
test_invalid (test_suportes.Supports.test_invalid) ... ok
test_invalid_density (test_suportes.Supports.test_invalid_density) ... ok
test_off (test_suportes.Supports.test_off) ... ok
test_vertical (test_suportes.Supports.test_vertical) ... ok

----------------------------------------------------------------------
Ran 87 tests in 0.357s

OK

```

---

## Registro: TESTES_PY_3.1C

```text
test_bad_index (test_autonomia.Geometry.test_bad_index) ... ok
test_contour (test_autonomia.Geometry.test_contour) ... ok
test_density_zero (test_autonomia.Geometry.test_density_zero) ... ok
test_hole (test_autonomia.Geometry.test_hole) ... ok
test_multiple (test_autonomia.Geometry.test_multiple) ... ok
test_nonfinite (test_autonomia.Geometry.test_nonfinite) ... ok
test_open (test_autonomia.Geometry.test_open) ... ok
test_outside (test_autonomia.Geometry.test_outside) ... ok
test_partial_layer (test_autonomia.Geometry.test_partial_layer) ... ok
test_preview (test_autonomia.Geometry.test_preview) ... ok
test_transform (test_autonomia.Geometry.test_transform) ... ok
test_server (test_autonomia.Integration.test_server) ... ok
test_bad_schema (test_autonomia.Management.test_bad_schema) ... ok
test_inventory (test_autonomia.Management.test_inventory) ... ok
test_plugin (test_autonomia.Management.test_plugin) ... ok
test_plugin_path (test_autonomia.Management.test_plugin_path) ... ok
test_save_restore (test_autonomia.Management.test_save_restore) ... ok
test_bad_params (test_avancado.Advanced.test_bad_params) ... ok
test_concave (test_avancado.Advanced.test_concave) ... ok
test_empty (test_avancado.Advanced.test_empty) ... ok
test_hole_and_island (test_avancado.Advanced.test_hole_and_island) ... ok
test_invalid (test_avancado.Advanced.test_invalid) ... ok
test_local_shelf (test_avancado.Advanced.test_local_shelf) ... ok
test_marker (test_avancado.Advanced.test_marker) ... ok
test_missing_dependency (test_avancado.Advanced.test_missing_dependency) ... ok
test_offset (test_avancado.Advanced.test_offset) ... ok
test_overlap (test_avancado.Advanced.test_overlap) ... ok
test_skins (test_avancado.Advanced.test_skins) ... ok
test_split (test_avancado.Advanced.test_split) ... ok
test_thin (test_avancado.Advanced.test_thin) ... ok
test_touching (test_avancado.Advanced.test_touching) ... ok
test_walls (test_avancado.Advanced.test_walls) ... ok
test_catalog (test_conhecimento.KnowledgeTest.test_catalog) ... ok
test_concurrency (test_conhecimento.KnowledgeTest.test_concurrency) ... ok
test_dup_evidence (test_conhecimento.KnowledgeTest.test_dup_evidence) ... ok
test_empty (test_conhecimento.KnowledgeTest.test_empty) ... ok
test_export (test_conhecimento.KnowledgeTest.test_export) ... ok
test_failed_experiment (test_conhecimento.KnowledgeTest.test_failed_experiment) ... ok
test_graph (test_conhecimento.KnowledgeTest.test_graph) ... ok
test_history (test_conhecimento.KnowledgeTest.test_history) ... ok
test_invalid_evidence (test_conhecimento.KnowledgeTest.test_invalid_evidence) ... ok
test_invalid_hypothesis (test_conhecimento.KnowledgeTest.test_invalid_hypothesis) ... ok
test_invalid_result (test_conhecimento.KnowledgeTest.test_invalid_result) ... ok
test_invalid_symptom (test_conhecimento.KnowledgeTest.test_invalid_symptom) ... ok
test_missing_outcome (test_conhecimento.KnowledgeTest.test_missing_outcome) ... ok
test_missing_printer (test_conhecimento.KnowledgeTest.test_missing_printer) ... ok
test_no_evidence (test_conhecimento.KnowledgeTest.test_no_evidence) ... ok
test_operational_event (test_conhecimento.KnowledgeTest.test_operational_event) ... ok
test_other_material (test_conhecimento.KnowledgeTest.test_other_material) ... ok
test_persistence (test_conhecimento.KnowledgeTest.test_persistence) ... ok
test_ranking (test_conhecimento.KnowledgeTest.test_ranking) ... ok
test_record (test_conhecimento.KnowledgeTest.test_record) ... ok
test_untested (test_conhecimento.KnowledgeTest.test_untested) ... ok
test_attempts (test_continuidade.Tests.test_attempts) ... ok
test_bad_schema (test_continuidade.Tests.test_bad_schema) ... ok
test_conflict (test_continuidade.Tests.test_conflict) ... ok
test_duplicate (test_continuidade.Tests.test_duplicate) ... ok
test_exchange (test_continuidade.Tests.test_exchange) ... ok
test_expiry (test_continuidade.Tests.test_expiry) ... ok
test_initial (test_continuidade.Tests.test_initial) ... ok
test_new_invalidates (test_continuidade.Tests.test_new_invalidates) ... ok
test_nonfinite (test_continuidade.Tests.test_nonfinite) ... ok
test_pin (test_continuidade.Tests.test_pin) ... ok
test_previous (test_continuidade.Tests.test_previous) ... ok
test_restart (test_continuidade.Tests.test_restart) ... ok
test_revoke (test_continuidade.Tests.test_revoke) ... ok
test_save (test_continuidade.Tests.test_save) ... ok
test_single_use (test_continuidade.Tests.test_single_use) ... ok
test_token_expiry (test_continuidade.Tests.test_token_expiry) ... ok
test_failure (test_frota_api.Tests.test_failure) ... ok
test_ip (test_frota_api.Tests.test_ip) ... ok
test_probe (test_frota_api.Tests.test_probe) ... ok
test_unsupported (test_frota_api.Tests.test_unsupported) ... ok
test_all_inside (test_preenchimentos.Infill.test_all_inside) ... ok
test_api_pattern (test_preenchimentos.Infill.test_api_pattern) ... ok
test_density_trend (test_preenchimentos.Infill.test_density_trend) ... ok
test_gyroid_field (test_preenchimentos.Infill.test_gyroid_field) ... ok
test_gyroid_z (test_preenchimentos.Infill.test_gyroid_z) ... ok
test_honeycomb_angles (test_preenchimentos.Infill.test_honeycomb_angles) ... ok
test_invalid (test_preenchimentos.Infill.test_invalid) ... ok
test_limit (test_preenchimentos.Infill.test_limit) ... ok
test_no_duplicate_honeycomb (test_preenchimentos.Infill.test_no_duplicate_honeycomb) ... ok
test_profile_and_fallback (test_preenchimentos.Infill.test_profile_and_fallback) ... ok
test_solid (test_preenchimentos.Infill.test_solid) ... ok
test_unique_patterns (test_preenchimentos.Infill.test_unique_patterns) ... ok
test_voronoi_seed (test_preenchimentos.Infill.test_voronoi_seed) ... ok
test_zero (test_preenchimentos.Infill.test_zero) ... ok
test_angle (test_suportes.Supports.test_angle) ... ok
test_area_bounds (test_suportes.Supports.test_area_bounds) ... ok
test_blocked (test_suportes.Supports.test_blocked) ... ok
test_branch_reduces_envelope (test_suportes.Supports.test_branch_reduces_envelope) ... ok
test_clearance (test_suportes.Supports.test_clearance) ... ok
test_connected (test_suportes.Supports.test_connected) ... ok
test_floating (test_suportes.Supports.test_floating) ... ok
test_gap_too_large (test_suportes.Supports.test_gap_too_large) ... ok
test_integration (test_suportes.Supports.test_integration) ... ok
test_interface_disabled (test_suportes.Supports.test_interface_disabled) ... ok
test_invalid (test_suportes.Supports.test_invalid) ... ok
test_invalid_density (test_suportes.Supports.test_invalid_density) ... ok
test_off (test_suportes.Supports.test_off) ... ok
test_vertical (test_suportes.Supports.test_vertical) ... ok

----------------------------------------------------------------------
Ran 101 tests in 1.183s

OK

```

---

## Registro: TESTES_PY_3.1D

```text
...................................................................................................................
----------------------------------------------------------------------
Ran 115 tests in 1.075s

OK

```

---

## Registro: TESTES_PY_3.1E

```text
/opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
/opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
----------------------------------------------------------------------
Ran 120 tests in 1.191s

OK

```

---

## Registro: TESTES_PY_3.2A

```text
test_bad_index (test_autonomia.Geometry.test_bad_index) ... ok
test_contour (test_autonomia.Geometry.test_contour) ... ok
test_density_zero (test_autonomia.Geometry.test_density_zero) ... ok
test_hole (test_autonomia.Geometry.test_hole) ... ok
test_multiple (test_autonomia.Geometry.test_multiple) ... ok
test_nonfinite (test_autonomia.Geometry.test_nonfinite) ... ok
test_open (test_autonomia.Geometry.test_open) ... ok
test_outside (test_autonomia.Geometry.test_outside) ... ok
test_partial_layer (test_autonomia.Geometry.test_partial_layer) ... ok
test_preview (test_autonomia.Geometry.test_preview) ... ok
test_transform (test_autonomia.Geometry.test_transform) ... ok
test_server (test_autonomia.Integration.test_server) ... ok
test_bad_schema (test_autonomia.Management.test_bad_schema) ... ok
test_inventory (test_autonomia.Management.test_inventory) ... ok
test_plugin (test_autonomia.Management.test_plugin) ... ok
test_plugin_path (test_autonomia.Management.test_plugin_path) ... ok
test_save_restore (test_autonomia.Management.test_save_restore) ... ok
test_bad_params (test_avancado.Advanced.test_bad_params) ... ok
test_concave (test_avancado.Advanced.test_concave) ... ok
test_empty (test_avancado.Advanced.test_empty) ... ok
test_hole_and_island (test_avancado.Advanced.test_hole_and_island) ... ok
test_invalid (test_avancado.Advanced.test_invalid) ... ok
test_local_shelf (test_avancado.Advanced.test_local_shelf) ... ok
test_marker (test_avancado.Advanced.test_marker) ... ok
test_missing_dependency (test_avancado.Advanced.test_missing_dependency) ... ok
test_offset (test_avancado.Advanced.test_offset) ... ok
test_overlap (test_avancado.Advanced.test_overlap) ... ok
test_skins (test_avancado.Advanced.test_skins) ... ok
test_split (test_avancado.Advanced.test_split) ... ok
test_thin (test_avancado.Advanced.test_thin) ... ok
test_touching (test_avancado.Advanced.test_touching) ... ok
test_walls (test_avancado.Advanced.test_walls) ... ok
test_catalog (test_conhecimento.KnowledgeTest.test_catalog) ... ok
test_concurrency (test_conhecimento.KnowledgeTest.test_concurrency) ... ok
test_dup_evidence (test_conhecimento.KnowledgeTest.test_dup_evidence) ... ok
test_empty (test_conhecimento.KnowledgeTest.test_empty) ... ok
test_export (test_conhecimento.KnowledgeTest.test_export) ... ok
test_failed_experiment (test_conhecimento.KnowledgeTest.test_failed_experiment) ... ok
test_graph (test_conhecimento.KnowledgeTest.test_graph) ... ok
test_history (test_conhecimento.KnowledgeTest.test_history) ... ok
test_invalid_evidence (test_conhecimento.KnowledgeTest.test_invalid_evidence) ... ok
test_invalid_hypothesis (test_conhecimento.KnowledgeTest.test_invalid_hypothesis) ... ok
test_invalid_result (test_conhecimento.KnowledgeTest.test_invalid_result) ... ok
test_invalid_symptom (test_conhecimento.KnowledgeTest.test_invalid_symptom) ... ok
test_missing_outcome (test_conhecimento.KnowledgeTest.test_missing_outcome) ... ok
test_missing_printer (test_conhecimento.KnowledgeTest.test_missing_printer) ... ok
test_no_evidence (test_conhecimento.KnowledgeTest.test_no_evidence) ... ok
test_operational_event (test_conhecimento.KnowledgeTest.test_operational_event) ... ok
test_other_material (test_conhecimento.KnowledgeTest.test_other_material) ... ok
test_persistence (test_conhecimento.KnowledgeTest.test_persistence) ... ok
test_ranking (test_conhecimento.KnowledgeTest.test_ranking) ... ok
test_record (test_conhecimento.KnowledgeTest.test_record) ... ok
test_untested (test_conhecimento.KnowledgeTest.test_untested) ... ok
test_attempts (test_continuidade.Tests.test_attempts) ... ok
test_bad_schema (test_continuidade.Tests.test_bad_schema) ... ok
test_conflict (test_continuidade.Tests.test_conflict) ... ok
test_duplicate (test_continuidade.Tests.test_duplicate) ... ok
test_exchange (test_continuidade.Tests.test_exchange) ... ok
test_expiry (test_continuidade.Tests.test_expiry) ... ok
test_initial (test_continuidade.Tests.test_initial) ... ok
test_new_invalidates (test_continuidade.Tests.test_new_invalidates) ... ok
test_nonfinite (test_continuidade.Tests.test_nonfinite) ... ok
test_pin (test_continuidade.Tests.test_pin) ... ok
test_previous (test_continuidade.Tests.test_previous) ... ok
test_restart (test_continuidade.Tests.test_restart) ... ok
test_revoke (test_continuidade.Tests.test_revoke) ... ok
test_save (test_continuidade.Tests.test_save) ... ok
test_single_use (test_continuidade.Tests.test_single_use) ... ok
test_token_expiry (test_continuidade.Tests.test_token_expiry) ... ok
test_failure (test_frota_api.Tests.test_failure) ... ok
test_ip (test_frota_api.Tests.test_ip) ... ok
test_probe (test_frota_api.Tests.test_probe) ... ok
test_unsupported (test_frota_api.Tests.test_unsupported) ... ok
test_all_inside (test_preenchimentos.Infill.test_all_inside) ... ok
test_api_pattern (test_preenchimentos.Infill.test_api_pattern) ... ok
test_density_trend (test_preenchimentos.Infill.test_density_trend) ... ok
test_gyroid_field (test_preenchimentos.Infill.test_gyroid_field) ... ok
test_gyroid_z (test_preenchimentos.Infill.test_gyroid_z) ... ok
test_honeycomb_angles (test_preenchimentos.Infill.test_honeycomb_angles) ... ok
test_invalid (test_preenchimentos.Infill.test_invalid) ... ok
test_limit (test_preenchimentos.Infill.test_limit) ... ok
test_no_duplicate_honeycomb (test_preenchimentos.Infill.test_no_duplicate_honeycomb) ... ok
test_profile_and_fallback (test_preenchimentos.Infill.test_profile_and_fallback) ... ok
test_solid (test_preenchimentos.Infill.test_solid) ... ok
test_unique_patterns (test_preenchimentos.Infill.test_unique_patterns) ... ok
test_voronoi_seed (test_preenchimentos.Infill.test_voronoi_seed) ... ok
test_zero (test_preenchimentos.Infill.test_zero) ... ok
test_bad_bounds (test_regioes.Regions.test_bad_bounds) ... ok
test_bad_pattern (test_regioes.Regions.test_bad_pattern) ... ok
test_bad_point (test_regioes.Regions.test_bad_point) ... ok
test_crossed_polygon (test_regioes.Regions.test_crossed_polygon) ... ok
test_custom_clip (test_regioes.Regions.test_custom_clip) ... ok
test_custom_repeated (test_regioes.Regions.test_custom_repeated) ... ok
test_directional (test_regioes.Regions.test_directional) ... ok
test_ellipse (test_regioes.Regions.test_ellipse) ... /opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
ok
test_full (test_regioes.Regions.test_full) ... ok
test_global_custom (test_regioes.Regions.test_global_custom) ... ok
test_integration (test_regioes.Regions.test_integration) ... ok
test_metrics (test_regioes.Regions.test_metrics) ... ok
test_partition (test_regioes.Regions.test_partition) ... ok
test_polygon_concave (test_regioes.Regions.test_polygon_concave) ... ok
test_polygon_outside (test_regioes.Regions.test_polygon_outside) ... ok
test_polygon_with_ellipse_priority (test_regioes.Regions.test_polygon_with_ellipse_priority) ... /opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
ok
test_priority (test_regioes.Regions.test_priority) ... ok
test_z (test_regioes.Regions.test_z) ... ok
test_zero (test_regioes.Regions.test_zero) ... ok
test_angle (test_suportes.Supports.test_angle) ... ok
test_area_bounds (test_suportes.Supports.test_area_bounds) ... ok
test_blocked (test_suportes.Supports.test_blocked) ... ok
test_branch_reduces_envelope (test_suportes.Supports.test_branch_reduces_envelope) ... ok
test_clearance (test_suportes.Supports.test_clearance) ... ok
test_connected (test_suportes.Supports.test_connected) ... ok
test_floating (test_suportes.Supports.test_floating) ... ok
test_gap_too_large (test_suportes.Supports.test_gap_too_large) ... ok
test_integration (test_suportes.Supports.test_integration) ... ok
test_interface_disabled (test_suportes.Supports.test_interface_disabled) ... ok
test_invalid (test_suportes.Supports.test_invalid) ... ok
test_invalid_density (test_suportes.Supports.test_invalid_density) ... ok
test_off (test_suportes.Supports.test_off) ... ok
test_vertical (test_suportes.Supports.test_vertical) ... ok

----------------------------------------------------------------------
Ran 120 tests in 1.168s

OK

```

---

## Registro: TESTES_PY_3.2B

```text
test_bad_index (test_autonomia.Geometry.test_bad_index) ... ok
test_contour (test_autonomia.Geometry.test_contour) ... ok
test_density_zero (test_autonomia.Geometry.test_density_zero) ... ok
test_hole (test_autonomia.Geometry.test_hole) ... ok
test_multiple (test_autonomia.Geometry.test_multiple) ... ok
test_nonfinite (test_autonomia.Geometry.test_nonfinite) ... ok
test_open (test_autonomia.Geometry.test_open) ... ok
test_outside (test_autonomia.Geometry.test_outside) ... ok
test_partial_layer (test_autonomia.Geometry.test_partial_layer) ... ok
test_preview (test_autonomia.Geometry.test_preview) ... ok
test_transform (test_autonomia.Geometry.test_transform) ... ok
test_server (test_autonomia.Integration.test_server) ... ok
test_bad_schema (test_autonomia.Management.test_bad_schema) ... ok
test_inventory (test_autonomia.Management.test_inventory) ... ok
test_plugin (test_autonomia.Management.test_plugin) ... ok
test_plugin_path (test_autonomia.Management.test_plugin_path) ... ok
test_save_restore (test_autonomia.Management.test_save_restore) ... ok
test_bad_params (test_avancado.Advanced.test_bad_params) ... ok
test_concave (test_avancado.Advanced.test_concave) ... ok
test_empty (test_avancado.Advanced.test_empty) ... ok
test_hole_and_island (test_avancado.Advanced.test_hole_and_island) ... ok
test_invalid (test_avancado.Advanced.test_invalid) ... ok
test_local_shelf (test_avancado.Advanced.test_local_shelf) ... ok
test_marker (test_avancado.Advanced.test_marker) ... ok
test_missing_dependency (test_avancado.Advanced.test_missing_dependency) ... ok
test_offset (test_avancado.Advanced.test_offset) ... ok
test_overlap (test_avancado.Advanced.test_overlap) ... ok
test_skins (test_avancado.Advanced.test_skins) ... ok
test_split (test_avancado.Advanced.test_split) ... ok
test_thin (test_avancado.Advanced.test_thin) ... ok
test_touching (test_avancado.Advanced.test_touching) ... ok
test_walls (test_avancado.Advanced.test_walls) ... ok
test_catalog (test_conhecimento.KnowledgeTest.test_catalog) ... ok
test_concurrency (test_conhecimento.KnowledgeTest.test_concurrency) ... ok
test_dup_evidence (test_conhecimento.KnowledgeTest.test_dup_evidence) ... ok
test_empty (test_conhecimento.KnowledgeTest.test_empty) ... ok
test_export (test_conhecimento.KnowledgeTest.test_export) ... ok
test_failed_experiment (test_conhecimento.KnowledgeTest.test_failed_experiment) ... ok
test_graph (test_conhecimento.KnowledgeTest.test_graph) ... ok
test_history (test_conhecimento.KnowledgeTest.test_history) ... ok
test_invalid_evidence (test_conhecimento.KnowledgeTest.test_invalid_evidence) ... ok
test_invalid_hypothesis (test_conhecimento.KnowledgeTest.test_invalid_hypothesis) ... ok
test_invalid_result (test_conhecimento.KnowledgeTest.test_invalid_result) ... ok
test_invalid_symptom (test_conhecimento.KnowledgeTest.test_invalid_symptom) ... ok
test_missing_outcome (test_conhecimento.KnowledgeTest.test_missing_outcome) ... ok
test_missing_printer (test_conhecimento.KnowledgeTest.test_missing_printer) ... ok
test_no_evidence (test_conhecimento.KnowledgeTest.test_no_evidence) ... ok
test_operational_event (test_conhecimento.KnowledgeTest.test_operational_event) ... ok
test_other_material (test_conhecimento.KnowledgeTest.test_other_material) ... ok
test_persistence (test_conhecimento.KnowledgeTest.test_persistence) ... ok
test_ranking (test_conhecimento.KnowledgeTest.test_ranking) ... ok
test_record (test_conhecimento.KnowledgeTest.test_record) ... ok
test_untested (test_conhecimento.KnowledgeTest.test_untested) ... ok
test_attempts (test_continuidade.Tests.test_attempts) ... ok
test_bad_schema (test_continuidade.Tests.test_bad_schema) ... ok
test_conflict (test_continuidade.Tests.test_conflict) ... ok
test_duplicate (test_continuidade.Tests.test_duplicate) ... ok
test_exchange (test_continuidade.Tests.test_exchange) ... ok
test_expiry (test_continuidade.Tests.test_expiry) ... ok
test_initial (test_continuidade.Tests.test_initial) ... ok
test_new_invalidates (test_continuidade.Tests.test_new_invalidates) ... ok
test_nonfinite (test_continuidade.Tests.test_nonfinite) ... ok
test_pin (test_continuidade.Tests.test_pin) ... ok
test_previous (test_continuidade.Tests.test_previous) ... ok
test_restart (test_continuidade.Tests.test_restart) ... ok
test_revoke (test_continuidade.Tests.test_revoke) ... ok
test_save (test_continuidade.Tests.test_save) ... ok
test_single_use (test_continuidade.Tests.test_single_use) ... ok
test_token_expiry (test_continuidade.Tests.test_token_expiry) ... ok
test_failure (test_frota_api.Tests.test_failure) ... ok
test_ip (test_frota_api.Tests.test_ip) ... ok
test_probe (test_frota_api.Tests.test_probe) ... ok
test_unsupported (test_frota_api.Tests.test_unsupported) ... ok
test_all_inside (test_preenchimentos.Infill.test_all_inside) ... ok
test_api_pattern (test_preenchimentos.Infill.test_api_pattern) ... ok
test_density_trend (test_preenchimentos.Infill.test_density_trend) ... ok
test_gyroid_field (test_preenchimentos.Infill.test_gyroid_field) ... ok
test_gyroid_z (test_preenchimentos.Infill.test_gyroid_z) ... ok
test_honeycomb_angles (test_preenchimentos.Infill.test_honeycomb_angles) ... ok
test_invalid (test_preenchimentos.Infill.test_invalid) ... ok
test_limit (test_preenchimentos.Infill.test_limit) ... ok
test_no_duplicate_honeycomb (test_preenchimentos.Infill.test_no_duplicate_honeycomb) ... ok
test_profile_and_fallback (test_preenchimentos.Infill.test_profile_and_fallback) ... ok
test_solid (test_preenchimentos.Infill.test_solid) ... ok
test_unique_patterns (test_preenchimentos.Infill.test_unique_patterns) ... ok
test_voronoi_seed (test_preenchimentos.Infill.test_voronoi_seed) ... ok
test_zero (test_preenchimentos.Infill.test_zero) ... ok
test_bad_bounds (test_regioes.Regions.test_bad_bounds) ... ok
test_bad_pattern (test_regioes.Regions.test_bad_pattern) ... ok
test_bad_point (test_regioes.Regions.test_bad_point) ... ok
test_crossed_polygon (test_regioes.Regions.test_crossed_polygon) ... ok
test_custom_clip (test_regioes.Regions.test_custom_clip) ... ok
test_custom_repeated (test_regioes.Regions.test_custom_repeated) ... ok
test_directional (test_regioes.Regions.test_directional) ... ok
test_ellipse (test_regioes.Regions.test_ellipse) ... /opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
ok
test_full (test_regioes.Regions.test_full) ... ok
test_global_custom (test_regioes.Regions.test_global_custom) ... ok
test_integration (test_regioes.Regions.test_integration) ... ok
test_metrics (test_regioes.Regions.test_metrics) ... ok
test_partition (test_regioes.Regions.test_partition) ... ok
test_polygon_concave (test_regioes.Regions.test_polygon_concave) ... ok
test_polygon_outside (test_regioes.Regions.test_polygon_outside) ... ok
test_polygon_with_ellipse_priority (test_regioes.Regions.test_polygon_with_ellipse_priority) ... /opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
ok
test_priority (test_regioes.Regions.test_priority) ... ok
test_z (test_regioes.Regions.test_z) ... ok
test_zero (test_regioes.Regions.test_zero) ... ok
test_bad_values (test_sensores.TestSensors.test_bad_values) ... ok
test_block (test_sensores.TestSensors.test_block) ... ok
test_cal (test_sensores.TestSensors.test_cal) ... ok
test_cal_invalid (test_sensores.TestSensors.test_cal_invalid) ... ok
test_cal_warnings (test_sensores.TestSensors.test_cal_warnings) ... ok
test_failure (test_sensores.TestSensors.test_failure) ... ok
test_fallback (test_sensores.TestSensors.test_fallback) ... ok
test_missing (test_sensores.TestSensors.test_missing) ... ok
test_moon (test_sensores.TestSensors.test_moon) ... ok
test_octo (test_sensores.TestSensors.test_octo) ... ok
test_prusa (test_sensores.TestSensors.test_prusa) ... ok
test_query_allowlist (test_sensores.TestSensors.test_query_allowlist) ... ok
test_angle (test_suportes.Supports.test_angle) ... ok
test_area_bounds (test_suportes.Supports.test_area_bounds) ... ok
test_blocked (test_suportes.Supports.test_blocked) ... ok
test_branch_reduces_envelope (test_suportes.Supports.test_branch_reduces_envelope) ... ok
test_clearance (test_suportes.Supports.test_clearance) ... ok
test_connected (test_suportes.Supports.test_connected) ... ok
test_floating (test_suportes.Supports.test_floating) ... ok
test_gap_too_large (test_suportes.Supports.test_gap_too_large) ... ok
test_integration (test_suportes.Supports.test_integration) ... ok
test_interface_disabled (test_suportes.Supports.test_interface_disabled) ... ok
test_invalid (test_suportes.Supports.test_invalid) ... ok
test_invalid_density (test_suportes.Supports.test_invalid_density) ... ok
test_off (test_suportes.Supports.test_off) ... ok
test_vertical (test_suportes.Supports.test_vertical) ... ok

----------------------------------------------------------------------
Ran 132 tests in 1.028s

OK

```

---

## Registro: TESTES_PY_3.2C.1

```text
.................................................................................................../opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
......../opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
..............................
----------------------------------------------------------------------
Ran 137 tests in 1.058s

OK

```

---

## Registro: TESTES_PY_3.2C

```text
test_bad_index (test_autonomia.Geometry.test_bad_index) ... ok
test_contour (test_autonomia.Geometry.test_contour) ... ok
test_density_zero (test_autonomia.Geometry.test_density_zero) ... ok
test_hole (test_autonomia.Geometry.test_hole) ... ok
test_multiple (test_autonomia.Geometry.test_multiple) ... ok
test_nonfinite (test_autonomia.Geometry.test_nonfinite) ... ok
test_open (test_autonomia.Geometry.test_open) ... ok
test_outside (test_autonomia.Geometry.test_outside) ... ok
test_partial_layer (test_autonomia.Geometry.test_partial_layer) ... ok
test_preview (test_autonomia.Geometry.test_preview) ... ok
test_transform (test_autonomia.Geometry.test_transform) ... ok
test_server (test_autonomia.Integration.test_server) ... ok
test_bad_schema (test_autonomia.Management.test_bad_schema) ... ok
test_inventory (test_autonomia.Management.test_inventory) ... ok
test_plugin (test_autonomia.Management.test_plugin) ... ok
test_plugin_path (test_autonomia.Management.test_plugin_path) ... ok
test_save_restore (test_autonomia.Management.test_save_restore) ... ok
test_bad_params (test_avancado.Advanced.test_bad_params) ... ok
test_concave (test_avancado.Advanced.test_concave) ... ok
test_empty (test_avancado.Advanced.test_empty) ... ok
test_hole_and_island (test_avancado.Advanced.test_hole_and_island) ... ok
test_invalid (test_avancado.Advanced.test_invalid) ... ok
test_local_shelf (test_avancado.Advanced.test_local_shelf) ... ok
test_marker (test_avancado.Advanced.test_marker) ... ok
test_missing_dependency (test_avancado.Advanced.test_missing_dependency) ... ok
test_offset (test_avancado.Advanced.test_offset) ... ok
test_overlap (test_avancado.Advanced.test_overlap) ... ok
test_skins (test_avancado.Advanced.test_skins) ... ok
test_split (test_avancado.Advanced.test_split) ... ok
test_thin (test_avancado.Advanced.test_thin) ... ok
test_touching (test_avancado.Advanced.test_touching) ... ok
test_walls (test_avancado.Advanced.test_walls) ... ok
test_catalog (test_conhecimento.KnowledgeTest.test_catalog) ... ok
test_concurrency (test_conhecimento.KnowledgeTest.test_concurrency) ... ok
test_dup_evidence (test_conhecimento.KnowledgeTest.test_dup_evidence) ... ok
test_empty (test_conhecimento.KnowledgeTest.test_empty) ... ok
test_export (test_conhecimento.KnowledgeTest.test_export) ... ok
test_failed_experiment (test_conhecimento.KnowledgeTest.test_failed_experiment) ... ok
test_graph (test_conhecimento.KnowledgeTest.test_graph) ... ok
test_history (test_conhecimento.KnowledgeTest.test_history) ... ok
test_invalid_evidence (test_conhecimento.KnowledgeTest.test_invalid_evidence) ... ok
test_invalid_hypothesis (test_conhecimento.KnowledgeTest.test_invalid_hypothesis) ... ok
test_invalid_result (test_conhecimento.KnowledgeTest.test_invalid_result) ... ok
test_invalid_symptom (test_conhecimento.KnowledgeTest.test_invalid_symptom) ... ok
test_missing_outcome (test_conhecimento.KnowledgeTest.test_missing_outcome) ... ok
test_missing_printer (test_conhecimento.KnowledgeTest.test_missing_printer) ... ok
test_no_evidence (test_conhecimento.KnowledgeTest.test_no_evidence) ... ok
test_operational_event (test_conhecimento.KnowledgeTest.test_operational_event) ... ok
test_other_material (test_conhecimento.KnowledgeTest.test_other_material) ... ok
test_persistence (test_conhecimento.KnowledgeTest.test_persistence) ... ok
test_ranking (test_conhecimento.KnowledgeTest.test_ranking) ... ok
test_record (test_conhecimento.KnowledgeTest.test_record) ... ok
test_untested (test_conhecimento.KnowledgeTest.test_untested) ... ok
test_attempts (test_continuidade.Tests.test_attempts) ... ok
test_bad_schema (test_continuidade.Tests.test_bad_schema) ... ok
test_conflict (test_continuidade.Tests.test_conflict) ... ok
test_duplicate (test_continuidade.Tests.test_duplicate) ... ok
test_exchange (test_continuidade.Tests.test_exchange) ... ok
test_expiry (test_continuidade.Tests.test_expiry) ... ok
test_initial (test_continuidade.Tests.test_initial) ... ok
test_new_invalidates (test_continuidade.Tests.test_new_invalidates) ... ok
test_nonfinite (test_continuidade.Tests.test_nonfinite) ... ok
test_pin (test_continuidade.Tests.test_pin) ... ok
test_previous (test_continuidade.Tests.test_previous) ... ok
test_restart (test_continuidade.Tests.test_restart) ... ok
test_revoke (test_continuidade.Tests.test_revoke) ... ok
test_save (test_continuidade.Tests.test_save) ... ok
test_single_use (test_continuidade.Tests.test_single_use) ... ok
test_token_expiry (test_continuidade.Tests.test_token_expiry) ... ok
test_bad_response (test_desktop.DesktopContract.test_bad_response) ... ok
test_expected_state (test_desktop.DesktopContract.test_expected_state) ... ok
test_old_version (test_desktop.DesktopContract.test_old_version) ... ok
test_profile_separate (test_desktop.DesktopContract.test_profile_separate) ... ok
test_wrong_service (test_desktop.DesktopContract.test_wrong_service) ... ok
test_failure (test_frota_api.Tests.test_failure) ... ok
test_ip (test_frota_api.Tests.test_ip) ... ok
test_probe (test_frota_api.Tests.test_probe) ... ok
test_unsupported (test_frota_api.Tests.test_unsupported) ... ok
test_all_inside (test_preenchimentos.Infill.test_all_inside) ... ok
test_api_pattern (test_preenchimentos.Infill.test_api_pattern) ... ok
test_density_trend (test_preenchimentos.Infill.test_density_trend) ... ok
test_gyroid_field (test_preenchimentos.Infill.test_gyroid_field) ... ok
test_gyroid_z (test_preenchimentos.Infill.test_gyroid_z) ... ok
test_honeycomb_angles (test_preenchimentos.Infill.test_honeycomb_angles) ... ok
test_invalid (test_preenchimentos.Infill.test_invalid) ... ok
test_limit (test_preenchimentos.Infill.test_limit) ... ok
test_no_duplicate_honeycomb (test_preenchimentos.Infill.test_no_duplicate_honeycomb) ... ok
test_profile_and_fallback (test_preenchimentos.Infill.test_profile_and_fallback) ... ok
test_solid (test_preenchimentos.Infill.test_solid) ... ok
test_unique_patterns (test_preenchimentos.Infill.test_unique_patterns) ... ok
test_voronoi_seed (test_preenchimentos.Infill.test_voronoi_seed) ... ok
test_zero (test_preenchimentos.Infill.test_zero) ... ok
test_bad_bounds (test_regioes.Regions.test_bad_bounds) ... ok
test_bad_pattern (test_regioes.Regions.test_bad_pattern) ... ok
test_bad_point (test_regioes.Regions.test_bad_point) ... ok
test_crossed_polygon (test_regioes.Regions.test_crossed_polygon) ... ok
test_custom_clip (test_regioes.Regions.test_custom_clip) ... ok
test_custom_repeated (test_regioes.Regions.test_custom_repeated) ... ok
test_directional (test_regioes.Regions.test_directional) ... ok
test_ellipse (test_regioes.Regions.test_ellipse) ... /opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
ok
test_full (test_regioes.Regions.test_full) ... ok
test_global_custom (test_regioes.Regions.test_global_custom) ... ok
test_integration (test_regioes.Regions.test_integration) ... ok
test_metrics (test_regioes.Regions.test_metrics) ... ok
test_partition (test_regioes.Regions.test_partition) ... ok
test_polygon_concave (test_regioes.Regions.test_polygon_concave) ... ok
test_polygon_outside (test_regioes.Regions.test_polygon_outside) ... ok
test_polygon_with_ellipse_priority (test_regioes.Regions.test_polygon_with_ellipse_priority) ... /opt/pyvenv/lib/python3.13/site-packages/shapely/decorators.py:173: DeprecationWarning: The 'resolution' argument is deprecated. Use 'quad_segs' instead
  result = func(*args, **kwargs)
ok
test_priority (test_regioes.Regions.test_priority) ... ok
test_z (test_regioes.Regions.test_z) ... ok
test_zero (test_regioes.Regions.test_zero) ... ok
test_bad_values (test_sensores.TestSensors.test_bad_values) ... ok
test_block (test_sensores.TestSensors.test_block) ... ok
test_cal (test_sensores.TestSensors.test_cal) ... ok
test_cal_invalid (test_sensores.TestSensors.test_cal_invalid) ... ok
test_cal_warnings (test_sensores.TestSensors.test_cal_warnings) ... ok
test_failure (test_sensores.TestSensors.test_failure) ... ok
test_fallback (test_sensores.TestSensors.test_fallback) ... ok
test_missing (test_sensores.TestSensors.test_missing) ... ok
test_moon (test_sensores.TestSensors.test_moon) ... ok
test_octo (test_sensores.TestSensors.test_octo) ... ok
test_prusa (test_sensores.TestSensors.test_prusa) ... ok
test_query_allowlist (test_sensores.TestSensors.test_query_allowlist) ... ok
test_angle (test_suportes.Supports.test_angle) ... ok
test_area_bounds (test_suportes.Supports.test_area_bounds) ... ok
test_blocked (test_suportes.Supports.test_blocked) ... ok
test_branch_reduces_envelope (test_suportes.Supports.test_branch_reduces_envelope) ... ok
test_clearance (test_suportes.Supports.test_clearance) ... ok
test_connected (test_suportes.Supports.test_connected) ... ok
test_floating (test_suportes.Supports.test_floating) ... ok
test_gap_too_large (test_suportes.Supports.test_gap_too_large) ... ok
test_integration (test_suportes.Supports.test_integration) ... ok
test_interface_disabled (test_suportes.Supports.test_interface_disabled) ... ok
test_invalid (test_suportes.Supports.test_invalid) ... ok
test_invalid_density (test_suportes.Supports.test_invalid_density) ... ok
test_off (test_suportes.Supports.test_off) ... ok
test_vertical (test_suportes.Supports.test_vertical) ... ok

----------------------------------------------------------------------
Ran 137 tests in 1.559s

OK

```

---

## Registro: TESTE_AUTONOMIA_3.0A

```text
test_bad_index (__main__.Geometry.test_bad_index) ... ok
test_contour (__main__.Geometry.test_contour) ... ok
test_density_zero (__main__.Geometry.test_density_zero) ... ok
test_hole (__main__.Geometry.test_hole) ... ok
test_multiple (__main__.Geometry.test_multiple) ... ok
test_nonfinite (__main__.Geometry.test_nonfinite) ... ok
test_open (__main__.Geometry.test_open) ... ok
test_outside (__main__.Geometry.test_outside) ... ok
test_partial_layer (__main__.Geometry.test_partial_layer) ... ok
test_preview (__main__.Geometry.test_preview) ... ok
test_transform (__main__.Geometry.test_transform) ... ok
test_server (__main__.Integration.test_server) ... ok
test_bad_schema (__main__.Management.test_bad_schema) ... ok
test_inventory (__main__.Management.test_inventory) ... ok
test_plugin (__main__.Management.test_plugin) ... ok
test_plugin_path (__main__.Management.test_plugin_path) ... ok
test_save_restore (__main__.Management.test_save_restore) ... ok

----------------------------------------------------------------------
Ran 17 tests in 0.031s

OK

```

---

## Registro: TESTE_AUTONOMIA_3.0B

```text
test_bad_index (__main__.Geometry.test_bad_index) ... ok
test_contour (__main__.Geometry.test_contour) ... ok
test_density_zero (__main__.Geometry.test_density_zero) ... ok
test_hole (__main__.Geometry.test_hole) ... ok
test_multiple (__main__.Geometry.test_multiple) ... ok
test_nonfinite (__main__.Geometry.test_nonfinite) ... ok
test_open (__main__.Geometry.test_open) ... ok
test_outside (__main__.Geometry.test_outside) ... ok
test_partial_layer (__main__.Geometry.test_partial_layer) ... ok
test_preview (__main__.Geometry.test_preview) ... ok
test_transform (__main__.Geometry.test_transform) ... ok
test_server (__main__.Integration.test_server) ... ok
test_bad_schema (__main__.Management.test_bad_schema) ... ok
test_inventory (__main__.Management.test_inventory) ... ok
test_plugin (__main__.Management.test_plugin) ... ok
test_plugin_path (__main__.Management.test_plugin_path) ... ok
test_save_restore (__main__.Management.test_save_restore) ... ok

----------------------------------------------------------------------
Ran 17 tests in 0.044s

OK

```

---

## Registro: TESTE_CONTINUIDADE_3.0B

```text
test_attempts (__main__.Tests.test_attempts) ... ok
test_bad_schema (__main__.Tests.test_bad_schema) ... ok
test_conflict (__main__.Tests.test_conflict) ... ok
test_duplicate (__main__.Tests.test_duplicate) ... ok
test_exchange (__main__.Tests.test_exchange) ... ok
test_expiry (__main__.Tests.test_expiry) ... ok
test_initial (__main__.Tests.test_initial) ... ok
test_new_invalidates (__main__.Tests.test_new_invalidates) ... ok
test_nonfinite (__main__.Tests.test_nonfinite) ... ok
test_pin (__main__.Tests.test_pin) ... ok
test_previous (__main__.Tests.test_previous) ... ok
test_restart (__main__.Tests.test_restart) ... ok
test_revoke (__main__.Tests.test_revoke) ... ok
test_save (__main__.Tests.test_save) ... ok
test_single_use (__main__.Tests.test_single_use) ... ok
test_token_expiry (__main__.Tests.test_token_expiry) ... ok

----------------------------------------------------------------------
Ran 16 tests in 0.009s

OK

```

---

## Registro: TESTE_FROTA_3.0B

```text
....
----------------------------------------------------------------------
Ran 4 tests in 0.001s

OK

```

---

## Registro: TESTE_GEMEO_2.9

```text
PASS absoluto e relativo
PASS G92 preserva posição física
PASS polegadas
PASS G-code compacto
PASS extrusão relativa
PASS comando arco não certificado
PASS homing não certificado
PASS macro não interpretada
PASS sem velocidade
PASS colisão entre extremos
PASS trajetória livre
PASS limite XYZ
PASS velocidade XYZ
PASS corexy transformação
PASS corexy motor acima do limite
PASS envelope do cabeçote
PASS malha bancada envelope
PASS malha inválida
PASS sem trajetória
PASS origem inválida
PASS radial deposição preservada
PASS radial lacunas não ligadas
PASS radial ângulo e RPM
PASS radial máquina versus peça
PASS esteira deposição preservada
PASS esteira transformação
PASS esteira incompleta
PASS registro corrompido
PASS margem inválida
29 cenários aprovados

```

## Validação executada nesta revisão 3.2C.2

- 142 testes Python concluídos com sucesso (incluindo 5 decisões de inicialização Windows simuladas).
- 13 novos testes JavaScript do núcleo de manipulação; suíte JavaScript anterior executada sem falha.
- 59 verificações HTTP concluídas com sucesso.
- 10.000 ciclos de injeção de falhas no código compartilhado concluídos (não são instalações nativas).
- Verificação de distribuição: EXE PE, conteúdo incorporado, arquivos de GitHub, BATs, checksums e documentação consolidada.
- Chromium: `ERR_BLOCKED_BY_ADMINISTRATOR` na navegação local. Nenhuma homologação visual desta revisão.
- Windows e macOS nativos não executados. Nenhum teste em impressora física.

### Injeção de falhas — resultado

```json
{
  "seed": 3212026,
  "total": 10000,
  "mode": "fault injection on shared Python code; native OS installation not executed",
  "results": {
    "Windows": {
      "cycles": 3334,
      "passed": 3334,
      "cases": {
        "startup:race": 224,
        "install:valid": 245,
        "startup:foreign": 205,
        "install:no_profiles": 250,
        "startup:late": 178,
        "startup:ready": 191,
        "install:old_python": 209,
        "startup:old": 224,
        "install:import_error": 230,
        "install:disk": 241,
        "startup:crash": 233,
        "install:missing": 248,
        "install:permission": 244,
        "startup:spawn_error": 208,
        "startup:timeout": 204
      }
    },
    "Linux": {
      "cycles": 3333,
      "passed": 3333,
      "cases": {
        "startup:late": 213,
        "install:missing": 220,
        "install:old_python": 261,
        "startup:ready": 203,
        "install:permission": 248,
        "startup:race": 205,
        "install:no_profiles": 242,
        "startup:foreign": 195,
        "install:valid": 231,
        "startup:crash": 212,
        "startup:spawn_error": 202,
        "install:import_error": 241,
        "startup:timeout": 220,
        "install:disk": 223,
        "startup:old": 217
      }
    },
    "macOS": {
      "cycles": 3333,
      "passed": 3333,
      "cases": {
        "startup:late": 209,
        "install:import_error": 230,
        "startup:old": 190,
        "install:missing": 226,
        "startup:crash": 206,
        "install:disk": 259,
        "startup:foreign": 184,
        "install:permission": 251,
        "startup:spawn_error": 230,
        "startup:ready": 210,
        "install:old_python": 250,
        "install:no_profiles": 218,
        "startup:race": 220,
        "startup:timeout": 218,
        "install:valid": 232
      }
    }
  }
}

```

## 3.3A — Testes universais, escala por referência e diagnóstico
- Quatro STL locais e públicos em `PROGRAMA/web/testes-universais/`: placa 10 × 10 × 1,6 mm; rolamento Ø24 × 3,2 mm (dois anéis e dez esferas); pirâmide telescópica 20 × 20 × 3 mm recolhida (quatro quadros e miolo, dupla inclinação); cúpula Ø12 × 6 mm. Gerador reproduzível em `DISTRIBUICAO/generate_test_models.py`. Malhas fechadas verificadas; movimento físico e tolerâncias não homologados.
- Escala de referência: dimensão mundial X/Y/Z da peça selecionada, fator = cm × 10 / dimensão atual mm. Todas as instâncias escaladas em torno do centro XY da referência e do plano Z=0, preservando rotações e posições relativas. Alerta fora da mesa; desfazer. Separação preserva transformações e instâncias; exclusão múltipla; importação tenta espaço livre.
- Assistente: carregar STL, fatiar, importar G-code revisado, conectar USB, iniciar após confirmação, solicitar pausa, aguardar confirmação da pausa de envio, escolher entre 15 sintomas, analisar arquivo exato e prefixo enviado, temperatura, erros recentes, altura nominal, exportar JSON com SHA-256. Não confirma parada mecânica nem altera firmware. Não retoma automaticamente. Fatiador experimental bloqueado para impressão; requer motor externo habilitado ou G-code revisado de fatiador compatível. Fluxo guiado USB/Marlin/virtual; adaptadores de rede mantêm consulta. Referências: https://marlinfw.org/docs/features/host_interface.html e https://marlinfw.org/docs/gcode/.

Registros de diagnóstico são salvos localmente em `DADOS/testes_guiados`, com observação opcional e identificador; não são distribuídos no ZIP. Testes desta leva: 154 Python, 146 JavaScript, 59 HTTP de regressão + 16 HTTP do assistente, 6 conferências de pacote, 10.000 ciclos simulados de inicialização. Chromium bloqueado por política (ERR_BLOCKED_BY_ADMINISTRATOR); Windows/macOS e impressão física não homologados.

## 3.3B — G-code dedicado e homologação por outros ambientes

- Motor dedicado para a placa labirinto de 10 × 10 × 1,6 mm, gerado sob demanda em oito camadas de 0,2 mm. Candidato PLA, Cartesian/Marlin, bico 0,4 mm, filamento 1,75 mm. Defaults 205 °C / 60 °C, velocidade 20 mm/s, parâmetros restritos e auditados. Não homologa a qualidade física nem cobre o rolamento/pirâmide/cúpula. Revisar e supervisionar a primeira camada; não alterar firmware. Modelo fixo: ignora mudanças de posição/escala da bancada e usa o centro nominal da mesa. Não é um fatiador genérico.
- Assistente Testes universais: Preparar G-code dedicado do labirinto (PLA), Pré-checar G-code atual, Fatiar com PrusaSlicer instalado. O novo adaptador detecta a instalação externa e não depende de SCAN3D ou caminhos do computador original. Não incorpora ou instala PrusaSlicer automaticamente. Configuração nominal cartesiana Marlin, exportação STL, chamada CLI e validação estática. Pode rejeitar comandos de perfis não suportados; não corrige automaticamente. Motor experimental de geometria continua bloqueado para impressão física.
- A pré-checagem cobre um subconjunto linear de G-code, limites XYZ nominais, alvos térmicos, homing, deposição e desligamento térmico; não é validação de colisão física, material, firmware ou offset. Os dois exemplos antigos do próprio ZIP foram lidos; o homing parcial final foi sinalizado como não analisado. Nenhum G-code de terceiros é executado automaticamente.
- Referências: perfil público Cura Two Trees Bluer (https://github.com/Ultimaker/Cura/blob/main/resources/definitions/two_trees_bluer.def.json), perfil publicado para Bluer com 230 × 230 × 280 mm — não equivale a confirmação do BLU-3 V2 de 235 × 235 × 280 mm; conferir limites reais. Fabricante: https://twotrees3d.com/pages/twotrees-download ; comandos Marlin https://marlinfw.org/docs/gcode/ ; CLI https://manpages.ubuntu.com/manpages/focal/man1/prusa-slicer.1.html ; instalação https://www.prusa3d.com/page/prusaslicer_424/ ; Playwright https://playwright.dev/docs/ci . Não foram incorporados arquivos de terceiros.
- Testes locais: Chromium inicializou mas a navegação foi bloqueada por ERR_BLOCKED_BY_ADMINISTRATOR; nenhum screenshot real nesta rodada. Firefox/WebKit não instalados localmente. Workflow browser-matrix executa nove combinações OS/navegador e captura evidência real, com falhas visíveis; não foi executado nesta sessão. Workflow prusa-native tenta instalar e executar PrusaSlicer em Linux CI; também não executado aqui. Workflow install-check existente continua disponível para homologar instalações nativas.
- Resultado local: 173 testes Python aprovados; regressão JavaScript aprovada; geração, pré-checagem, conexão virtual, pausa confirmada, diagnóstico e conclusão dos 312 comandos pela API. O teste da integração CLI emprega subprocesso simulado, não execução real do PrusaSlicer (ausente no ambiente). Não houve homologação em Windows real ou impressora física.
