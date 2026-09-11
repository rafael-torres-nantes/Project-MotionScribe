"""Gera transcript.json (timestamp por palavra) via Whisper local.

RF-01/02/03 - ver design.md secao (c) para o schema de transcript.json.
"""

import logging
import os
import subprocess
import tempfile

from config.settings import (
    FFMPEG_BIN,
    WHISPER_COMPUTE_TYPE,
    WHISPER_DEVICE,
    WHISPER_MODEL_DIR,
    WHISPER_MODEL_SIZE,
    YTDLP_BIN,
)
from models.transcript_model import Transcript, Word

logger = logging.getLogger(__name__)


class TranscriberService:
    """Extrai audio (yt-dlp/ffmpeg) e transcreve com timestamp por palavra."""

    def transcribe(self, source: str, output_path: str) -> Transcript:
        """Extrai audio de `source` e grava transcript.json em output_path.

        Args:
            source: URL de video ou caminho de arquivo local.
            output_path: Caminho onde gravar o transcript.json resultante.

        Returns:
            Instancia de Transcript ja gravada em disco (RF-03).

        Raises:
            RuntimeError: Se a extracao de audio falhar (RF-02).
            FileNotFoundError: Se `source` for um caminho local inexistente.
        """
        with tempfile.TemporaryDirectory(prefix="motionscribe_audio_") as workdir:
            audio_path = self.extract_audio(source, workdir)
            transcript = self.run_whisper(audio_path, source)

        transcript.save(output_path)
        logger.info("transcript.json gravado em %s", output_path)
        return transcript

    def extract_audio(self, source: str, workdir: str) -> str:
        """Extrai audio de uma URL (yt-dlp) ou normaliza um arquivo local (ffmpeg).

        Args:
            source: URL de video ou caminho de arquivo local.
            workdir: Diretorio temporario para gravar o audio extraido.

        Returns:
            Caminho do arquivo WAV mono 16kHz extraido.

        Raises:
            RuntimeError: Se yt-dlp/ffmpeg retornar codigo de saida != 0.
            FileNotFoundError: Se `source` for um caminho local inexistente.
        """
        audio_path = os.path.join(workdir, "audio.wav")
        is_url = source.startswith("http://") or source.startswith("https://")

        if is_url:
            self.download_audio(source, audio_path)
            return audio_path

        if not os.path.isfile(source):
            raise FileNotFoundError(f"Arquivo de origem nao encontrado: {source}")

        self.convert_to_wav(source, audio_path)
        return audio_path

    def download_audio(self, url: str, audio_path: str) -> None:
        """Baixa e extrai audio de uma URL com yt-dlp, ja em WAV 16kHz mono.

        Args:
            url: URL do video de origem.
            audio_path: Caminho de destino do WAV extraido.

        Raises:
            RuntimeError: Se o yt-dlp retornar codigo de saida != 0.
        """
        output_template = audio_path[: -len(".wav")] + ".%(ext)s"
        command = [
            YTDLP_BIN,
            "--extract-audio",
            "--audio-format",
            "wav",
            "--postprocessor-args",
            "-ar 16000 -ac 1",
            "-o",
            output_template,
            url,
        ]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"yt-dlp falhou ({result.returncode}): {result.stderr.strip()}")

    def convert_to_wav(self, source: str, audio_path: str) -> None:
        """Normaliza um arquivo local (video ou audio) para WAV 16kHz mono.

        Args:
            source: Caminho do arquivo local de origem.
            audio_path: Caminho de destino do WAV normalizado.

        Raises:
            RuntimeError: Se o ffmpeg retornar codigo de saida != 0.
        """
        command = [FFMPEG_BIN, "-y", "-i", source, "-ar", "16000", "-ac", "1", audio_path]
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg falhou ({result.returncode}): {result.stderr.strip()}")

    def run_whisper(self, audio_path: str, source: str) -> Transcript:
        """Transcreve o audio com faster-whisper, gerando timestamp por palavra.

        Import do faster-whisper e feito aqui dentro (nao no topo do modulo)
        para que RNF-02 (checagem de venv antes de import pesado) funcione
        mesmo quando este servico e importado por outros modulos.

        Args:
            audio_path: Caminho do WAV a transcrever.
            source: URL ou caminho original, gravado como metadado.

        Returns:
            Transcript com metadados e lista de Word.
        """
        from faster_whisper import WhisperModel

        model = WhisperModel(
            WHISPER_MODEL_SIZE,
            download_root=WHISPER_MODEL_DIR,
            device=WHISPER_DEVICE,
            compute_type=WHISPER_COMPUTE_TYPE,
        )

        segments, info = model.transcribe(audio_path, word_timestamps=True)

        words = []
        for segment in segments:
            for word in segment.words or []:
                words.append(
                    Word(text=word.word.strip(), start=word.start, end=word.end, confidence=word.probability)
                )

        return Transcript(source=source, language=info.language, duration_sec=info.duration, words=words)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    service = TranscriberService()
    # Requer um arquivo de audio/video local de teste - ajuste o caminho.
    logger.info("TranscriberService pronto - chame service.transcribe(source, output_path) para testar")
