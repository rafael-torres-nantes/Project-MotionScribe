# 🎬 MotionScribe

## 👨‍💻 Projeto desenvolvido por:
[Rafael Torres Nantes](https://github.com/rafael-torres-nantes)

## Índice

* [📚 Contextualização do projeto](#-contextualização-do-projeto)
* [🛠️ Tecnologias/Ferramentas utilizadas](#%EF%B8%8F-tecnologiasferramentas-utilizadas)
* [🖥️ Funcionamento do sistema](#%EF%B8%8F-funcionamento-do-sistema)
* [🔀 Arquitetura da aplicação](#arquitetura-da-aplicação)
* [📁 Estrutura do projeto](#estrutura-do-projeto)
* [📌 Como executar o projeto](#como-executar-o-projeto)
* [🕵️ Dificuldades Encontradas](#%EF%B8%8F-dificuldades-encontradas)

## 📚 Contextualização do projeto

**MotionScribe** transforma um áudio ou vídeo de origem em uma cena de motion graphics
renderizada — transcrição automática, planejamento de cena assistido, construção frame-a-frame
e render final — com **dois pontos de aprovação humana** no meio do caminho, para que nada
avance para a etapa seguinte sem revisão. O pipeline roda inteiro via CLI local, sem interface
web e sem serviço externo pago: transcrição por **faster-whisper**, composição de frame por
**Pillow** e encode/mux por **ffmpeg**.

## 🛠️ Tecnologias/Ferramentas utilizadas

[<img src="https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white">](https://www.python.org/)
[<img src="https://img.shields.io/badge/Pillow-3776AB?logo=python&logoColor=white">](https://python-pillow.org/)
[<img src="https://img.shields.io/badge/FFmpeg-007808?logo=ffmpeg&logoColor=white">](https://ffmpeg.org/)
[<img src="https://img.shields.io/badge/faster--whisper-FFD21E?logo=huggingface&logoColor=black">](https://github.com/SYSTRAN/faster-whisper)
[<img src="https://img.shields.io/badge/yt--dlp-FF0000?logo=youtube&logoColor=white">](https://github.com/yt-dlp/yt-dlp)
[<img src="https://img.shields.io/badge/PyYAML-black?logo=yaml&logoColor=white">](https://pyyaml.org/)
[<img src="https://img.shields.io/badge/pytest-0A9EDC?logo=pytest&logoColor=white">](https://docs.pytest.org/)

## 🖥️ Funcionamento do sistema

O pipeline é uma sequência de cinco comandos de CLI, cada um validando pré-condições antes de
prosseguir (`controllers/pipeline_controller.py` orquestra a ordem TR → PL → SB → RD → LB):

1. **`transcribe`** (`services/transcriber_service.py`) — extrai áudio da fonte (arquivo ou
   URL via `yt-dlp`) e transcreve com `faster-whisper`, gravando `transcript.json` com
   timestamp por palavra.
2. **`plan`** (`services/scene_planner_service.py`) — gera `scene-plan.md` a partir do
   transcript, com front-matter YAML `approved: false` por padrão.
   * 🔒 **Gate humano 1** — o comando `build` recusa rodar enquanto `approved` não for `true`
     no front-matter. Aprovação manual (editar o arquivo) ou via `build --approve`.
3. **`build`** (`services/scene_builder_service.py`) — constrói os frames de cada cena com
   Pillow, aplicando fade-in, easing de escala/posição e texto sincronizado por palavra a
   partir do plano aprovado.
4. **`render`** (`services/renderer_service.py`) — chama `ffmpeg` via `subprocess` para
   codificar os frames e fazer o mux do áudio, gerando `render-review.md` com
   `approved: false` por padrão.
   * 🔒 **Gate humano 2** — o comando `save` recusa salvar na biblioteca enquanto
     `render-review.md` não estiver `approved: true`.
5. **`save`** (`services/library_service.py`) — copia o vídeo final e os metadados de origem
   (transcript, plano, data) para `scenes_library/`, indexado por identificador único.

**Utilitários**: `utils/front_matter.py` (parse/escrita do YAML de gate) e
`utils/cli_args.py` (parsing de flags da CLI). **Modelos**: `models/transcript_model.py`
(`Word`, `Transcript`) e `models/scene_plan_model.py`.

## 🔀 Arquitetura da aplicação

`cli.py` é o único ponto de entrada e verifica, antes de qualquer import pesado
(`faster-whisper`/`torch`), se o processo está rodando dentro do venv esperado
(`.venv-motionscribe`) — nunca instalação global. Cada comando delega para o
`PipelineController`, que por sua vez delega para o serviço da etapa correspondente. Os dois
gates humanos são resolvidos por front-matter YAML em Markdown local (`scene-plan.md` e
`render-review.md`), sem painel web: o Rafael edita o arquivo ou passa `--approve`.

**Decisão de design — Pillow + ffmpeg em vez de MoviePy/manim/OpenCV**
(`docs/planning/design.md`, seção a): `ffmpeg` já é dependência obrigatória do pipeline
(extração de áudio na transcrição), então reaproveitá-lo para encode e mux evita somar o
MoviePy por cima. Pillow dá controle determinístico de cada frame — fade-in é canal alpha por
frame, scale/spring é uma função de easing aplicada por frame, e texto sincronizado por
palavra é apenas consultar quais `Word` do transcript estão ativas no timestamp do frame N —
sem a camada de abstração de clipe que o MoviePy exige e que teria que ser contornada de
qualquer forma para efeito customizado.

## 📁 Estrutura do projeto

```
.
├── cli.py                          # entrypoint único (transcribe/plan/build/render/save)
├── controllers/
│   └── pipeline_controller.py      # orquestra TR -> PL -> SB -> RD -> LB
├── services/
│   ├── transcriber_service.py      # transcrição (faster-whisper + yt-dlp)
│   ├── scene_planner_service.py    # geração de scene-plan.md (gate 1)
│   ├── scene_builder_service.py    # construção de frames por cena (Pillow)
│   ├── renderer_service.py         # encode/mux (ffmpeg) + render-review.md (gate 2)
│   └── library_service.py          # save na scenes_library/
├── models/
│   ├── transcript_model.py
│   └── scene_plan_model.py
├── utils/
│   ├── front_matter.py             # parse/escrita do YAML de gate
│   └── cli_args.py
├── config/
│   └── settings.py
├── tests/                          # suíte pytest (gates, isolamento RNF, args)
├── scenes_library/                 # biblioteca de cenas aprovadas (.gitkeep versionado)
├── docs/
│   ├── planning/                   # requirements.md, design.md
│   └── implementation/             # phase-1-pipeline.md
├── .env.example
├── requirements.txt
├── setup_venv.ps1
└── README.md
```

## 📌 Como executar o projeto

1. **Clone o repositório:**
   ```bash
   git clone https://github.com/rafael-torres-nantes/Project-MotionScribe.git
   ```

2. **Crie o venv e instale as dependências:**
   ```powershell
   .\setup_venv.ps1
   .venv-motionscribe\Scripts\activate
   ```

3. **Copie e preencha o `.env`:**
   ```bash
   cp .env.example .env
   ```

4. **Rode o pipeline, etapa por etapa:**
   ```bash
   python cli.py transcribe --source <url-ou-arquivo> --output transcript.json
   python cli.py plan --transcript transcript.json --output scene-plan.md
   # revise e aprove scene-plan.md (approved: true) antes de continuar
   python cli.py build --plan scene-plan.md --transcript transcript.json --output build
   python cli.py render --build-dir build --audio <audio> --output output
   # revise e aprove output/render-review.md antes de salvar
   python cli.py save --review output/render-review.md --library scenes_library
   ```

## 🕵️ Dificuldades Encontradas

- **Bypass de gate humano via parsing frouxo de YAML:** valores booleanos do YAML 1.1 como
  `TRUE`, `yes` e `on` não eram normalizados como `true`/`false` explícito, permitindo que um
  front-matter mal formado passasse pelo gate sem aprovação real. Corrigido em
  `utils/front_matter.py` com normalização estrita do campo `approved`, coberto por
  `tests/test_gate_security.py`.
- **Escolha de biblioteca de motion graphics:** MoviePy, manim e OpenCV foram avaliados e
  descartados por peso de dependências, API instável ou renderização de texto inferior —
  Pillow + `ffmpeg` via `subprocess` deu controle frame-a-frame determinístico sem dependência
  extra, já que `ffmpeg` era obrigatório pelo próprio passo de transcrição.
