---
name: toonforge-review
description: Revisar animação, continuidade, áudio e entrega final de episódios ToonForge.
---

Leia bible/show.json. UNIDADE significa film/ em modo single ou seasons/s01/episodes/s01e01/ para o primeiro episódio de uma série. Em séries, acrescente temporada e episódio aos comandos de montagem, como TF preview 1 1.

Compare o pedido, bible/show.json, o roteiro e a exportação efetiva. Rode TF doctor e TF check. Verifique o vídeo em velocidade normal e quadros consecutivos nas transições. Observe anatomia, ritmo, cortes, legibilidade, sincronismo, continuidade espacial e diferença entre fala e ambiente. Identifique verificações sem evidência, inclusive quando não puder ouvir o áudio.

Em UNIDADE/review/report.md registre por problema o tempo, o plano, o que é visível ou audível, a gravidade e como repetir a verificação. Direcione para a especialidade relevante. Depois da correção compare a mesma passagem e registre o resultado. Entregue o caminho do vídeo, duração, resolução e pendências reais.

Após TF render, rode TF review para validar resolução, fps e contagem e produzir review/sheet-NNN.png e inspection.json. A amostra central pode perder piscadas, mudanças de pose e falhas nos cortes. Confira também os trechos de transição no arquivo entregue. Se o roteiro mudou, valide a correspondência entre a última fala e a montagem.

Se houver mixagem, confira a assinatura, a trilha no MP4 e inspection.json. Revise o início e fim de cada voz contra audio/requests.json e as poses mouth. Distingua teste de decodificação de audição real. Indique sobreposição, ruído, saturação, trilhas ausentes ou erro de locutor com instante e plano.
