# Design — MotionScribe

> Depende de `docs/planning/requirements.md`. Nenhuma decisão aqui contradiz
> um RF/RNF de lá; se contradisser, o requirements.md está desatualizado e
> deve ser corrigido primeiro.

## (a) Biblioteca de motion graphics — decisão

**Escolhido: Pillow (composição frame-a-frame) + `ffmpeg` via `subprocess`
(encode do vídeo e mux de áudio), sem MoviePy/manim/OpenCV como dependência
de motion graphics.**

| Opção | Fade-in | Scale/spring | Texto por palavra | Peso | Veredito |
|---|---|---|---|---|---|
| MoviePy | Fácil (`fadein`) | Via função `lambda t` em `resize`/`set_position`, mas API instável entre v1/v2 | Um `TextClip` por palavra, funciona | ~15 dependências transitivas (imageio, decorator, proglog…) | Descartado — reembala ffmpeg com API que já teria que ser contornada para efeito custom |
| Pillow puro + ffmpeg | Alpha por frame, controle total | Função de easing aplicada a tamanho/posição por frame, controle total | Iterar `Word` do transcript e decidir ativas no frame N | Mínimo — Pillow + binário ffmpeg (já é dependência do RF-01) | **Escolhido** |
| manim | Possível, mas verboso | Nativo, mas voltado a animação matemática | Não é o caso de uso dele | LaTeX + Cairo/OpenGL — pesado | Descartado — overkill para legenda/caption de vídeo curto |
| OpenCV | Manual | Manual | Renderização de texto TrueType pior que Pillow (sem antialiasing de qualidade) | Médio | Descartado — perde em exatamente o que mais importa (texto) |

**Justificativa (3-5 frases):** `ffmpeg` já é dependência obrigatória do
pipeline pelo RF-01 (extração de áudio), então reaproveitá-lo para encode e
mux elimina uma segunda dependência pesada em vez de somar o MoviePy por
cima. Pillow dá controle determinístico de cada frame — fade-in é canal
alpha por frame, scale/spring é uma função de easing aplicada ao tamanho da
fonte/imagem por frame, e texto sincronizado por palavra é apenas consultar
quais `Word` do `transcript.json` estão ativas no timestamp do frame N —
sem a camada de abstração de clipe que o MoviePy exige e que teria que ser
contornada de qualquer forma para efeito custom. manim é otimizado para
animação matemática (LaTeX/Cairo) e OpenCV renderiza texto pior que Pillow;
nenhum dos dois serve melhor o caso de uso do que Pillow+ffmpeg. Efeito
sonoro por ação é resolvido no mux final do `ffmpeg` (múltiplos inputs de
áudio com `-itsoffset` no timestamp da ação), sem precisar de biblioteca de
áudio dedicada.

## (b) Diagrama de componentes (C4-lite)

```mermaid
flowchart TB
    subgraph CLI_Layer["CLI"]
        CLI[cli.py]
    end

    subgraph Controllers
        PC[PipelineController]
    end

    subgraph Services
        TR[TranscriberService]
        PL[ScenePlannerService]
        SB[SceneBuilderService]
        RD[RendererService]
        LB[LibraryService]
    end

    subgraph HumanGates["Gates Humanos (arquivo Markdown)"]
        GP{{scene-plan.md<br/>approved?}}
        GR{{render-review.md<br/>approved?}}
    end

    subgraph Storage
        TJ[(transcript.json)]
        SL[(scenes_library/)]
        PV[[Preview local]]
    end

    CLI --> PC
    PC --> TR --> TJ
    PC --> PL
    PL --> GP
    GP -- approved: true --> SB
    SB --> RD
    RD --> PV
    RD --> GR
    GR -- approved: true --> LB
    LB --> SL
```

## (c) Modelo de dados

### `transcript.json`

```json
{
  "source": "caminho ou URL de origem",
  "language": "en",
  "duration_sec": 42.8,
  "words": [
    {
      "text": "hello",
      "start": 0.12,
      "end": 0.45,
      "confidence": 0.98
    }
  ]
}
```

| Campo | Tipo | Obrigatório | Regra |
|---|---|---|---|
| `source` | string | sim | URL original ou caminho local do arquivo de origem |
| `language` | string | sim | Código ISO 639-1 detectado/forçado pelo Whisper |
| `duration_sec` | float | sim | Duração total do áudio em segundos |
| `words[].text` | string | sim | Palavra transcrita, sem pontuação de borda |
| `words[].start` | float | sim | Segundo de início, `>= 0` |
| `words[].end` | float | sim | Segundo de fim, `> start` |
| `words[].confidence` | float | não | `0.0`–`1.0`; ausência não bloqueia o pipeline |

### `scene-plan.md` (front-matter YAML + corpo Markdown)

```yaml
---
transcript: transcript.json
approved: false          # RF-05: gate humano — só true libera `build`
approved_by: null
approved_at: null
scenes:
  - id: scene-01
    start: 0.0
    end: 4.2
    action: fade_in_text  # nome de ação reconhecida pelo SceneBuilderService
    sfx: null             # caminho de efeito sonoro opcional, ou null
---

## scene-01

Descrição em linguagem natural do que a cena deve comunicar (para revisão
humana antes de aprovar).
```

| Campo (front-matter) | Tipo | Regra |
|---|---|---|
| `transcript` | string | Caminho relativo para o `transcript.json` de origem |
| `approved` | bool | **Único campo que RF-05/RF-06 consultam para liberar `build`** |
| `approved_by` / `approved_at` | string \| null | Preenchidos por `build --approve` (RF-06b); informativos |
| `scenes[].id` | string | Único dentro do arquivo |
| `scenes[].start` / `end` | float | Em segundos, referenciando o `transcript.json` |
| `scenes[].action` | string | Nome de ação que o `SceneBuilderService` sabe construir |
| `scenes[].sfx` | string \| null | Caminho de efeito sonoro a mixar no timestamp da ação |

### `render-review.md` (mesmo mecanismo de gate, aplicado ao RF-10/RF-11)

```yaml
---
video_path: output/video-final.mp4
preview_path: output/preview.png
approved: false
approved_by: null
approved_at: null
---
```

## (d) Estrutura de pastas (scaffold já gerado, backend_engineer preenche a lógica)

```text
Project-MotionScribe/
├── cli.py                         # entrypoint único (argparse + dispatch)
├── controllers/
│   └── pipeline_controller.py     # orquestra TR -> PL -> SB -> RD -> LB
├── services/
│   ├── transcriber_service.py     # RF-01/02/03
│   ├── scene_planner_service.py   # RF-04
│   ├── scene_builder_service.py   # RF-08 (Pillow, por cena)
│   ├── renderer_service.py        # RF-09/10 (ffmpeg encode+mux)
│   └── library_service.py         # RF-12/13
├── models/
│   ├── transcript_model.py        # Word, Transcript
│   └── scene_plan_model.py        # ScenePlan
├── config/
│   └── settings.py                # os.getenv() com defaults, sem hardcode
├── utils/
│   └── cli_args.py                # RNF-01 — value_after() com checagem de índice
├── scenes_library/                 # RF-12 — biblioteca reutilizável
└── docs/                          # current-state / planning / implementation
```

Cada arquivo em `controllers/`, `services/` e `models/` expõe **uma classe**
(regra 01-python-standards.md), nunca função solta no nível de módulo — os
placeholders já gerados seguem esse formato.

## (e) Estratégia de venv (RNF-02)

- **Nome do venv:** `.venv-motionscribe`, criado dentro do próprio
  repositório (`python -m venv .venv-motionscribe`) — o venv em si é leve;
  o que é pesado são os *pacotes* (`torch`, `faster-whisper`).
- **Onde os pesos do modelo Whisper ficam:** fora do repositório e fora do
  venv, em `F:\AI-Models\whisper\<tamanho-do-modelo>` (regra 09,
  01-python-standards.md — checkpoint de ML nunca dentro do repo). Caminho
  lido via `os.getenv("WHISPER_MODEL_DIR", r"F:\AI-Models\whisper")`.
- **`requirements.txt`** já gerado no scaffold com os pacotes previstos
  (`faster-whisper`, `yt-dlp`, `python-dotenv`, `Pillow`); versões exatas
  ficam a cargo do backend_engineer ao implementar.
- **Como o CLI verifica que está dentro do venv certo:** `cli.py` deve, antes
  de importar `faster_whisper`/`torch`, checar duas condições — (1)
  `sys.prefix != sys.base_prefix` (padrão da stdlib para detectar venv
  ativo) e (2) o nome final do `sys.prefix` bater com `.venv-motionscribe`.
  Se qualquer uma falhar, abortar imediatamente com a instrução de ativação
  (`python -m venv .venv-motionscribe` + `pip install -r requirements.txt`),
  **antes** de importar qualquer dependência pesada — isso cobre o RNF-02
  literalmente (checagem ocorre antes do import custoso).
- **`.env.example`** já gerado no scaffold com `MOTIONSCRIBE_VENV_NAME` e os
  binários externos (`YTDLP_BIN`, `FFMPEG_BIN`) — nunca chumbados no código
  (regra 09).

## Riscos abertos

| Risco | Status |
|---|---|
| `faster-whisper` + `torch` podem não ter build CUDA compatível com a GPU da máquina (RTX 5060 Ti) | ❌ aberto — backend_engineer confere na implementação |
| Sincronização de efeito sonoro via `-itsoffset` do ffmpeg pode exigir um input de áudio por efeito (limite prático de mixagem em cenas com muitos efeitos simultâneos) | ⚠️ parcial — funciona para poucos SFX por cena; validar com caso real |
| Front-matter YAML malformado em `scene-plan.md` editado à mão | ✅ resolvido no requirements.md — RF-05 trata ausência/malformação como `approved: false` |
