# Identidade firmware — Robin Nano (resposta de fábrica)

O protocolo serial real pode declarar `Firmware: Robin_nano_v2.0.3.c` e linhas
`Cap:...`, em vez da forma `FIRMWARE_NAME:Marlin ...`. A bancada deve preservar
a string exata como declarou o dispositivo, o fornecedor/família inferida apenas
pelo identificador, e o ACK de M115. Não deduzimos modelo mecânico, dimensões,
versão da placa ou identidade física do nome de firmware.

A documentação oficial Makerbase distingue o firmware de fábrica para Robin Nano
V1.x (código para IAR, incluindo Nano-firmware-v2.x.x) do firmware separado baseado
em Marlin 2.x. Ambos podem oferecer sintaxe G-code semelhante. O identificador
Robin não demonstra equivalência integral ao protocolo de Marlin:

- https://github.com/makerbase-mks/MKS-Robin-Nano-Firmware
- https://github.com/makerbase-mks/MKS-Robin-Nano-V1.X
- https://github.com/makerbase-mks/Mks-Robin-Nano-Marlin2.0-Firmware

## Evidência e limitação

`firmware_declarado`, `firmware_familia` e `firmware_origem` distinguem
identificação e família. `firmware_capacidades` preserva 0/1 das declarações
M115; elas **não** são testes físicos. Declarações contraditórias são marcadas
e não promovem compatibilidade. Em particular, `EMERGENCY_PARSER:0` significa
que não podemos presumir uma parada de emergência independente do parser
normal; use o controle físico adequado em caso de risco.

O candidato não habilita movimento, aquecimento, extrusão nem impressão por
perfil escolhido. Consultas de leitura exatas M115/M105/M114/M119/M503 podem
ser enviadas via conexão deliberadamente autorizada (o fluxo existente preserva
a confirmação de porta). Sem parâmetro, concatenação ou movimento disfarçado.
O controle dedicado de emergência existente não é alterado.

Para um futuro adaptador ativo, exigir revisão da fonte exata do firmware e seus
comandos, comparação de capacidades declaradas com respostas de leitura,
limites mecânicos e controles de segurança confirmados, simulador adversarial
e homologação por etapas sob supervisão física. Sem inferir compatibilidade
integral de respostas M115/M114/M119/M503 ou da seleção Marlin no perfil.
