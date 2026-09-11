"""Constantes e variaveis de ambiente do projeto.

Nenhum caminho de binario, chave ou toggle e chumbado aqui - tudo via
os.getenv() com default sensato (regra 09, 01-python-standards.md).
Placeholder - preenchido pelo backend_engineer.
"""

import os

from dotenv import load_dotenv

load_dotenv()

VENV_NAME = os.getenv("MOTIONSCRIBE_VENV_NAME", ".venv-motionscribe")
WHISPER_MODEL_SIZE = os.getenv("WHISPER_MODEL_SIZE", "base")
WHISPER_MODEL_DIR = os.getenv("WHISPER_MODEL_DIR", r"F:\AI-Models\whisper")
# Risco aberto em design.md: faster-whisper + torch podem nao ter build CUDA
# compativel com a GPU da maquina. Default CPU/int8 e sempre funcional;
# WHISPER_DEVICE=cuda so deve ser setado apos confirmar cublas*.dll no PATH.
WHISPER_DEVICE = os.getenv("WHISPER_DEVICE", "cpu")
WHISPER_COMPUTE_TYPE = os.getenv("WHISPER_COMPUTE_TYPE", "int8")
YTDLP_BIN = os.getenv("YTDLP_BIN", "yt-dlp")
FFMPEG_BIN = os.getenv("FFMPEG_BIN", "ffmpeg")
FRAME_RATE = int(os.getenv("MOTIONSCRIBE_FRAME_RATE", "24"))
