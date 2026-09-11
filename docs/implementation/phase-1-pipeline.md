# Fase 1 — Pipeline completo (backend_engineer)

Implementado sobre o scaffold do `software_architect`, sem reabrir a
arquitetura de `docs/planning/design.md`.

## Entregue

- `utils/cli_args.py` — `value_after`/`has_flag` com checagem explícita de
  presença da flag (RNF-01), com testes em `tests/test_cli_args.py`.
- `utils/front_matter.py` (novo, necessário) — parse/dump de front-matter
  YAML compartilhado por `scene-plan.md` e `render-review.md`; front-matter
  ausente/malformado nunca lança exceção.
- `models/transcript_model.py`, `models/scene_plan_model.py` — `Word`,
  `Transcript`, `ScenePlan` com load/save no schema do design.md.
- `services/transcriber_service.py` — `yt-dlp` (URL) / `ffmpeg` (arquivo
  local) para extrair WAV 16kHz mono, `faster-whisper` (CPU/int8 por
  padrão — risco de build CUDA do design.md resolvido assim, GPU opcional
  via `WHISPER_DEVICE=cuda`) para timestamp por palavra.
- `services/scene_planner_service.py` — agrupa palavras por pausa de fala
  (>0.6s) ou duração máxima (5s) em cenas; corpo do plano é só a
  transcrição literal do trecho (RNF-03).
- `services/scene_builder_service.py` — Pillow puro: fade-in por alpha,
  scale por easing ease-out, texto ativo por `Word.is_active_at`.
- `services/renderer_service.py` — `ffmpeg` via subprocess: encode por
  cena, concat demuxer, mux de áudio original, preview e
  `render-review.md`.
- `services/library_service.py` — `save` com gate RF-11 e overwrite
  explícito RF-13.
- `controllers/pipeline_controller.py` + `cli.py` — dispatch de
  `transcribe/plan/build/render/save`, gates RF-05/06/06b/07/10/11,
  no-op idempotente RNF-05, checagem de venv RNF-02 antes de qualquer
  import pesado.
- `.venv-motionscribe/` criado no repo, `setup_venv.ps1` para recriar.

## Smoke test rodado (ponta a ponta, ver relatório da sessão)

`transcribe → plan → build --approve → render → aprovar render-review.md
manualmente → save --overwrite`, com áudio sintetizado localmente (SAPI do
Windows). MP4 real gerado (1080x1920, 24fps, áudio AAC mixado). Gates
RF-05, RF-07 e RF-11 confirmados recusando com exit code != 0 quando
`approved` não é `true`; RNF-05 confirmado como no-op.

## Faltando / risco aberto

- Mux de efeito sonoro por ação (`-itsoffset` por SFX) não implementado —
  `RendererService.mux_audio` hoje só mixa o áudio original. Necessário
  quando um `scene-plan.md` real tiver `sfx` != null.
- `venv-motionscribe`/binários `yt-dlp`/`ffmpeg` de URL real não testados
  nesta sessão (smoke test usou arquivo local sintético).
