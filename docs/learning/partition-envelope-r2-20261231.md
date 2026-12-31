# Aprendizado: dividir volume de uma peça sem reduzir escala

A operação de corte Z e a triangulação de tampas nativas podem ser reutilizadas em permutações cíclicas de coordenadas para cortar X/Y/Z, desde que se preserve orientação e se valide cada malha. O ajuste para caber na mesa por escala não é equivalente à divisão de uma peça grande.

Prova estritamente civil e sintética: 1.103 checks nativos de matemática/escala/reparo/assembly/conectores/prévia; 22 checks R1 e 38 R2 de particionamento. Quatro formas próprias (prisma, esfera, cilindro, forma côncava extrudada) produziram 34 STL válidos no envelope sintético declarado. Não usar isto como certificação de geometria genérica ou impressão.

- Em cortes sucessivos, uma tampa pode deixar bordas abertas mesmo quando cortes anteriores são fechados; verificar novamente cada resultado. Uma sequência R1 apresentou 4/20 arestas abertas em duas formas de teste. R2 tentou sequência/offset determinísticos alternativos e obteve fechamento nessas mesmas fixtures, sem esconder a rejeição inicial.
- Gates: topologia fechada orientada, componentes, degeneradas e duplicatas, volume conservado, envelope com margem explicitamente declarada, STL binário reimportado, posição nominal inversa, identidade original. Se alguma prova falha, HOLD sem export.
- Mapa coplanar de contatos e ordem estrutural referencial não demonstram tolerância física, rota de montagem, adesão, resistência ou encaixe. Não inserir conector sem contrato específico e prova independente.
- Prova de UI isolada: 12 checks de prévia real de STL, seleção de parte, export por clique, guia JSON com ordem nominal, invalidar prévia e HOLD sem export. Patch de menu/handler: 5 verificações somente em preimagens de teste. Não iniciar impressão automaticamente.
- Próxima adoção: revisão do patch, testes nativos no runtime sem dispositivo, validar envelope calibrado e emendas em projeto autorizado. Não inferir suporte, aderência ou resistência.

Sem código novo publicado por esta nota; sem alteração de instalação, dispositivo, firmware, perfil, projeto real ou dados de usuário. O candidato fica reservado ao responsável.
