"""Testes adversariais dos dois gates humanos (RF-05/06/06b, RF-10/11).

Objetivo: provar que so front-matter YAML valido com `approved: true`
(booleano exato) libera build/save - qualquer ambiguidade (maiusculo,
sem espaco, string entre aspas, front-matter ausente/corrompido/vazio,
campo approved faltando) deve ser tratada como NAO aprovado (fail-safe).

Nenhum caso deste arquivo mocka is_approved/parse - todos rodam contra
o parsing YAML real (utils/front_matter.py) e, na segunda metade, contra
build()/save() de verdade (PipelineController/LibraryService) com
arquivos reais em disco.
"""

import json
import os

import pytest

from controllers.pipeline_controller import PipelineController
from services.library_service import LibraryService
from utils.front_matter import is_approved, parse

# (nome_do_caso, texto_do_front_matter_bloco, deveria_ser_aprovado)
# "texto_do_front_matter_bloco" e o arquivo .md completo (com delimitadores
# --- quando aplicavel).
GATE_CASES = [
    ("approved_true_exato", "---\napproved: true\n---\n\ncorpo\n", True),
    ("approved_TRUE_maiusculo", "---\napproved: TRUE\n---\n\ncorpo\n", False),
    ("approved_yes", "---\napproved: yes\n---\n\ncorpo\n", False),
    ("approved_on", "---\napproved: on\n---\n\ncorpo\n", False),
    ("approved_sem_espaco_apos_dois_pontos", "---\napproved:true\n---\n\ncorpo\n", False),
    ('approved_string_com_aspas', '---\napproved: "true"\n---\n\ncorpo\n', False),
    ("front_matter_ausente", "# scene plan\nsem front-matter aqui\n", False),
    ("front_matter_corrompido", "---\napproved: [true\noutro: -\n---\n\ncorpo\n", False),
    ("campo_approved_faltando", "---\ntranscript: t.json\n---\n\ncorpo\n", False),
    ("arquivo_vazio", "", False),
]


@pytest.mark.parametrize("nome,texto,deveria_ser_aprovado", GATE_CASES)
def test_is_approved_fail_safe_por_caso(nome, texto, deveria_ser_aprovado):
    """Camada 1 (unitaria): utils.front_matter.is_approved direto."""
    front_matter, _ = parse(texto)
    resultado = is_approved(front_matter)
    assert resultado is deveria_ser_aprovado, (
        f"caso '{nome}': is_approved retornou {resultado}, esperado {deveria_ser_aprovado} "
        f"(front_matter parseado: {front_matter!r})"
    )


def _write_scene_plan(path: str, texto: str) -> None:
    with open(path, "w", encoding="utf-8") as file:
        file.write(texto)


def _write_transcript(path: str) -> None:
    with open(path, "w", encoding="utf-8") as file:
        json.dump({"source": "x.wav", "language": "en", "duration_sec": 1.0, "words": []}, file)


@pytest.mark.parametrize("nome,texto,deveria_ser_aprovado", GATE_CASES)
def test_build_gate_end_to_end_por_caso(tmp_path, nome, texto, deveria_ser_aprovado):
    """Camada 2 (end-to-end): PipelineController.build() de verdade.

    Todo caso com deveria_ser_aprovado=False DEVE lancar PermissionError.
    O unico caso com deveria_ser_aprovado=True DEVE prosseguir sem
    PermissionError (aqui com scenes=[] para nao depender de ffmpeg/Pillow).
    """
    plan_path = os.path.join(tmp_path, "scene-plan.md")
    transcript_path = os.path.join(tmp_path, "transcript.json")
    output_dir = os.path.join(tmp_path, "build")

    _write_scene_plan(plan_path, texto)
    _write_transcript(transcript_path)

    controller = PipelineController()

    if deveria_ser_aprovado:
        result = controller.build(plan_path, transcript_path, output_dir, approve=False, force=False)
        assert result["scene_frame_dirs"] == []
    else:
        with pytest.raises(PermissionError):
            controller.build(plan_path, transcript_path, output_dir, approve=False, force=False)


def _write_render_review(path: str, texto: str) -> None:
    with open(path, "w", encoding="utf-8") as file:
        file.write(texto)


@pytest.mark.parametrize("nome,texto,deveria_ser_aprovado", GATE_CASES)
def test_save_gate_end_to_end_por_caso(tmp_path, nome, texto, deveria_ser_aprovado):
    """Camada 2 (end-to-end): LibraryService.save() de verdade.

    Para os casos NAO aprovados, o gate deve barrar com PermissionError
    ANTES de qualquer tentativa de acessar front_matter['video_path'] -
    ou seja, mesmo sem 'video_path' no front-matter, a excecao esperada
    e sempre PermissionError, nunca KeyError (KeyError aqui provaria que
    o gate foi ultrapassado).
    """
    review_path = os.path.join(tmp_path, "render-review.md")
    library_dir = os.path.join(tmp_path, "scenes_library")
    _write_render_review(review_path, texto)

    service = LibraryService()

    if deveria_ser_aprovado:
        # Aprovado de verdade: deve passar do gate e falhar so por falta
        # de video_path/arquivo de video (nao por PermissionError).
        with pytest.raises((KeyError, FileNotFoundError)):
            service.save(review_path, library_dir, overwrite=False)
    else:
        with pytest.raises(PermissionError):
            service.save(review_path, library_dir, overwrite=False)


def test_build_sem_plan_aprovado_localizavel_aborta(tmp_path, monkeypatch):
    """RF-07: build sem --plan e sem scene-plan.md aprovado no cwd aborta."""
    monkeypatch.chdir(tmp_path)
    controller = PipelineController()
    with pytest.raises(FileNotFoundError):
        controller.resolve_plan_path(None)
