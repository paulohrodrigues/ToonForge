# Plano de produção sonora · 0.3

## Escopo e critérios de aceite

1. **Elenco e acervo.** Manter referências de voz por produção, independentes dos episódios. Indexar WAVs locais com chave e procedência. Impedir colisão de chaves, caminhos externos e publicação de referências privadas. Um mesmo efeito deve funcionar em duas cenas sem duplicar o áudio.
2. **Roteiro e geração.** Associar cada fala ao plano pelo identificador pNNN do storyboard. Usar a montagem atual para os tempos, incluindo planos de reação. Gerar uma fila para o Sound na sessão do Codex, com voz, texto, direção, duração e destino. Incluir efeitos e ambiente. Separar a solicitação da execução, nunca salvar uma voz pessoal sem consentimento e não repetir um pedido incerto. O terminal isolado deve aceitar gravações sem depender de conta externa.
3. **Edição.** Posicionar em quadros, converter fronteiras para amostras a 48 kHz, aceitar ganho, repetição, fades e redução do fundo durante falas. Tratar risada individual como atuação e plateia como ambiente. Não cortar fala longa, substituir áudio anterior ou ignorar arquivos ausentes sem aviso.
4. **Boca.** Analisar o áudio de cada voz separadamente. Oferecer níveis de abertura locais e visemas opcionais com Rhubarb. Usar boca fechada nas pausas e deixar poses e posição sob controle da arte. Verificar uma sequência renderizada.
5. **Entrega.** Exportar mix estéreo e mapa de bocas em versão própria, atualizar a timeline por substituição atômica depois do sucesso. Manter o modo silencioso e o WAV legado. Verificar trilha AAC e duração no MP4 final. Sinalizar resultados desatualizados.
6. **Revisão.** Executar testes de regressão, casos de erro, mistura real de fala e efeito, decodificação do MP4 e audição do resultado. Examinar o diff e a instalação limpa da CI. Publicar por PR e verificar a revisão que entrou na main.

A geração depende da integração Sound da sessão. Python cuida da preparação, edição e validação locais. As produções reais, vozes privadas e arquivos de continuação ficam fora do repositório.

## Operação por conversa

No Codex, peça por exemplo “Sonorize o segundo episódio da primeira temporada. Preserve a voz de Ana. Use chuva baixa, uma batida de porta no quadro 28 e nenhuma música. Confira se o final da fala cabe e se a boca fecha.” O estúdio organiza e executa o trabalho com a skill [toonforge-sound](../skills/toonforge-sound/SKILL.md).

## Fluxo reproduzível

Em um filme já inicializado, use o roteiro abaixo em film/script.md. Na série, substitua film pela pasta do episódio e siga a numeração dos exemplos ao final.

```text
[1s] Sala vazia
[3s] ANA — Quem está aí?
[1s] Corte
```

```sh
TF board --apply
TF cue porta --role effect --start 4 --frames 18 --prompt "Uma batida seca de porta"
TF cue chuva --role ambience --start 0 --frames 120 --prompt "Chuva leve ouvida pela janela" --db -15 --fade 6
TF sound
```

A 24 fps a fala é p002 e entra no quadro 24. A montagem atual determina o tempo. As indicações [Ns] também contam como planos. Use TF board sem --apply para propor alterações quando a timeline já estiver ocupada. Para direção opcional, salve em film/audio/direction.json, por exemplo `{"p002":"Sussurre, com receio de acordar a casa."}`.

### Geração no Codex

`TF sound` prepara audio/requests.json com destinos, tempos e pendências. `TF sound --generate` abre o Codex CLI se houver pedidos pendentes. É necessário Codex autenticado com a integração Sound e a skill de áudio. A sessão pode solicitar consentimento, inclusive antes de salvar voz privada. Não há servidor de TTS embutido. Em uma conversa Codex aberta peça o processamento da fila ali mesmo.

Registre referências já autorizadas com `TF voice ANA --voice-id-stdin --source "Elenco autorizado"`. Forneça o identificador pela entrada padrão privada, evitando expô-lo nos argumentos. TF voice lista apenas nomes. O cadastro fica em .toonforge/voices.json, local ao projeto, sem criptografia. Prefira a operação na sessão privada. A fila não contém o identificador bruto. Refaça a fila após alterar a voz, interpretação, texto ou duração. O novo nome preserva as versões anteriores. As tomadas Sound devem ter entre 0,1 e 180 segundos e respeitar a janela em quadros. A duração solicitada é arredondada para baixo em décimos. Confira a fala exportada antes de integrar.

### Acervo de gravações

Um fluxo alternativo usa WAV PCM mono ou estéreo já existente dentro da pasta do desenho. Em um projeto sem as entradas de efeito acima, após criar o storyboard, execute os comandos abaixo.

```sh
TF library pergunta --file assets/ana.wav --source "Gravação própria autorizada"
TF take p002 pergunta
TF library janela --file assets/chuva.wav --source "Ambiente próprio"
TF cue chuva --role ambience --asset janela --start 0 --frames 120 --loop --db -12 --fade 5
TF sound
TF mix
TF check
TF render
TF review
```

O catálogo assets/audio/library.json referencia o WAV local e pode ser reutilizado em episódios. Mantenha o arquivo original no lugar. voice, library e take exigem --replace para trocar uma entrada. Para remover um vínculo, edite audio/bindings.json. Para alterar ou excluir uma entrada de cue edite audio/cues.json. Preserve a origem e tenha autorização de uso. Guarde material privado, arquivos de continuação e gravações fora de repositórios públicos.

### Tempos, níveis e boca

Cada cue tem um identificador único. start, frames e fade são quadros da unidade. --db é ganho de -90 a +24 dB. Sem --frames, um asset usa sua duração arredondada para cima. Um efeito pode ser aparado pela janela ou repetido com --loop. Para loops prepare emendas compatíveis. Fade afeta as pontas da entrada. Vozes não aceitam loop e não podem ultrapassar o intervalo nem sobrepor outra tomada do mesmo locutor. O campo role distingue dialogue, laugh, effect, ambience, crowd e music. Para risada de personagem inclua --speaker. Plateia não move bocas.

TF mix converte para 48 kHz estéreo, reduz ambiente, plateia e música para 32% durante as janelas de voz e ajusta picos do conjunto até 0,89 da escala digital. Efeitos de primeiro plano conservam o ganho definido. Não há normalização de loudness por locutor. A saída WAV PCM de 16 bits tem limite de 4 GiB. A mix usa disco temporário e decodifica uma tomada de cada vez na memória. Não remova os arquivos dos quais a montagem depende.

A saída versionada fica em audio/mix-*/. A referência audio e os dados sound na timeline só mudam depois do sucesso. Uma faixa WAV antiga pode ser mantida sem alterações. Use TF mix --replace apenas para substituir sua referência. Depois de editar as fontes, refaça mix, render e review. O revisor confere a versão da mix, não a identidade de todos os desenhos.

O modo local usa energia para aproximar a abertura (X, B, C, D). Para visemas use `TF mix --rhubarb /caminho/para/rhubarb` com um executável confiável, testado na versão 1.14.0 em modo phonetic. Ele não é instalado por padrão. Adicione uma camada após o rosto sem boca, com posição e escala em coordenadas do plano.

```json
{"type":"mouth","speaker":"ANA","poses":{"X":"assets/fechada.png","open":"assets/aberta.png","D":"assets/ampla.png"},"keys":[[0,480,270,1,0,1]]}
```

Para maior precisão, use poses A a H e X. O mapa de cada voz usa quadros globais da unidade. As keys posicionam a boca no plano, sem rastreamento facial automático.

### Episódios

```sh
TF board 1 2 --apply
TF take p002 pergunta 1 2
TF cue chuva 1 2 --role ambience --asset janela --start 0 --frames 120 --loop
TF sound 1 2
TF mix 1 2
TF render 1 2
TF review 1 2
```

Se uma geração ficar incerta, recupere o resultado no Sound antes de tentar novamente. O CLI não mantém estado de serviços externos. Verifique o texto e a identidade em gravações recebidas. O teste de amostras permite um pacote AAC de tolerância e não substitui a audição.
