"""Constroi uma cena de animacao a partir de um plano aprovado.

Biblioteca de motion graphics escolhida em design.md secao (a): Pillow
puro, composicao frame-a-frame, sem MoviePy/manim/OpenCV. Efeitos sonoros
ficam para o mux do RendererService.
"""

import logging
import os
from typing import Dict, List

from PIL import Image, ImageDraw, ImageFont

from models.transcript_model import Transcript, Word

logger = logging.getLogger(__name__)

FRAME_WIDTH = 1080
FRAME_HEIGHT = 1920
FADE_IN_DURATION_SEC = 0.4
BACKGROUND_COLOR = (12, 12, 16, 255)
TEXT_COLOR = (255, 255, 255)
FONT_SIZE = 64
FONT_PATH = os.getenv("MOTIONSCRIBE_FONT_PATH", "arial.ttf")


class SceneBuilderService:
    """Constroi cena individual (frames/composicao) a partir do scene-plan."""

    def build_scene(self, scene: Dict, transcript: Transcript, output_dir: str, fps: int) -> str:
        """Renderiza os frames PNG de uma cena (RF-08).

        Fade-in por canal alpha, scale por easing simples, e texto
        sincronizado por palavra usando os timestamps do transcript.

        Args:
            scene: Entrada de cena do scene-plan.md (id/start/end/action/sfx).
            transcript: Transcript de origem para sincronizar texto por palavra.
            output_dir: Diretorio onde gravar os frames desta cena.
            fps: Taxa de quadros a usar na composicao.

        Returns:
            Caminho do diretorio contendo os frames PNG gerados.
        """
        os.makedirs(output_dir, exist_ok=True)

        start = scene["start"]
        end = scene["end"]
        duration = max(end - start, 1.0 / fps)
        frame_count = max(int(duration * fps), 1)
        font = self.load_font()

        for frame_index in range(frame_count):
            relative_time = frame_index / fps
            absolute_time = start + relative_time
            active_words = transcript.words_active_at(absolute_time)
            frame = self.render_frame(relative_time, duration, active_words, font)
            frame.save(os.path.join(output_dir, f"frame_{frame_index:05d}.png"))

        logger.info("Cena %s: %d frame(s) gravados em %s", scene.get("id"), frame_count, output_dir)
        return output_dir

    def load_font(self) -> ImageFont.ImageFont:
        """Carrega a fonte usada para o texto sincronizado.

        Returns:
            Fonte TrueType configurada, ou a fonte padrao do Pillow se a
            fonte TrueType nao estiver disponivel no sistema.
        """
        try:
            return ImageFont.truetype(FONT_PATH, FONT_SIZE)
        except OSError:
            logger.error("Fonte %s indisponivel - usando fonte padrao do Pillow", FONT_PATH)
            return ImageFont.load_default()

    def render_frame(
        self,
        relative_time: float,
        duration: float,
        active_words: List[Word],
        font: ImageFont.ImageFont,
    ) -> Image.Image:
        """Compoe um unico frame: fundo, fade-in, scale e texto ativo.

        Args:
            relative_time: Tempo decorrido desde o inicio da cena, em segundos.
            duration: Duracao total da cena, em segundos.
            active_words: Palavras ativas neste instante.
            font: Fonte ja carregada para desenhar o texto.

        Returns:
            Imagem RGBA composta representando o frame.
        """
        frame = Image.new("RGBA", (FRAME_WIDTH, FRAME_HEIGHT), BACKGROUND_COLOR)

        if not active_words:
            return frame

        alpha_ratio = min(relative_time / FADE_IN_DURATION_SEC, 1.0)
        scale_ratio = self.ease_out(min(relative_time / duration, 1.0))

        text = " ".join(word.text for word in active_words)
        layer = Image.new("RGBA", (FRAME_WIDTH, FRAME_HEIGHT), (0, 0, 0, 0))
        draw = ImageDraw.Draw(layer)

        scaled_size = max(int(FONT_SIZE * (0.8 + 0.2 * scale_ratio)), 1)
        scaled_font = font.font_variant(size=scaled_size) if hasattr(font, "font_variant") else font

        text_bbox = draw.textbbox((0, 0), text, font=scaled_font)
        text_x = (FRAME_WIDTH - (text_bbox[2] - text_bbox[0])) // 2
        text_y = (FRAME_HEIGHT - (text_bbox[3] - text_bbox[1])) // 2
        text_alpha = int(255 * alpha_ratio)

        draw.text((text_x, text_y), text, font=scaled_font, fill=(*TEXT_COLOR, text_alpha))

        return Image.alpha_composite(frame, layer)

    def ease_out(self, progress: float) -> float:
        """Easing ease-out cubico usado no efeito de scale/spring.

        Args:
            progress: Progresso normalizado entre 0.0 e 1.0.

        Returns:
            Valor suavizado entre 0.0 e 1.0.
        """
        return 1 - (1 - progress) ** 3


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    sample_transcript = Transcript(
        source="local-test.wav",
        language="en",
        duration_sec=1.0,
        words=[Word(text="ok", start=0.0, end=1.0, confidence=0.99)],
    )
    sample_scene = {"id": "scene-01", "start": 0.0, "end": 1.0, "action": "fade_in_text", "sfx": None}
    service = SceneBuilderService()
    result_dir = service.build_scene(sample_scene, sample_transcript, os.path.join("build", "scene-01"), fps=24)
    logger.info("Teste local concluido: %s", result_dir)
