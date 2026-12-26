---
name: toonforge-animation
description: Animar planos, articular personagens e compor camadas ou sequências de imagens com ToonForge.
---

Leia bible/show.json. UNIDADE significa film/ em modo single ou seasons/s01/episodes/s01e01/ para o primeiro episódio de uma série. Em séries, acrescente temporada e episódio aos comandos de montagem, como TF preview 1 1.

Leia a bíblia, os modelos, o storyboard e a timeline do episódio. Trabalhe em UNIDADE/animation/. Marque poses-chave e sustentações conforme intenção e peso. Em rig articulado derive punho e mão da cadeia do braço ou use cinemática inversa para contatos fixos. Compare comprimentos nos extremos. Verifique apoio dos pés, oclusões ao sentar e direção de olhares.

Consulte .toonforge/examples/timeline.json e .toonforge/src/render.py. Cada pose é [quadro local, centro X, centro Y, escala, graus horários, opacidade]. Comece em zero. As camadas seguem do fundo para a frente. Use image com src para PNG, sequence com files para um arquivo por quadro de animação externa. Caminhos partem da raiz da produção. Para rotações articuladas complexas exporte uma sequência do rig. Execute TF check e TF preview. Inspecione transições em quadros sucessivos antes do TF render.

Para ciclos curtos use loop true em sequence e mantenha a fase de efeitos contínuos entre planos. Objetos vetoriais podem usar image com SVG autocontido. Confira especialmente enquadramento e letras nos cortes aproximados.

Uma camada mouth recebe speaker, poses e keys. Vincule a posição ao rosto em cada plano. X fecha a boca e open pode cobrir as demais poses. Consulte o mapa versionado em timeline.sound.lips após TF mix. Use imagens transparentes com tamanho e pivô consistentes. Não anime duas bocas no mesmo rosto.

Para uma cena animada em projeto Godot 4 de confiança, consulte .toonforge/docs/godot.md. Use TF render com --godot PASTA e os números da unidade em séries. O projeto Godot desenha a imagem completa, inclusive legendas e bocas. Use a trilha da timeline. Confira os quadros zero e final, os cortes e o sincronismo ao rodar TF review. Preserve o MP4 anterior se precisar comparar as versões.
