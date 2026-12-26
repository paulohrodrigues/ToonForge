# Renderização com Godot 4

Use este fluxo quando a unidade já tiver uma cena principal animada na Godot. A integração é opcional. O compositor de camadas continua disponível com `TF render` sem opções.

## Preparar a cena

1. Instale a Godot 4 e abra uma vez o projeto para importar os recursos. Use um projeto de confiança, pois a captura executa os scripts dele com as permissões do usuário. O Movie Maker precisa de um ambiente gráfico funcional.
2. Selecione a cena principal em `project.godot`. Ajuste a largura e a altura do viewport para os valores de `bible/show.json`. Algumas configurações de janela e escala podem limitar a resolução solicitada.
3. Programe cortes, poses e animação na Godot usando a mesma ordem e as durações em quadros de `timeline.json`. O comando usa a soma dos quadros da unidade. A cena implementa a interpretação dos dados de atuação, inclusive o mapa de bocas em `sound.lips` quando ele existir.
4. Confira a primeira pose. Na Godot 4.8 testada, o primeiro quadro incluía a primeira chamada de `_process`. Para um contador próprio, apresente o quadro zero antes de incrementar. Evite entradas do usuário ou relógio real. Deixe o encerramento da captura a cargo do ToonForge.

O backend usa a Godot para toda a imagem. As camadas do compositor interno, incluindo legendas, não são desenhadas por cima. A montagem interna pode continuar como animatic para `TF preview` e `TF check`. A captura lê os identificadores e as durações dos planos, a configuração de vídeo da bíblia e a trilha da unidade.

## Exportar

Para uma animação avulsa com o executável `godot` no PATH, a partir da raiz da produção, rode

```sh
TF render --godot film/animation/godot
TF review
```

Para uma série com executável local, substitua a pasta e os números de temporada e episódio conforme a produção.

```sh
TF render 1 1 --godot seasons/s01/episodes/s01e01/animation/godot \
  --godot-bin .toonforge/tools/godot --godot-format avi
TF review 1 1
```

O ToonForge solicita ao Movie Maker a resolução da bíblia, `--fixed-fps`, `--quit-after` e `--write-movie`. A captura temporária fica em `exports/`. Reserve espaço para a gravação intermediária, o áudio e o MP4. A opção `--godot-format png` é o padrão e grava uma sequência sem perdas. A opção `avi` usa MJPEG com perdas. A [documentação do Movie Maker](https://docs.godotengine.org/en/stable/tutorials/animation/creating_movies.html) indica um limite de 4 GB para AVI. Prefira PNG para capturas que possam ultrapassar esse tamanho.

O áudio vem exclusivamente do WAV de `timeline.audio`. Sem ele, a exportação é silenciosa, mesmo que haja áudio na cena da Godot. Para usar as vozes e os efeitos da produção, rode `TF mix` com os números da unidade, se aplicável, antes de renderizar. O MP4 recebe a assinatura da mixagem e passa pela revisão habitual.

A exportação usa o mesmo destino do compositor interno. Guarde uma cópia se quiser comparar os dois resultados. Uma captura com falha, duração errada, resolução incompatível ou mixagem desatualizada mantém o MP4 anterior. A revisão técnica não valida a posição dos cortes nem o sincronismo artístico. Compare o início, as trocas de plano e o fim com o storyboard.

## Testar o backend

Os testes automatizados simulam a captura e executam o FFmpeg real. Para também gravar os dois formatos com a Godot instalada em uma sessão gráfica, indique o caminho absoluto do executável.

```sh
GODOT_BIN=/opt/godot/godot .venv/bin/python -m unittest discover -s tests -p test_godot.py -v
```
