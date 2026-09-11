# Requisitos — MotionScribe

> Reimplementação 100% Python (sem Node/React/Remotion) da lógica conceitual do
> pipeline de vídeo do **Flick** (github.com/Creatorberry/flick): transcrição →
> planejamento de cena com gate humano → construção de cena → render → gate
> humano de revisão → biblioteca reutilizável. Notação EARS. Escopo: só a
> parte de animação/render; nenhuma dependência de Chrome headless/Node.

## RF — Requisitos Funcionais

### Transcrição

- **RF-01** — QUANDO o usuário fornecer uma URL de vídeo ou um arquivo local
  válido ao comando `transcribe`, o sistema DEVE extrair o áudio (via
  `yt-dlp`/`ffmpeg`) e gerar um `transcript.json` com timestamp de início/fim
  por palavra.
- **RF-02** — SE a extração de áudio falhar (URL inválida, arquivo
  inexistente, `ffmpeg` ausente), ENTÃO o sistema DEVE abortar com mensagem de
  erro clara e código de saída diferente de zero, sem gerar `transcript.json`
  parcial.
- **RF-03** — QUANDO a transcrição for concluída com sucesso, o sistema DEVE
  gravar `transcript.json` em disco antes de prosseguir para qualquer etapa
  seguinte do pipeline (nenhuma etapa mantém transcrição só em memória).

### Planejamento de cena e Gate Humano 1

- **RF-04** — QUANDO o comando `plan` for executado sobre um
  `transcript.json` existente, o sistema DEVE gerar `scene-plan.md` com
  front-matter YAML contendo, no mínimo, o campo `approved: false`.
- **RF-05** — ENQUANTO o campo `approved` do front-matter de `scene-plan.md`
  for `false` (ou ausente), o sistema DEVE recusar a execução do comando
  `build` sobre aquele plano, informando que o gate humano não foi cumprido.
- **RF-06** — QUANDO o usuário editar manualmente `scene-plan.md` e definir
  `approved: true` no front-matter, E chamar `build --plan <arquivo>`, o
  sistema DEVE aceitar o plano como aprovado e prosseguir.
- **RF-06b** — ONDE o usuário preferir aprovar sem editar o arquivo, o
  comando `build --plan <arquivo> --approve` DEVE reescrever o front-matter
  do arquivo apontado para `approved: true` antes de prosseguir, produzindo
  o mesmo estado do RF-06.
- **RF-07** — SE o usuário rodar `build` sem `--plan` e sem um
  `scene-plan.md` aprovado localizável no diretório de trabalho, ENTÃO o
  sistema DEVE abortar sem construir nenhuma cena.

### Construção e Render

- **RF-08** — QUANDO um `scene-plan.md` aprovado for fornecido ao comando
  `build`, o sistema DEVE construir uma cena de animação por entrada de cena
  do plano, usando os timestamps por palavra do `transcript.json` associado
  para sincronizar texto e efeito sonoro.
- **RF-09** — QUANDO a construção de todas as cenas de um plano for
  concluída, o comando `render` DEVE compor as cenas em um único arquivo de
  vídeo final e gravar um preview local (imagem ou clipe curto) para revisão
  humana.
- **RF-10** — QUANDO o render for concluído, o sistema DEVE PARAR e aguardar
  aprovação humana explícita antes de mover o vídeo/cena para a biblioteca
  reutilizável — o mecanismo de aprovação é o mesmo do RF-06/RF-06b, aplicado
  a um `render-review.md` gerado ao lado do vídeo renderizado (front-matter
  `approved: false` por padrão).
- **RF-11** — SE o usuário rodar `save` sobre um `render-review.md` cujo
  campo `approved` não seja `true`, ENTÃO o sistema DEVE recusar salvar na
  biblioteca e informar o motivo.

### Biblioteca reutilizável

- **RF-12** — QUANDO `render-review.md` estiver com `approved: true` e o
  usuário rodar `save`, o sistema DEVE copiar a cena (arquivo de vídeo +
  metadados) para `scenes_library/`, indexada por um identificador único e
  metadados de origem (transcript, plano, data).
- **RF-13** — SE já existir uma entrada na biblioteca com o mesmo
  identificador, ENTÃO o sistema DEVE recusar sobrescrever silenciosamente e
  exigir confirmação explícita (`--overwrite`) para substituir.

## RNF — Requisitos Não-Funcionais (constraints herdadas dos 3 bugs do Flick)

- **RNF-01 (parsing de CLI)** — O sistema DEVE checar explicitamente se uma
  flag existe na lista de argumentos (`if flag in args`, ou equivalente que
  teste o índice antes de somar) antes de indexar o valor seguinte a ela. É
  PROIBIDO o padrão `args[args.index(flag) + 1]` sem checagem prévia de
  presença — esse padrão, no Flick, faz `-1 + 1 = 0` capturar `args[0]` por
  engano quando a flag não existe. Toda função de parsing do projeto (ver
  `utils/cli_args.py`) DEVE ter teste cobrindo o caso "flag ausente".
- **RNF-02 (isolamento de ambiente)** — O sistema DEVE rodar dentro de um
  venv Python dedicado ao projeto (nunca instalação global/`pip install
  --user`). QUANDO o entrypoint (`cli.py`) for executado, o sistema DEVE
  verificar se está rodando dentro do venv esperado (ver design.md, seção
  "Estratégia de venv") e SE não estiver, ENTÃO DEVE abortar com instrução
  de ativação, antes de importar qualquer dependência pesada (Whisper/Torch).
- **RNF-03 (sem auto-propaganda)** — O sistema NÃO DEVE, em nenhuma saída
  (prompt de agente, mensagem de CLI, documentação gerada, `scene-plan.md`,
  README), mencionar, recomendar, linkar ou sugerir produto comercial de
  terceiro, próprio ou de qualquer autor de skill/biblioteca de referência.
  QUALQUER string de saída do pipeline DEVE ser revisável sem encontrar URL
  ou nome de produto que não seja do próprio MotionScribe ou de dependência
  técnica citada por necessidade (ex.: "erro do ffmpeg").
- **RNF-04 (sem microsserviço)** — O sistema DEVE rodar como CLI Python
  monolítica de processo único; é PROIBIDO introduzir fila de mensagens,
  servidor HTTP interno ou orquestração distribuída para um pipeline que
  roda localmente e sequencialmente (KISS/YAGNI).
- **RNF-05 (idempotência de gate)** — Rodar `build`/`save` repetidamente
  sobre o mesmo plano/render já aprovado NÃO DEVE re-executar a etapa
  anterior nem exigir nova aprovação — o sistema DEVE detectar o estado já
  aprovado e ser um no-op informativo se a saída já existir, a menos que
  `--force` seja passado.

## Fluxos de erro (happy path é fácil; aqui é onde importa)

| Cenário | Comportamento exigido |
|---|---|
| `ffmpeg`/`yt-dlp` ausente do PATH/venv | RF-02: abortar, código ≠ 0, sem `transcript.json` parcial |
| `scene-plan.md` sem front-matter YAML | Tratar como `approved: false` (RF-05) — nunca crashar |
| Flag desconhecida na CLI | RNF-01: erro explícito "flag desconhecida", nunca capturar `args[0]` |
| Venv errado/ausente | RNF-02: abortar antes de importar Whisper/Torch |
| `save` sem `render-review.md` aprovado | RF-11: recusar, informar motivo |
| Reexecução de `build` já aprovado | RNF-05: no-op informativo, sem novo gate |

## Fora de escopo (YAGNI — não construir agora)

- Edição colaborativa multi-usuário do `scene-plan.md`.
- Renderização distribuída/paralela em cluster.
- Interface web — o gate humano é feito editando Markdown local, não painel.
- Suporte a linguagem de transcrição além do que o modelo Whisper local já
  cobre nativamente.
