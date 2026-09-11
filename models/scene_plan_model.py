"""Modelos de dados de scene-plan.md (front-matter + corpo).

Schema formal em docs/planning/design.md secao (c).
"""

import datetime
from typing import Dict, List, Optional

from utils.front_matter import dump, is_approved, parse


class ScenePlan:
    """Plano de uma cena: front-matter de aprovacao + lista de acoes."""

    def __init__(
        self,
        transcript: str,
        scenes: List[Dict],
        approved: bool = False,
        approved_by: Optional[str] = None,
        approved_at: Optional[str] = None,
        body: str = "",
    ) -> None:
        self.transcript = transcript
        self.scenes = scenes
        self.approved = approved
        self.approved_by = approved_by
        self.approved_at = approved_at
        self.body = body

    def is_approved(self) -> bool:
        """Indica se o plano foi aprovado pelo gate humano (RF-05).

        Returns:
            True somente se approved for exatamente True.
        """
        return self.approved is True

    def approve(self, approved_by: str = "cli --approve") -> None:
        """Marca o plano como aprovado sem edicao manual (RF-06b).

        Args:
            approved_by: Identificador de quem/o que aprovou.
        """
        self.approved = True
        self.approved_by = approved_by
        self.approved_at = datetime.datetime.now().isoformat(timespec="seconds")

    def to_markdown(self) -> str:
        """Serializa o plano para o formato scene-plan.md.

        Returns:
            Texto Markdown completo (front-matter + corpo).
        """
        front_matter = {
            "transcript": self.transcript,
            "approved": self.approved,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at,
            "scenes": self.scenes,
        }
        return dump(front_matter, self.body)

    def save(self, path: str) -> None:
        """Grava o plano em disco.

        Args:
            path: Caminho do arquivo scene-plan.md a gravar.
        """
        with open(path, "w", encoding="utf-8") as file:
            file.write(self.to_markdown())

    @staticmethod
    def load(path: str) -> "ScenePlan":
        """Carrega um scene-plan.md do disco, tolerando front-matter invalido.

        Args:
            path: Caminho do arquivo scene-plan.md.

        Returns:
            Instancia de ScenePlan. Front-matter ausente/malformado vira
            approved=False e scenes=[] (RF-05 - nunca crashar).

        Raises:
            FileNotFoundError: Se o arquivo nao existir.
        """
        with open(path, "r", encoding="utf-8") as file:
            text = file.read()

        front_matter, body = parse(text)

        return ScenePlan(
            transcript=front_matter.get("transcript", ""),
            scenes=front_matter.get("scenes") or [],
            approved=is_approved(front_matter),
            approved_by=front_matter.get("approved_by"),
            approved_at=front_matter.get("approved_at"),
            body=body,
        )


if __name__ == "__main__":
    plan = ScenePlan(
        transcript="transcript.json",
        scenes=[{"id": "scene-01", "start": 0.0, "end": 2.0, "action": "fade_in_text", "sfx": None}],
    )
    print(plan.to_markdown())
