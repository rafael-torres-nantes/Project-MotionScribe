"""Entrypoint da CLI do MotionScribe.

Unico arquivo de codigo na raiz (regra 01-python-standards.md). Comandos:
transcribe, plan, build, render, save - cada um valida o gate humano
correspondente antes de prosseguir (ver docs/planning/requirements.md).
"""

import logging
import os
import sys
from typing import List

logger = logging.getLogger(__name__)


def check_venv() -> None:
    """Verifica se o processo esta rodando dentro do venv esperado (RNF-02).

    Checa sys.prefix != sys.base_prefix (venv ativo) e que o nome final do
    prefixo bate com MOTIONSCRIBE_VENV_NAME - executado antes de importar
    qualquer modulo do projeto, para nunca importar dependencia pesada
    (Whisper/Torch) fora do venv esperado.

    Raises:
        SystemExit: Se o venv nao estiver ativo ou nao for o esperado.
    """
    expected_name = os.getenv("MOTIONSCRIBE_VENV_NAME", ".venv-motionscribe")
    venv_active = sys.prefix != sys.base_prefix
    venv_name_matches = os.path.basename(os.path.normpath(sys.prefix)) == expected_name

    if venv_active and venv_name_matches:
        return

    sys.stderr.write(
        f"MotionScribe precisa rodar dentro do venv '{expected_name}'.\n"
        "Ative com:\n"
        f"  python -m venv {expected_name}\n"
        f"  {expected_name}\\Scripts\\activate  (Windows)  ou  "
        f"source {expected_name}/bin/activate  (Linux/Mac)\n"
        "  pip install -r requirements.txt\n"
    )
    raise SystemExit(1)


def run_transcribe(controller, args: List[str]) -> int:
    """Comando `transcribe` (RF-01/02/03).

    Args:
        controller: Instancia de PipelineController.
        args: Flags do comando (--source, --output).

    Returns:
        Codigo de saida do processo.
    """
    from utils.cli_args import value_after

    source = value_after(args, "--source")
    output_path = value_after(args, "--output") or "transcript.json"

    if source is None:
        sys.stderr.write("transcribe requer --source <url-ou-arquivo>\n")
        return 1

    controller.transcribe(source, output_path)
    print(f"transcript.json gravado em {output_path}")
    return 0


def run_plan(controller, args: List[str]) -> int:
    """Comando `plan` (RF-04).

    Args:
        controller: Instancia de PipelineController.
        args: Flags do comando (--transcript, --output).

    Returns:
        Codigo de saida do processo.
    """
    from utils.cli_args import value_after

    transcript_path = value_after(args, "--transcript") or "transcript.json"
    output_path = value_after(args, "--output") or "scene-plan.md"

    if not os.path.isfile(transcript_path):
        sys.stderr.write(f"transcript nao encontrado: {transcript_path}\n")
        return 1

    controller.plan(transcript_path, output_path)
    print(f"scene-plan.md gravado em {output_path} (approved: false - revise antes de build)")
    return 0


def run_build(controller, args: List[str]) -> int:
    """Comando `build` (RF-05/06/06b/07/08).

    Args:
        controller: Instancia de PipelineController.
        args: Flags do comando (--plan, --transcript, --output, --approve, --force).

    Returns:
        Codigo de saida do processo.
    """
    from utils.cli_args import has_flag, value_after

    explicit_plan = value_after(args, "--plan")
    transcript_path = value_after(args, "--transcript") or "transcript.json"
    output_dir = value_after(args, "--output") or "build"
    approve = has_flag(args, "--approve")
    force = has_flag(args, "--force")

    plan_path = controller.resolve_plan_path(explicit_plan)
    result = controller.build(plan_path, transcript_path, output_dir, approve, force)
    print(f"{len(result['scene_frame_dirs'])} cena(s) construida(s) em {output_dir}")
    return 0


def run_render(controller, args: List[str]) -> int:
    """Comando `render` (RF-09/10).

    Args:
        controller: Instancia de PipelineController.
        args: Flags do comando (--build-dir, --audio, --output, --force).

    Returns:
        Codigo de saida do processo.
    """
    from config.settings import FRAME_RATE
    from utils.cli_args import has_flag, value_after

    build_dir = value_after(args, "--build-dir") or "build"
    audio_path = value_after(args, "--audio")
    output_dir = value_after(args, "--output") or "output"
    force = has_flag(args, "--force")

    if not os.path.isdir(build_dir):
        sys.stderr.write(f"diretorio de build nao encontrado: {build_dir} - rode 'build' primeiro\n")
        return 1

    scene_frame_dirs = controller.list_scene_dirs(build_dir)
    if not scene_frame_dirs:
        sys.stderr.write(f"nenhuma cena construida em {build_dir} - rode 'build' primeiro\n")
        return 1

    result = controller.render(scene_frame_dirs, FRAME_RATE, audio_path, output_dir, force)
    print(f"video renderizado em {result['video_path']} - aprove {result['review_path']} antes de save")
    return 0


def run_save(controller, args: List[str]) -> int:
    """Comando `save` (RF-11/12/13).

    Args:
        controller: Instancia de PipelineController.
        args: Flags do comando (--review, --library, --overwrite).

    Returns:
        Codigo de saida do processo.
    """
    from utils.cli_args import has_flag, value_after

    review_path = value_after(args, "--review") or os.path.join("output", "render-review.md")
    library_dir = value_after(args, "--library") or "scenes_library"
    overwrite = has_flag(args, "--overwrite")

    if not os.path.isfile(review_path):
        sys.stderr.write(f"render-review.md nao encontrado: {review_path}\n")
        return 1

    entry_dir = controller.save(review_path, library_dir, overwrite)
    print(f"cena salva na biblioteca: {entry_dir}")
    return 0


COMMANDS = {
    "transcribe": run_transcribe,
    "plan": run_plan,
    "build": run_build,
    "render": run_render,
    "save": run_save,
}


def main(argv: List[str]) -> int:
    """Despacha o comando da CLI (transcribe/plan/build/render/save).

    Args:
        argv: Lista de argumentos (sys.argv[1:]).

    Returns:
        Codigo de saida do processo (0 = sucesso).
    """
    if not argv:
        sys.stderr.write(f"uso: python cli.py <{'|'.join(COMMANDS)}> [flags]\n")
        return 1

    command = argv[0]
    args = argv[1:]

    handler = COMMANDS.get(command)
    if handler is None:
        sys.stderr.write(f"comando desconhecido: {command}\n")
        return 1

    from controllers.pipeline_controller import PipelineController

    controller = PipelineController()

    try:
        return handler(controller, args)
    except Exception as error:
        logger.error("falha no comando '%s': %s", command, error)
        return 1


if __name__ == "__main__":
    check_venv()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    sys.exit(main(sys.argv[1:]))
