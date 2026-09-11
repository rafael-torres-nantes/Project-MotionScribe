"""Gera scene-plan.md com front-matter de aprovacao (gate humano).

RF-04/05 - o mecanismo exato de gate (campo `approved: true` no
front-matter) esta em requirements.md.

RNF-03: o texto gerado no corpo do plano e apenas a transcricao literal das
palavras do trecho - nunca insira mencao, sugestao ou link de produto de
terceiro em nenhum texto gerado aqui.
"""

import logging
import os
from typing import List

from models.scene_plan_model import ScenePlan
from models.transcript_model import Word

logger = logging.getLogger(__name__)

MAX_SCENE_DURATION_SEC = 5.0
PAUSE_GAP_SEC = 0.6
DEFAULT_ACTION = "fade_in_text"


class ScenePlannerService:
    """Planeja cenas a partir do transcript e escreve scene-plan.md."""

    def plan(self, transcript_path: str, output_path: str) -> ScenePlan:
        """Segmenta um transcript.json em cenas e grava scene-plan.md (RF-04).

        Args:
            transcript_path: Caminho do transcript.json de origem.
            output_path: Caminho onde gravar o scene-plan.md resultante.

        Returns:
            Instancia de ScenePlan recem-criada, com approved=False.

        Raises:
            FileNotFoundError: Se transcript_path nao existir.
        """
        from models.transcript_model import Transcript

        transcript = Transcript.load(transcript_path)
        groups = self.group_words_into_scenes(transcript.words)

        scenes = []
        body_sections = []
        for index, group in enumerate(groups, start=1):
            scene_id = f"scene-{index:02d}"
            scenes.append(
                {
                    "id": scene_id,
                    "start": group[0].start,
                    "end": group[-1].end,
                    "action": DEFAULT_ACTION,
                    "sfx": None,
                }
            )
            text = " ".join(word.text for word in group)
            body_sections.append(f"## {scene_id}\n\n{text}\n")

        output_dir = os.path.dirname(os.path.abspath(output_path))
        plan = ScenePlan(
            transcript=os.path.relpath(os.path.abspath(transcript_path), output_dir),
            scenes=scenes,
            approved=False,
            body="\n".join(body_sections),
        )
        plan.save(output_path)
        logger.info("scene-plan.md gravado em %s com %d cena(s)", output_path, len(scenes))
        return plan

    def group_words_into_scenes(self, words: List[Word]) -> List[List[Word]]:
        """Agrupa palavras em cenas por pausa de fala ou duracao maxima.

        Args:
            words: Lista de Word em ordem cronologica.

        Returns:
            Lista de listas de Word, uma por cena proposta.
        """
        if not words:
            return []

        groups = [[words[0]]]
        for word in words[1:]:
            current_group = groups[-1]
            gap = word.start - current_group[-1].end
            duration = word.end - current_group[0].start
            if gap > PAUSE_GAP_SEC or duration > MAX_SCENE_DURATION_SEC:
                groups.append([word])
                continue
            current_group.append(word)

        return groups


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    service = ScenePlannerService()
    logger.info("ScenePlannerService pronto - chame service.plan(transcript_path, output_path) para testar")
