# Plano de produção sonora · 0.3

## Escopo e critérios de aceite

1. **Elenco e acervo.** Manter referências de voz por produção, independentes dos episódios. Indexar WAVs locais com chave e procedência. Impedir colisão de chaves, caminhos externos e publicação de referências privadas. Um mesmo efeito deve funcionar em duas cenas sem duplicar o áudio.
2. **Roteiro e geração.** Associar cada fala ao plano pelo identificador pNNN do storyboard. Usar a montagem atual para os tempos, incluindo planos de reação. Gerar uma fila para o Sound na sessão do Codex, com voz, texto, direção, duração e destino. Incluir efeitos e ambiente. Separar a solicitação da execução, nunca salvar uma voz pessoal sem consentimento e não repetir um pedido incerto. O terminal isolado deve aceitar gravações sem depender de conta externa.
3. **Edição.** Posicionar em quadros, converter fronteiras para amostras a 48 kHz, aceitar ganho, repetição, fades e redução do fundo durante falas. Tratar risada individual como atuação e plateia como ambiente. Não cortar fala longa, substituir áudio anterior ou ignorar arquivos ausentes sem aviso.
4. **Boca.** Analisar o áudio de cada voz separadamente. Oferecer níveis de abertura locais e visemas opcionais com Rhubarb. Usar boca fechada nas pausas e deixar poses e posição sob controle da arte. Verificar uma sequência renderizada.
5. **Entrega.** Exportar mix estéreo e mapa de bocas em versão própria, atualizar a timeline por substituição atômica depois do sucesso. Manter o modo silencioso e o WAV legado. Verificar trilha AAC e duração no MP4 final. Sinalizar resultados desatualizados.
6. **Revisão.** Executar testes de regressão, casos de erro, mistura real de fala e efeito, decodificação do MP4 e audição do resultado. Examinar o diff e a instalação limpa da CI. Publicar por PR e verificar a revisão que entrou na main.

A geração depende da integração Sound da sessão. Python cuida da preparação, edição e validação locais. As produções reais, vozes privadas e arquivos de continuação ficam fora do repositório.
