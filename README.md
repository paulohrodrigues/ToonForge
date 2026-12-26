# ToonForge

Estúdio de animação orientado por conversa no Codex. Você dirige a criação. O projeto guarda as decisões, organiza o trabalho por especialidade e oferece um compositor 2D local para testar e exportar cenas.

## Primeira conversa

Em Linux x86-64 com Git, curl, sha256sum e unzip ou uv, instale uma vez, sem sudo.

```sh
curl -fsSL https://raw.githubusercontent.com/paulohrodrigues/ToonForge/main/install.sh | sh
export PATH="$HOME/.local/bin:$PATH"
mkdir meu-desenho
cd meu-desenho
TF studio
```

O instalador cria o lançador em `~/.local/bin/TF`. A primeira execução de `TF studio` ou `TF init` baixa a versão atual do repositório e prepara Python 3.12, Pillow, resvg-py e FFmpeg em `.toonforge/` na pasta atual. Requer internet durante a preparação. O projeto local mantém a versão instalada. Use uma pasta nova e abra apenas projetos de confiança. O comando TF executa o código local do projeto.

`TF studio` abre o Codex CLI já instalado e autenticado. Se prefere a interface gráfica, use `TF init` e depois abra a pasta no Codex. O questionário também funciona sem IA. Use Enter nas decisões em aberto. Para projetos criados pelo questionário, execute `TF studio` quando quiser retomar a conversa.

> Quero uma série de comédia sobre dois astrônomos de uma cidade pequena. Um acredita em tudo, o outro desconfia até do relógio. Proponha três conflitos para o piloto. Ainda não escolha um.

> Fico com o segundo. Registre essa decisão e escreva o roteiro do piloto com um minuto. Peça à direção de arte e ao elenco propostas para o observatório e os protagonistas.

> Mantenha o visual. Reduza as falas pela metade e monte um animatic com cartelas para eu avaliar o ritmo.

## Como o estúdio funciona

O [guia da coordenação](studio/AGENTS.md) é instalado em AGENTS.md. A sessão principal interpreta o pedido e integra o trabalho. As [skills](skills) descrevem os métodos. Os [agentes](studio/agents) definem responsabilidades e áreas de escrita.

| Responsabilidade | Skill | Entrega |
| --- | --- | --- |
| Coordenação | toonforge-studio | Prévia, decisões e integração |
| Roteiro | toonforge-writer | Argumento, arcos e diálogos |
| Direção de arte | toonforge-art | Paleta, cenários e objetos |
| Elenco | toonforge-cast | Modelos, poses e articulações |
| Storyboard | toonforge-board | Planos, câmera e tempos |
| Som | toonforge-sound | Marcações, sincronização e mixagem |
| Animação | toonforge-animation | Camadas, quadros e composição |
| Revisão | toonforge-review | Problemas por tempo e conferência do corte |

A delegação depende das permissões e recursos da sessão Codex. Uma sessão também pode executar os papéis em sequência. As skills ficam em .agents/skills e .claude/skills. A configuração dos especialistas fica em .codex/agents. O instalador preserva instruções e skills existentes. Confira eventuais colisões indicadas por `TF setup`.

## O que fica na produção

- `bible/show.json` é a fonte editável. `bible/preview.md` é a prévia gerada. `TF revise` permite rever as respostas. Após editar o JSON, rode `TF revise --sync`. Cada revisão guarda um retrato em `bible/history/`.
- `writing/` reúne propostas e decisões. `design/` contém modelos, ambientes e objetos. `assets/` guarda recursos da composição.
- Em série, `seasons/s01/arc.md` acompanha o arco e `seasons/s01/episodes/s01e01/` contém o episódio. Em avulsa a unidade é `film/`.
- Cada unidade recebe argumento, storyboard, animação, áudio, revisão e timeline. Importe o roteiro com `TF script` ou escreva `script.md`. As exportações vão para `exports/`. Renderizar o mesmo destino novamente substitui o MP4 depois da validação.
- As produções vivem fora do repositório da ferramenta. O instalador não envia projetos ao GitHub. Ao usar IA considere as configurações e os custos da sua conta.

## Operação direta

Use os exemplos em pastas distintas. Escolha série no primeiro questionário e animação avulsa no segundo. Os arquivos de roteiro são seus e a importação é opcional.

```sh
TF init
TF character luna
TF season 1
TF episode 1 1
TF script ~/roteiro.md 1 1
TF shot abertura 1 1 --caption "O sinal" --frames 72
TF check 1 1
TF preview 1 1
TF render 1 1
```

```sh
TF init
TF script ~/curta.md
TF shot abertura --caption "Noite" --frames 48
TF revise --set "style=Recortes em papel azul"
TF status
TF preview
TF render
```

`TF shot geral --image assets/geral.png` adiciona uma prancha à avulsa. `TF init --from arquivo.json` aceita os campos do [exemplo](examples/bible/show.json), com mode single ou series. `TF doctor` verifica o ambiente. `TF demo` gera a vinheta abaixo sem mudar a bíblia. `TF --help` lista os comandos. Dentro de um projeto instalado, `./toonforge` é a alternativa local a TF.

![Quadro de Órbita](examples/preview.png)

## Compositor 2D

A [timeline de exemplo](examples/timeline.json) demonstra movimentos. Os planos em shots usam id único, frames, background e layers do fundo para a frente. Em cada camada, keys começa no quadro zero. Cada linha é `[quadro, centroX, centroY, escala, rotaçãoHoráriaEmGraus, opacidade]`. A origem fica no canto superior esquerdo. A última pose permanece até o corte. ease aceita smooth, linear ou hold.

| type | Campos adicionais |
| --- | --- |
| rect, ellipse | size em pixels [largura, altura], color |
| text | text, size, color |
| image | src com caminho local |
| sequence | files em ordem, uma imagem por quadro |

Os caminhos partem da raiz da produção. Para áudio opcional, informe audio no nível de shots com uma mixagem WAV PCM iniciada no quadro zero. A exportação H.264 usa o tamanho e fps da bíblia. A prévia reduz a largura para até 800 pixels. A composição aceita sequências externas, inclusive quadros renderizados em 3D. Roteiro e fichas orientam a equipe. A criação de ilustrações, vozes, rigs e atuação depende de recursos disponíveis e direção artística. O compositor exige planos e recursos explícitos.

## Godot 4

Para renderizar uma cena principal já animada, use `TF render --godot film/animation/godot` ou `TF render 1 1 --godot caminho/do/projeto` em séries. A Godot fornece a imagem. O ToonForge aplica a duração, a resolução, os fps e a mixagem da produção. Consulte o [guia do Movie Maker](docs/godot.md) para escolher o formato de captura e conferir a entrega.

## Som e dublagem

Leia o [guia de áudio](docs/audio.md). TF sound prepara as falas e os efeitos. A geração usa Codex com Sound. TF library e TF take aceitam gravações locais. TF mix monta o WAV e calcula poses de boca. TF review verifica também a trilha do vídeo. A versão 0.3 adiciona NumPy ao ambiente isolado.

O [laboratório de dublagem](docs/voice-lab.md) permite ensaiar falas separadas com ElevenLabs ou Gemini. Por padrão, a conferência é offline.

## Desenvolvimento

```sh
uv sync --locked --python 3.12
.venv/bin/python -m unittest discover -s tests -v
sh project.sh "$(mktemp -d)"
```

MIT. A fonte DejaVu Sans conserva sua [licença própria](src/LICENSE-DejaVu.txt).

## Do roteiro ao primeiro corte

Em um projeto avulso, escreva em `film/script.md` ou importe o arquivo com `TF script`. A versão 0.2 lê esta convenção opcional.

```text
# A ligação
[2s] Um telefone começa a piscar.
LIA — Alô?
[2.5s] MAR — Sou eu. Não desligue.
```

```sh
TF board --apply
TF preview
TF render
TF review
```

Em série use, por exemplo, `TF board 1 2 --apply` e `TF review 1 2`. Sem duração explícita, cada fala ganha uma estimativa de leitura de no mínimo 1,6 segundo. Linhas sem duração ou separador de diálogo ficam de fora. Cada execução atualiza a proposta `storyboard/board.json` e o mapa `storyboard/timing.md`. A opção --apply só preenche uma timeline vazia. Use as cartelas para ajustar o ritmo antes de ilustrar. Depois de inserir planos ou mudar durações, atualize o plano de montagem.

Camadas image aceitam SVG autocontido via [resvg-py](https://pypi.org/project/resvg-py/). Fontes externas e referências a outros arquivos ficam fora deste fluxo. Para repetir um ciclo curto em sequence defina `"loop": true`. Sem essa opção a contagem dos arquivos deve coincidir com a duração do plano.

Após renderizar, `TF review` decodifica o MP4, compara resolução, fps e contagem com o projeto e cria painéis de até 12 planos por página na pasta review. Use inspection.json para localizar os quadros amostrados. Os painéis mostram o centro de cada plano. Confira também movimentos, cortes, texto e som. Execute uma nova renderização após mudar os recursos, mesmo que a duração seja idêntica.

### Revisão do elenco antes da animação

Para comparar duas versões estáticas do elenco, preserve a anterior em outra pasta. Cada pasta contém um subdiretório por personagem ou variante, com as vistas PNG transparentes diretamente nele ou em `turnaround/`. A ordem padrão é `frente`, `tres-quartos-direita`, `perfil-direito`, `costas`, `perfil-esquerdo` e `tres-quartos-esquerda`.

```sh
TF cast-review exports/v2/elenco --before exports/v1/elenco
TF cast-review exports/v2/elenco --before exports/v1/elenco --band 36 82
TF cast-review exports/v2/elenco --before exports/v1/elenco --views frente costas
```

A faixa vertical é medida em porcentagem a partir do topo da imagem. Ajuste os limites ao seu desenho. Use `--views` para indicar outros nomes sem a extensão. A cada execução, `exports/cast-review/` recebe uma pasta nova com painéis lado a lado e um `inspection.json` com a área alterada em pixels. O comando sinaliza arquivos ausentes, ilegíveis, vazios, contato com as bordas, dimensões divergentes e mudanças fora da faixa. Qualquer alerta gera saída diferente de zero. A análise visual de postura, anatomia e estilo continua a cargo da revisão.
