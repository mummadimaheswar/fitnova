"""Speaker diarization helpers."""

from __future__ import annotations

from dataclasses import dataclass

from loguru import logger


@dataclass
class SpeakerTurn:
    start_ms: int
    end_ms: int
    speaker: str


def diarize_audio(audio_path: str) -> list[SpeakerTurn]:
    try:
        from pyannote.audio import Pipeline
    except ImportError:
        logger.warning("pyannote.audio is not installed; using fallback diarization")
        return [SpeakerTurn(0, 0, "unknown")]

    try:
        pipeline = Pipeline.from_pretrained("pyannote/speaker-diarization")
        result = pipeline(audio_path)
    except Exception:
        logger.exception("Diarization failed")
        return [SpeakerTurn(0, 0, "unknown")]

    turns: list[SpeakerTurn] = []
    for segment, _, label in result.itertracks(yield_label=True):
        turns.append(SpeakerTurn(int(segment.start * 1000), int(segment.end * 1000), str(label)))
    return turns or [SpeakerTurn(0, 0, "unknown")]


if __name__ == "__main__":
    print("diarization_ok")