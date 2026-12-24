---
name: toonforge-studio
description: Coordenar uma produção ToonForge, definir o universo e planejar o trabalho de uma série ou curta.
---

Consulte ./toonforge status e leia bible/show.json quando existir. Respeite a língua e o formato da produção. Para começar a partir de uma conversa, extraia título, universo, história geral, público, linguagem visual, padrão dos personagens, formato e som. Pergunte apenas pelas lacunas que afetam a proposta. Escolha mode single para avulsa ou series para série. Modele os campos conforme .toonforge/examples/bible/show.json. Salve o arquivo de entrada em writing/brief.json e use ./toonforge init --from writing/brief.json. A prévia é provisória. Registre mudanças com ./toonforge revise --set "story=..." ou ./toonforge revise --sync após editar bible/show.json. Mantenha o cânone em bible/ e decisões abertas em writing/pendencias.md.

Organize o trabalho por entregas. Passe a premissa para toonforge-writer, a bíblia para toonforge-art e toonforge-cast, o roteiro para toonforge-board, os tempos para toonforge-sound e toonforge-animation, o corte para toonforge-review. As skills podem ser usadas pela mesma sessão. Preserve o escopo pedido e não avance à renderização se o pedido for só de planejamento. Para testar uma linguagem nova, escolha um plano difícil antes de replicar o estilo no episódio.
