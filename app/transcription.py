"""Audio transcription helpers."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from app.utils import is_audio_file


@dataclass
class TranscriptSegment:
    start_ms: int
    end_ms: int
    text: str


def transcribe_audio(audio_path: str, model_name: str = "small") -> list[TranscriptSegment]:
    if not Path(audio_path).exists():
        raise FileNotFoundError(audio_path)
    if not is_audio_file(audio_path):
        raise ValueError("unsupported audio format")

    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise RuntimeError("faster-whisper is not installed") from exc

    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    segments, _ = model.transcribe(audio_path)
    return [TranscriptSegment(int(seg.start * 1000), int(seg.end * 1000), seg.text.strip()) for seg in segments if seg.text.strip()]


if __name__ == "__main__":
    print("transcription_ok")