# Biblioteca interna de instalação, firmware e leitura de configurações

A opção **Instalação** abre o modal interno do Mesa3D; não navega para uma página
separada. O endereço local legado `/distribuicao/` retorna à própria bancada e
abre a mesma biblioteca.

## Identificação, compatibilidade e idioma do equipamento

O catálogo consulta apenas o estado da conexão já armazenado; não abre COM,
não movimenta, não aquece. Mostra a declaração serial exata, família, origem
e estado da conexão separados do perfil escolhido na bancada. A revisão da
placa, MCU, drivers e display não são inferidos pelo nome do firmware.

A [TwoTrees](https://br.twotrees3d.com/pages/firmware-download) exige combinar
modelo exato da impressora, revisão da placa e tipo/quantidade de drivers, e
avisa sobre dano causado por firmware errado. Referências oficiais do fabricante
e da [Makerbase](https://github.com/makerbase-mks/MKS-Robin-Nano-V1.X) são
consultivas; **nenhum pacote exato foi aprovado neste candidato**.

Os textos da tela Sobre podem ser configurações da marca: a fonte pública da
Makerbase [draw_about.cpp L118–129](https://github.com/makerbase-mks/MKS-Robin-Nano-Firmware/blob/b346a1f3b6d3296b8efee87e06c92da504b5c0c3/User/ui/draw_about.cpp#L118-L129)
lê os campos Type/Version de endereços SPI; [mks_cfg.cpp L900–903](https://github.com/makerbase-mks/MKS-Robin-Nano-Firmware/blob/b346a1f3b6d3296b8efee87e06c92da504b5c0c3/Src/mks_cfg.cpp#L900-L903)
carrega rótulos about_type/about_version/empresa/e-mail a partir da configuração.
Não tratar automaticamente o texto visual como versão compilada do controlador.
A divergência entre os rótulos não demonstra, por si só, nenhum ganho de
compatibilidade ou proteção térmica.

Português: a fonte pública de fábrica contém referências ao botão, porém
[draw_language.cpp L89–130](https://github.com/makerbase-mks/MKS-Robin-Nano-Firmware/blob/b346a1f3b6d3296b8efee87e06c92da504b5c0c3/User/ui/draw_language.cpp#L89-L130)
desativa esse trecho por compilação; não é prova de Português ativo. Não foi
localizado pacote de idioma separado e oficial homologado para uma variante
não identificada. Confira somente os idiomas existentes no painel e consulte
o fabricante; não faça atualização de firmware para conseguir uma tradução.

## Cópia de configuração (local, sem replay)

1. Selecione uma conexão física ociosa já estabelecida.
2. Opcionalmente transcreva da tela Sobre Tipo e Versão, e anotações da placa e
   drivers. São observações informadas pelo operador, nunca prova física.
3. Confirme explicitamente as consultas exatas M115 e M503. A API valida token
   da sessão atual, porta física, ausência de trabalho e identidade declarada
   consistente. A conexão alterada, simulada ou ocupada é rejeitada.
4. Retorno M115/M503 reconhecível com ACK e dados de parâmetros é necessário.
   Qualquer falha antes da publicação mantém a pasta sem nova cópia.
5. Arquivos `identidade.json`, `configuracao_M503.txt`, `LEIA_ME.txt` e
   `manifesto.json` são publicados juntos em
   `SAIDA/Firmware_Configuracoes/<timestamp-id>`, após verificação de hashes,
   sem sobrescrever cópias anteriores. A interface mostra caminho e downloads
   exclusivamente locais; nenhuma informação é compartilhada externamente.

A captura é relatório de parâmetros, não binário de flash, extração da MCU,
backup integral da EEPROM, instalação ou restauração. Não há rotas para
gravar, flashear, contornar proteção, reenviar M503 ou instalar um pacote
arbitrário. O fluxo manual de instalação só poderá ser liberado quando a
compatibilidade exata e a procedência forem validadas, e mediante autorização
separada. Firmware desconhecido não ganha comandos habilitados.

A atualização do aplicativo Mesa3D preserva instruções existentes e oferece
encerramento opcional do servidor apenas desconectado, sem impressão/trabalho,
com confirmação. Não confundir atualização do aplicativo com firmware.

## QA

Testes sintéticos de sessão, consentimento, manifesto, integridade, erros,
cópias independentes, simulação e UI; bibliotecas oficiais consultivas. Nenhuma
impressora, sessão serial, firmware, aplicação instalada ou mecanismo físico
foi alterado durante o desenvolvimento candidato.
