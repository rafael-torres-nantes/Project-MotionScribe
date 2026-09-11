"""Salva cena aprovada na biblioteca reutilizavel (scenes_library/).

RF-11/12/13 - so move a cena se render-review.md tiver approved: true.
"""

import datetime
import json
import logging
import os
import shutil

from utils.front_matter import is_approved, parse

logger = logging.getLogger(__name__)


class LibraryService:
    """Persiste cenas aprovadas em scenes_library/ para reuso futuro."""

    def save(self, review_path: str, library_dir: str, overwrite: bool = False) -> str:
        """Copia a cena aprovada para a biblioteca reutilizavel (RF-12).

        Args:
            review_path: Caminho do render-review.md a validar e consumir.
            library_dir: Diretorio raiz da biblioteca (scenes_library/).
            overwrite: Se True, permite sobrescrever entrada ja existente.

        Returns:
            Caminho da entrada gravada em scenes_library/.

        Raises:
            FileNotFoundError: Se review_path ou o video referenciado nao existirem.
            PermissionError: Se o gate de aprovacao nao tiver sido cumprido (RF-11).
            FileExistsError: Se a entrada ja existir e overwrite for False (RF-13).
        """
        with open(review_path, "r", encoding="utf-8") as file:
            front_matter, _ = parse(file.read())

        if not is_approved(front_matter):
            raise PermissionError(
                "render-review.md nao esta aprovado (approved: true) - "
                "revise o render e aprove antes de rodar save"
            )

        review_dir = os.path.dirname(os.path.abspath(review_path))
        video_path = os.path.join(review_dir, front_matter["video_path"])
        if not os.path.isfile(video_path):
            raise FileNotFoundError(f"video referenciado por render-review.md nao encontrado: {video_path}")

        entry_id = os.path.splitext(front_matter["video_path"])[0]
        entry_dir = os.path.join(library_dir, entry_id)

        if os.path.isdir(entry_dir) and not overwrite:
            raise FileExistsError(
                f"entrada '{entry_id}' ja existe em {library_dir} - use --overwrite para substituir"
            )

        if os.path.isdir(entry_dir):
            shutil.rmtree(entry_dir)

        os.makedirs(entry_dir, exist_ok=True)
        shutil.copy2(video_path, os.path.join(entry_dir, os.path.basename(video_path)))

        metadata = {
            "id": entry_id,
            "source_review": os.path.abspath(review_path),
            "saved_at": datetime.datetime.now().isoformat(timespec="seconds"),
        }
        with open(os.path.join(entry_dir, "metadata.json"), "w", encoding="utf-8") as file:
            json.dump(metadata, file, ensure_ascii=False, indent=2)

        logger.info("Cena salva na biblioteca: %s", entry_dir)
        return entry_dir


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    service = LibraryService()
    logger.info("LibraryService pronto - chame service.save(review_path, library_dir) para testar")
