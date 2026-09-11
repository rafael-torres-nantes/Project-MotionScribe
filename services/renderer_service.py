"""Renderiza a(s) cena(s) construida(s) em video final.

RF-09/10 - encode dos frames e mux de audio via ffmpeg (subprocess), e
gravacao de render-review.md (gate humano de revisao pos-render).
"""

import logging
import os
import subprocess
from typing import Dict, List, Optional

from config.settings import FFMPEG_BIN
from utils.front_matter import dump

logger = logging.getLogger(__name__)


class RendererService:
    """Renderiza cenas em arquivo de video e aciona preview local."""

    def render(
        self,
        scene_frame_dirs: List[str],
        fps: int,
        audio_path: Optional[str],
        output_dir: str,
    ) -> Dict[str, str]:
        """Compoe as cenas construidas em um video final com preview (RF-09).

        Args:
            scene_frame_dirs: Diretorios de frames PNG, um por cena, em ordem.
            fps: Taxa de quadros usada na construcao das cenas.
            audio_path: Caminho do audio original a mixar, ou None.
            output_dir: Diretorio onde gravar video final, preview e review.

        Returns:
            Dicionario com video_path, preview_path e review_path.

        Raises:
            RuntimeError: Se algum passo do ffmpeg falhar.
        """
        os.makedirs(output_dir, exist_ok=True)

        clip_paths = []
        for index, frames_dir in enumerate(scene_frame_dirs):
            clip_path = os.path.join(output_dir, f"clip_{index:02d}.mp4")
            self.render_scene_clip(frames_dir, fps, clip_path)
            clip_paths.append(clip_path)

        silent_video_path = os.path.join(output_dir, "video-silent.mp4")
        self.concat_clips(clip_paths, silent_video_path)

        video_path = os.path.join(output_dir, "video-final.mp4")
        self.mux_audio(silent_video_path, audio_path, video_path)

        preview_path = os.path.join(output_dir, "preview.png")
        self.write_preview(video_path, preview_path)

        review_path = os.path.join(output_dir, "render-review.md")
        self.write_review_file(video_path, preview_path, review_path)

        logger.info("Render concluido: %s", video_path)
        return {"video_path": video_path, "preview_path": preview_path, "review_path": review_path}

    def render_scene_clip(self, frames_dir: str, fps: int, output_path: str) -> None:
        """Codifica os frames PNG de uma cena em um clipe MP4 mudo.

        Args:
            frames_dir: Diretorio com frame_00000.png, frame_00001.png, ...
            fps: Taxa de quadros da sequencia.
            output_path: Caminho do clipe MP4 a gravar.

        Raises:
            RuntimeError: Se o ffmpeg retornar codigo de saida != 0.
        """
        command = [
            FFMPEG_BIN,
            "-y",
            "-framerate",
            str(fps),
            "-i",
            os.path.join(frames_dir, "frame_%05d.png"),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            output_path,
        ]
        self.run_ffmpeg(command)

    def concat_clips(self, clip_paths: List[str], output_path: str) -> None:
        """Concatena os clipes de cena em um unico video mudo.

        Args:
            clip_paths: Caminhos dos clipes MP4, em ordem de exibicao.
            output_path: Caminho do video concatenado a gravar.

        Raises:
            RuntimeError: Se o ffmpeg retornar codigo de saida != 0.
        """
        list_path = output_path + ".txt"
        with open(list_path, "w", encoding="utf-8") as file:
            for clip_path in clip_paths:
                file.write(f"file '{os.path.abspath(clip_path)}'\n")

        command = [FFMPEG_BIN, "-y", "-f", "concat", "-safe", "0", "-i", list_path, "-c", "copy", output_path]
        self.run_ffmpeg(command)
        os.remove(list_path)

    def mux_audio(self, video_path: str, audio_path: Optional[str], output_path: str) -> None:
        """Mixa o audio original (quando existir) no video final.

        Args:
            video_path: Caminho do video mudo ja concatenado.
            audio_path: Caminho do audio original a mixar, ou None.
            output_path: Caminho do MP4 final.

        Raises:
            RuntimeError: Se o ffmpeg retornar codigo de saida != 0.
        """
        if not audio_path:
            command = [FFMPEG_BIN, "-y", "-i", video_path, "-c", "copy", output_path]
            self.run_ffmpeg(command)
            return

        command = [
            FFMPEG_BIN,
            "-y",
            "-i",
            video_path,
            "-i",
            audio_path,
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            output_path,
        ]
        self.run_ffmpeg(command)

    def write_preview(self, video_path: str, preview_path: str) -> None:
        """Extrai o primeiro frame do video final como preview estatico.

        Args:
            video_path: Caminho do video final ja renderizado.
            preview_path: Caminho da imagem de preview a gravar.

        Raises:
            RuntimeError: Se o ffmpeg retornar codigo de saida != 0.
        """
        command = [FFMPEG_BIN, "-y", "-i", video_path, "-frames:v", "1", preview_path]
        self.run_ffmpeg(command)

    def write_review_file(self, video_path: str, preview_path: str, review_path: str) -> None:
        """Grava render-review.md com o gate humano de revisao (RF-10).

        Args:
            video_path: Caminho do video final renderizado.
            preview_path: Caminho do preview estatico gerado.
            review_path: Caminho do render-review.md a gravar.
        """
        front_matter = {
            "video_path": os.path.basename(video_path),
            "preview_path": os.path.basename(preview_path),
            "approved": False,
            "approved_by": None,
            "approved_at": None,
        }
        with open(review_path, "w", encoding="utf-8") as file:
            file.write(dump(front_matter, ""))

    def run_ffmpeg(self, command: List[str]) -> None:
        """Executa um comando ffmpeg e propaga erro com stderr legivel.

        Args:
            command: Lista de argumentos do comando (primeiro elemento e o binario).

        Raises:
            RuntimeError: Se o processo retornar codigo de saida != 0.
        """
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg falhou ({result.returncode}): {result.stderr.strip()}")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    service = RendererService()
    logger.info("RendererService pronto - chame service.render(...) para testar")
