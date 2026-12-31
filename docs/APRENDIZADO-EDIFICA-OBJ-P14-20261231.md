# Aprendizado P14 — EDIFICA / Mesa3D (2026-12-31)

**Resultado comprovado:** 20 geometrias sintéticas paramétricas (paredes orientadas, aberturas, níveis, mobiliário esquemático) foram exportadas em OBJ visual, unidade mm, e lidas pelo importador nativo instalado Mesa3D `malha.js:lerOBJ` em memória. Nenhuma impressora, firmware, configuração, perfil ou arquivo pessoal foi acessado ou alterado.

- Mesa3D converte OBJ Y-up para Z-up: `(x,y,z) → (x,-z,y)`. A exportação EDIFICA escreve coordenadas internas Z-up como `(x,z,-y)` para impedir dupla rotação/inversão.
- 20/20 caixas envolventes coincidiram com a geometria de origem dentro de 0,02 mm; número de triângulos igual em 20/20.
- SHA-256 importador instalado: `05c88daea3bba884144ce80bcb3e7e8cf0bb8a4bb974f167f7f819fcff4c580c`.
- SHA-256 Three usado no parser: `3e690ac7d180b0aadf0891bea39eec643e29e2d3e75c99b18689518665f69ba6`.
- Recibo QA sintético local (digest): `588a9acfc8dd25fee35801df9972113aa5d7114799b3980f0d1821291a2c6de4`.
- Especificação P14/A06: [Caderno Técnico R2](https://github.com/douglascorreacavasso/DOCUMENTA-O-BASE/blob/390ac399fd6d7137c62fef94447d9fe065d08431/projetos-em-planejamento/IDEIAS-NOVAS-CADERNO-TECNICO-R2.md).

**Limites:** OBJ é apenas intercâmbio geométrico visual, não projeto estrutural ou malha para impressão; células visualmente adjacentes podem conservar faces coincidentes e alguns encontros sobreposição. Não se provou roundtrip bidirecional Mesa3D→EDIFICA nem preservação de parâmetros/cotas via OBJ (o JSON de EDIFICA mantém esses parâmetros). Não se provou integração SCAN3D, IFC ou hardware. A nota documenta aprendizado e não altera o código de Mesa3D nem promove release. O importador instalado foi pinado por hash; equivalência automática com esta branch remota não foi alegada.
