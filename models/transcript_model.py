"""Modelos de dados de transcript.json (word-level timestamps).

Schema formal em docs/planning/design.md secao (c).
"""

import json
from typing import Dict, List, Optional


class Word:
    """Uma palavra transcrita com timestamp de inicio/fim e confianca."""

    def __init__(
        self,
        text: str,
        start: float,
        end: float,
        confidence: Optional[float] = None,
    ) -> None:
        self.text = text
        self.start = start
        self.end = end
        self.confidence = confidence

    def is_active_at(self, timestamp: float) -> bool:
        """Indica se a palavra esta sendo falada em um instante dado.

        Args:
            timestamp: Instante em segundos a testar.

        Returns:
            True se start <= timestamp < end.
        """
        return self.start <= timestamp < self.end

    def to_dict(self) -> Dict:
        """Serializa a palavra para o schema de transcript.json.

        Returns:
            Dicionario com os campos text/start/end/confidence.
        """
        return {
            "text": self.text,
            "start": self.start,
            "end": self.end,
            "confidence": self.confidence,
        }

    @staticmethod
    def from_dict(data: Dict) -> "Word":
        """Reconstroi uma Word a partir do dicionario do transcript.json.

        Args:
            data: Dicionario com os campos text/start/end/confidence.

        Returns:
            Instancia de Word.
        """
        return Word(
            text=data["text"],
            start=data["start"],
            end=data["end"],
            confidence=data.get("confidence"),
        )


class Transcript:
    """Transcricao completa: metadados + lista de Word."""

    def __init__(
        self,
        source: str,
        language: str,
        duration_sec: float,
        words: List[Word],
    ) -> None:
        self.source = source
        self.language = language
        self.duration_sec = duration_sec
        self.words = words

    def words_active_at(self, timestamp: float) -> List[Word]:
        """Retorna as palavras ativas em um instante (normalmente 0 ou 1).

        Args:
            timestamp: Instante em segundos a testar.

        Returns:
            Lista de Word ativas naquele instante.
        """
        return [word for word in self.words if word.is_active_at(timestamp)]

    def to_dict(self) -> Dict:
        """Serializa a transcricao para o schema de transcript.json.

        Returns:
            Dicionario com metadados e a lista de palavras.
        """
        return {
            "source": self.source,
            "language": self.language,
            "duration_sec": self.duration_sec,
            "words": [word.to_dict() for word in self.words],
        }

    def save(self, path: str) -> None:
        """Grava a transcricao em disco no schema de transcript.json (RF-03).

        Args:
            path: Caminho do arquivo transcript.json a gravar.
        """
        with open(path, "w", encoding="utf-8") as file:
            json.dump(self.to_dict(), file, ensure_ascii=False, indent=2)

    @staticmethod
    def from_dict(data: Dict) -> "Transcript":
        """Reconstroi um Transcript a partir do dicionario de transcript.json.

        Args:
            data: Dicionario carregado do transcript.json.

        Returns:
            Instancia de Transcript.
        """
        return Transcript(
            source=data["source"],
            language=data["language"],
            duration_sec=data["duration_sec"],
            words=[Word.from_dict(word) for word in data.get("words", [])],
        )

    @staticmethod
    def load(path: str) -> "Transcript":
        """Carrega um transcript.json do disco.

        Args:
            path: Caminho do arquivo transcript.json.

        Returns:
            Instancia de Transcript.

        Raises:
            FileNotFoundError: Se o arquivo nao existir.
            json.JSONDecodeError: Se o arquivo nao for JSON valido.
        """
        with open(path, "r", encoding="utf-8") as file:
            return Transcript.from_dict(json.load(file))


if __name__ == "__main__":
    sample = Transcript(
        source="local-test.wav",
        language="en",
        duration_sec=1.0,
        words=[Word(text="ok", start=0.0, end=0.5, confidence=0.99)],
    )
    print(sample.words_active_at(0.2))
