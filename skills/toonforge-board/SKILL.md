---
name: toonforge-board
description: Planejar storyboard, câmera, montagem e animatic por plano em episódios ToonForge.
---

Leia bible/show.json. UNIDADE significa film/ em modo single ou seasons/s01/episodes/s01e01/ para o primeiro episódio de uma série. Em séries, acrescente temporada e episódio aos comandos de montagem, como TF preview 1 1.

Leia bible/show.json, UNIDADE/script.md, fichas e mapas de cenário. Em UNIDADE/storyboard/plan.md liste por plano o identificador, a intenção, os quadros de início e fim, escala, eixo, olhar, ação, fala e som. Use intervalos com fim exclusivo e confira a soma no fps da bíblia. Teste a continuidade entre planos consecutivos e o tempo de leitura de objetos importantes.

Use TF shot abertura --caption "A cidade acorda" para uma cartela ou TF shot geral --image assets/geral.png para uma prancha. Em séries inclua os números logo após o identificador. Converta o plano em UNIDADE/timeline.json conforme .toonforge/examples/timeline.json. Use imagens provisórias ou formas simples em camadas para testar ritmo e legibilidade. Execute TF check e TF preview. Identifique explicitamente o que ainda é provisório e preserve a montagem anterior antes de uma nova proposta.

Para roteiros em texto, use TF board para propor cartelas com duração de leitura em storyboard/board.json e storyboard/timing.md. Reconhece linhas `LOCUTOR — fala` e `[2.5s] ação`. As rubricas sem tempo são ignoradas. Verifique se todas as ações narrativas entraram na montagem. Só a coordenação usa --apply em timeline vazia. Reconciliar o mapa após inserir pausas e novos planos.
