# Laboratório de dublagem

Use uma passagem curta para comparar intenção, sotaque e pausas antes de substituir qualquer tomada. O laboratório é opcional, independente de Sound e da mixagem. Nunca troca automaticamente de provedor.

## Conferência offline

Na raiz de uma produção instalada, salve um arquivo `falas.json` com uma lista de falas. Use um ID único por fala, de até 64 caracteres, iniciado por letra minúscula sem acento ou número. Também são aceitos hífen e sublinhado após o primeiro caractere.

```json
[
  {
    "id": "fala-01",
    "speaker": "Ana",
    "text": "Agora?",
    "direction": "Pergunta curta de surpresa. Espera uma resposta.",
    "accent": "Paulistano discreto",
    "tags": ["curious"]
  }
]
```

Somente `tags` é opcional. Associe cada nome exato a uma voz autorizada em `.toonforge/lab-voices.json` ou indique outro arquivo privado com `--voices`. Substitua o exemplo de ID pelo da sua conta.

```json
{
  "elevenlabs": {"Ana": "ID_DA_VOZ"},
  "gemini": {"Ana": "Kore"}
}
```

```sh
./toonforge voice-lab falas.json --provider gemini --batch leitura-01
./toonforge voice-lab falas.json --provider elevenlabs --batch leitura-01
```

Esses comandos validam a lista localmente e informam vozes e chaves ausentes. Não verificam preços, permissões ou disponibilidade dos modelos. A contagem de caracteres do diálogo exclui instruções e marcadores e serve apenas para dimensionar o teste.

## Envio e cobrança

Configure no ambiente privado apenas a chave do serviço escolhido. Nunca cole chaves em mensagens, arquivos do projeto ou argumentos de linha de comando.

- [Gemini](https://ai.google.dev/gemini-api/docs/speech-generation) usa `GEMINI_API_KEY` e `gemini-3.8-flash-tts`. Envia texto, voz, sotaque e direção, com instruções separadas da fala e `store: false`.
- [ElevenLabs](https://elevenlabs.io/docs/api-reference/text-to-speech/convert) usa `ELEVENLABS_API_KEY` e `eleven_v3`. Envia a voz, o idioma e o texto com [marcadores](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices) curtos em inglês. Escolha a voz pelo sotaque desejado. Os campos livres de sotaque e direção ficam locais.

Confira as condições de privacidade e o custo do provedor. Somente após autorização explícita do responsável para enviar essas falas e gastar créditos nesse serviço, acrescente **ambas** as opções `--generate --allow-charges` ao comando correspondente. Uma chave presente não concede autorização.

Cada fala resulta em uma requisição e um WAV mono de 24 kHz e 16 bits em `.toonforge/voice-lab/<provedor>/<lote>/<id>.wav`. O lote padrão é `teste`. Uma falha interrompe a execução e mantém a pasta reservada. Até um pedido sem resposta pode ser cobrado. Confira o histórico e separe apenas as falas pendentes em outro lote antes de autorizar novo envio.

Ouça a passagem sem legenda, confira quem fala, se a pergunta soa como pergunta e se o sotaque permanece natural. Registre apenas tomadas aprovadas pelo [fluxo de áudio](audio.md). Os testes automatizados usam respostas simuladas e não avaliam a interpretação.
