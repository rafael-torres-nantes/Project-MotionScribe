"""Orquestra o pipeline transcribe -> plan -> build -> render -> save.

Consome services/*, nunca acessa arquivo ou processo externo direto
(regra 01-python-standards.md). Ver design.md secao (d).
"""

import glob
import logging
import os
from typing import Dict, List, Optional

from config.settings import FRAME_RATE
from models.scene_plan_model import ScenePlan
from models.transcript_model import Transcript
from services.library_service import LibraryService
from services.renderer_service import RendererService
from services.scene_builder_service import SceneBuilderService
from services.scene_planner_service import ScenePlannerService
from services.transcriber_service import TranscriberService

logger = logging.getLogger(__name__)


class PipelineController:
    """Orquestra as etapas do pipeline de video, respeitando os dois
    gates humanos definidos em requirements.md (RF-05 e RF-11)."""

    def __init__(self) -> None:
        self._transcriber = TranscriberService()
        self._planner = ScenePlannerService()
        self._builder = SceneBuilderService()
        self._renderer = RendererService()
        self._library = LibraryService()

    def transcribe(self, source: str, output_path: str) -> str:
        """Executa a etapa de transcricao (RF-01/02/03).

        Args:
            source: URL de video ou caminho de arquivo local.
            output_path: Caminho onde gravar transcript.json.

        Returns:
            Caminho do transcript.json gravado.
        """
        self._transcriber.transcribe(source, output_path)
        return output_path

    def plan(self, transcript_path: str, output_path: str) -> str:
        """Executa a etapa de planejamento de cena (RF-04).

        Args:
            transcript_path: Caminho do transcript.json de origem.
            output_path: Caminho onde gravar scene-plan.md.

        Returns:
            Caminho do scene-plan.md gravado.
        """
        self._planner.plan(transcript_path, output_path)
        return output_path

    def resolve_plan_path(self, explicit_path: Optional[str]) -> str:
        """Resolve qual scene-plan.md usar quando --plan nao foi passado (RF-07).

        Args:
            explicit_path: Caminho passado via --plan, ou None.

        Returns:
            Caminho do scene-plan.md a usar.

        Raises:
            FileNotFoundError: Se nenhum scene-plan.md for localizavel.
        """
        if explicit_path:
            return explicit_path

        candidates = sorted(glob.glob("scene-plan*.md"))
        if not candidates:
            raise FileNotFoundError(
                "nenhum scene-plan.md localizavel no diretorio de trabalho - "
                "rode 'plan' primeiro ou informe --plan <arquivo>"
            )
        return candidates[0]

    def build(
        self,
        plan_path: str,
        transcript_path: str,
        output_dir: str,
        approve: bool,
        force: bool,
    ) -> Dict[str, object]:
        """Executa a etapa de construcao de cenas (RF-05/06/06b/07/08).

        Args:
            plan_path: Caminho do scene-plan.md a construir.
            transcript_path: Caminho do transcript.json associado ao plano.
            output_dir: Diretorio onde gravar os frames de cada cena.
            approve: Se True, aprova o plano (RF-06b) antes de prosseguir.
            force: Se True, reconstroi mesmo se a saida ja existir (RNF-05).

        Returns:
            Dicionario com scene_frame_dirs (lista) e fps.

        Raises:
            PermissionError: Se o plano nao estiver aprovado (RF-05).
        """
        scene_plan = ScenePlan.load(plan_path)

        if approve and not scene_plan.is_approved():
            scene_plan.approve()
            scene_plan.save(plan_path)
            logger.info("scene-plan.md aprovado via --approve: %s", plan_path)

        if not scene_plan.is_approved():
            raise PermissionError(
                "scene-plan.md nao esta aprovado (approved: true) - edite o arquivo "
                "manualmente ou rode 'build --approve' apos revisar"
            )

        existing_scene_dirs = self.list_scene_dirs(output_dir)
        if existing_scene_dirs and not force:
            logger.info("cenas ja construidas em %s - no-op (RNF-05, use --force para refazer)", output_dir)
            return {"scene_frame_dirs": existing_scene_dirs, "fps": FRAME_RATE}

        transcript = Transcript.load(transcript_path)

        scene_frame_dirs = []
        for scene in scene_plan.scenes:
            scene_dir = os.path.join(output_dir, scene["id"])
            self._builder.build_scene(scene, transcript, scene_dir, FRAME_RATE)
            scene_frame_dirs.append(scene_dir)

        return {"scene_frame_dirs": scene_frame_dirs, "fps": FRAME_RATE}

    def list_scene_dirs(self, output_dir: str) -> List[str]:
        """Lista os diretorios de cena ja construidos em output_dir.

        Args:
            output_dir: Diretorio de build a inspecionar.

        Returns:
            Lista ordenada de caminhos de subdiretorios existentes.
        """
        if not os.path.isdir(output_dir):
            return []

        return sorted(
            os.path.join(output_dir, name)
            for name in os.listdir(output_dir)
            if os.path.isdir(os.path.join(output_dir, name))
        )

    def render(
        self,
        scene_frame_dirs: List[str],
        fps: int,
        audio_path: Optional[str],
        output_dir: str,
        force: bool,
    ) -> Dict[str, str]:
        """Executa a etapa de render final (RF-09/10).

        Args:
            scene_frame_dirs: Diretorios de frames por cena, em ordem.
            fps: Taxa de quadros usada na construcao.
            audio_path: Caminho do audio original a mixar, ou None.
            output_dir: Diretorio onde gravar video final e render-review.md.
            force: Se True, renderiza mesmo se a saida ja existir (RNF-05).

        Returns:
            Dicionario com video_path, preview_path e review_path.
        """
        review_path = os.path.join(output_dir, "render-review.md")
        if os.path.isfile(review_path) and not force:
            logger.info("render ja existe em %s - no-op (RNF-05, use --force para refazer)", output_dir)
            return {
                "video_path": os.path.join(output_dir, "video-final.mp4"),
                "preview_path": os.path.join(output_dir, "preview.png"),
                "review_path": review_path,
            }

        return self._renderer.render(scene_frame_dirs, fps, audio_path, output_dir)

    def save(self, review_path: str, library_dir: str, overwrite: bool) -> str:
        """Executa a etapa de biblioteca reutilizavel (RF-11/12/13).

        Args:
            review_path: Caminho do render-review.md a validar.
            library_dir: Diretorio raiz da biblioteca (scenes_library/).
            overwrite: Se True, permite sobrescrever entrada existente.

        Returns:
            Caminho da entrada gravada em scenes_library/.
        """
        return self._library.save(review_path, library_dir, overwrite)
