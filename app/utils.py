"""Small shared helpers for file handling and logging."""

from __future__ import annotations

import hashlib
from datetime import datetime, timezone
from pathlib import Path


ALLOWED_AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a"}


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


def file_extension(path: str) -> str:
    return Path(path).suffix.lower()


def is_audio_file(path: str) -> bool:
    return file_extension(path) in ALLOWED_AUDIO_EXTENSIONS


def file_sha256(path: str) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as file_handle:
        for chunk in iter(lambda: file_handle.read(8192), b""):
            digest.update(chunk)
    return digest.hexdigest()


if __name__ == "__main__":
    print("utils_ok")