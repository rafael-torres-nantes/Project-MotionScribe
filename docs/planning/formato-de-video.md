# Formato de vídeo deste repositório

Decidido em 29/10/2026: os vídeos do Rafael têm cinco formatos, cada um com um repositório
só em `Criacao-de-Conteudo` e uma skill global. Mapa completo em `../../../README.md`.
Nenhum repositório de vídeo novo nasce fora desses cinco.


**Formato 3 de 5** — animação simples desenhada (sketchbook). Skill: `video-sketchbook`.

## O que já existe

CLI `transcribe`, `plan`, `build`, `render`, `save`, com dois portões (`approved: true` no
front-matter) e testes em `tests/`. O construtor (`services/scene_builder_service.py`) desenha em
Pillow e só sabe `fade_in_text`. Peças do `animate` já funcionam fora do repositório (precedente:
os três porquinhos).

## Lacunas, nesta ordem

1. **Trocar o construtor em Pillow pelo `animate`.** `build` gera `pieces/<nome>/` a partir do
   `scene-plan.md` aprovado e chama `tools/build.mjs`; `render` chama `tools/export.mjs --share` e
   `tools/review.mjs`. Não estender o Pillow nesse meio-tempo.
2. **`plan` escreve o `brief.md` do `animate`** (estilo, batidas, plano de som) além do
   `scene-plan.md`.
3. **`save` guarda a peça aprovada** em `scenes_library/<nome>/` com `brief.md` e `LOG.md`.
4. **`docs/current-state/` vazio:** documentar o pipeline atual.

## Pronto quando

Uma história curta sai de `transcribe` a `save` com o `review.mjs` do `animate` passando.
