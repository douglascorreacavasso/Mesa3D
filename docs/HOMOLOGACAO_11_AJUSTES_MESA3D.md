# Mesa3D — checklist de homologação das 11 solicitações de Douglas
A candidata não substitui homologação física. Testes de tela usam Chromium com todas as APIs físicas simuladas; testes de motores processam arquivos sintéticos no motor real, sem impressora.

| Nº | Solicitação original | Implementação e critério de aceite | Evidência |
|---:|---|---|---|
| 1 | Detectar impressora na toolbar principal | Inventário passivo na abertura, sem abrir COM; botão pulsante na própria barra, badge de estado, revisão/sondagem explícita. | Node `test-printer-discovery.mjs`, Chromium `test_printer_discovery_browser.py`, entrada integrada. |
| 2 | Simples / Avançado / Especializado à direita junto aos controles de janela | Três modos no título próprio WinForms, sincronizados com modo efetivo; sem faixa OS e sem esconder modos se bridge falhar. | Contrato nativo e smoke real WebView2/Windows; teste de layout com/sem bridge. |
| 3 | Manual abrir/fechar/Voltar | Overlay mantém objeto da mesa (UUID), X/Voltar/ESC; página direta também tem Voltar. | `test_internal_pages.py` e `test_integrated_ux.py`. |
| 4 | Seta do painel próprio, ← recolhe / → restaura; retirar botão Painel | Seta na fronteira do painel, estado persistido, scroll até último controle; sem botão na toolbar. | Layout 8 dimensões × 2 estados, entrada integrada e auditoria bancada. |
| 5 | Instalação em janela como Testes universais; biblioteca adaptativa, identificação, backup config versus firmware e exportar pasta | Modal dedicado, identidade e origem da evidência, catálogo físico dentro desse modal, leitura de configuração confirmada e manifesto/pasta. Captura não é backup integral de flash; instalação automática permanece bloqueada. | `test_firmware_library`, `test_firmware_catalog`, Node/browser da biblioteca e entrada integrada. |
| 6 | Auto iniciar/anterior/recuperar agrupados; salvar sessão; remover botões sem propósito | Botão dividido Salvar sessão e menu contextual manual/auto; automático opt-in, checkpoint anterior, recuperação com confirmação. | `test_session_menu.py`, `test_session_menu_ui.py`, entrada integrada. |
| 7 | Conhecimento e motores ocultos na interface normal | Atalhos ocultos, funções internas preservadas; seletor funcional de fatiamento permanece alcançável. | Layout e entrada integrada verificam ocultação, sem perda de acesso aos controles de usuário. |
| 8 | Desfazer/refazer na mesa; retirar Anterior/Recuperar sem contexto | Histórico Ctrl+Z/Ctrl+Y e ícones próprios da bancada, separado dos checkpoints de sessão; correções de transformação, seleção/remoção e cancelamento de arraste. | Auditoria independente `audit_bench_isolated.py`, testes de precisão e sessão. |
| 9 | Moldura como quarto modelo tridimensional; sem botão Primeira camada; X superior | Preserva placa plana de labirinto + três referências 3D existentes (rolamento, pirâmide, cúpula) + moldura quarto objeto 3D animado. Clique configura sem adicionar objeto; X fixo/ESC, retorno ao fluxo. | Galeria Chromium valida triângulos e animação real, redução de movimento, entrada integrada e testes reais do motor da moldura. |
| 10 | Diagnóstico de conexão | Rótulo e progresso por etapas vinculadas a respostas, sem confundir ACK com identidade. Pós-flash lê M115/M503/M114/M119/M105/M211, baud, passos/mm, origem e térmico; não altera hardware. | Regressões serial Robin/Marlin e `test_post_flash`; UI simulada. |
| 11 | Ferramentas extras adaptativas e revisar todas ferramentas da mesa | Opções BLU-3 exigem perfil selecionado e, quando conexão física ativa, modelo declarado por M115 com ACK sem conflito e revisão correspondente; offline, usa perfil como referência explícita. Identidade inconclusiva ou divergente mostra apenas genéricas. COM não identifica modelo; ferramentas 3D, transformações, importação, histórico, visualização e fatiamento revisadas. SCAN3D/Prusa incorporados, Orca/Cura experimentais sem envio automático e estimativas verificáveis. | Auditoria independente da bancada, teste de compatibilidade em quatro classes (offline, correspondência, divergência, inconclusiva) e entrada integrada com cenário de troca de identidade, layout, motor real/ensaio sintético, testes Prusa e motores candidatos. |

## Janela nativa e proteção visual
- Sem console preto secundário: ponto de entrada interpretador GUI, erro nativo não inicia navegador sem decisão expressa.
- Moldura OS removida, cantos arredondados, minimizar/maximizar/restaurar/fechar próprios; tamanho mínimo 1180×700 lógico, fallback em dispositivos menores.
- Cabeçalho sem faixa vazia; motor inferior alcançável; rolagem contida; modais com X/ESC.
- CI Windows/WebView2 real verifica geometria e abertura de aplicativo isolado; Chromium testa conteúdo, não a barra nativa. Instalação real da máquina de Douglas é etapa separada.

## Pós-flash
- Registra cinco pontos internos observados pelo operador, quatro cantos + centro; usa a folga física no centro e segunda altura segura para comparar escala Z e estimar referência do plano. Exige confirmação independente física de nivelamento/referência. Bico e mesa até 45°C/alvos zerados durante medição. M114/M211 são lógicos, medida de régua física é separada.
- Estimativa de passos/mm é diagnóstico (ex.: 160 com deslocamento físico 2× leva a estimativa 80), nunca grava EEPROM. Razão incoerente bloqueia geração. Sem alterar automaticamente a origem negativa ou dimensões nominais.
- Recibo persistente separado do perfil; nova conexão requer nova validação. Geração revalida configuração e alvos zerados, usa centro observado e remove parque nominal XY fora da região observada.
- Comando E no G-code é uma intenção, não prova extrusão. Alimentação/nivelamento/Z/homing requerem verificação manual independente; arquivo candidato não é executado automaticamente.

## Consolidação dos motores (candidatos, não produção automática)
- PR27 final 7d396235: materialização/verify-only Windows real aprovadas; Orca reduzido 1.277 arquivos, 319.492.601 bytes; Cura 26 arquivos, 42.660.271 bytes. O manifesto e inventário completo são verificados; sem aplicativos separados e sem hardware.
- PR30 f34af9e: Prusa embutido, metadados de estimativas e teste de renderização aplicados; estimativa do motor distinguida da visualização.
- PR32 a487141f: trajeto conservador SCAN3D opt-in, default preservado; prova local no fixture 10.900 arestas depositadas idênticas (XY/E/Z/feed), viagens -41,3%, retrações -40,1%; resultado físico não demonstrado.
- O instalador Windows **candidato** embute a opção de materialização dos dois motores durante o setup antes do swap; build estável padrão conserva bytes e não ativa a opção. Falha antes/depois do swap deve preservar/restaurar a instalação anterior; perfis ficam em diretório separado. A versão-base exibida continua 3.3B, identificação exata é SHA/artefato da candidata.

Arranque do candidato confirmado: G28 frio, Z5 antes da primeira viagem XY, deslocar-se ao ponto confirmado sem extrusão, então aquecer/aguardar, descer para Z0,20 e depositar. Sem prime line em região não medida. O assistente de fluxo continua acessível por botão de revisão, sem execução automática.

Moldura de calibração distribuída usa exclusivamente o fluxo dedicado de candidato SCAN3D com gate XYZ. Prusa/Orca/Cura podem comparar a geometria no laboratório, que retorna métricas/recibos sem arquivo físico. Nomes identificáveis da moldura de teste são encaminhados pelo fatiamento genérico ao cartão dedicado; isso não é um classificador universal de toda malha renomeada. Outros projetos continuam no fluxo normal de revisão.
