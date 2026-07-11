"""End-to-end call processing pipeline."""

from __future__ import annotations

from uuid import NAMESPACE_URL, uuid5
from pathlib import Path

from loguru import logger

from app.analysis import analyze_transcript
from app.diarization import diarize_audio
from app.models import ProcessingStatus
from app.schemas import AnalyzeResponse, CallRead, IssueTagRead, ScoreRead, TranscriptRead
from app.transcription import transcribe_audio
from app.utils import file_sha256, is_audio_file, now_utc


def _uuid_from_text(text: str):
    return uuid5(NAMESPACE_URL, text)


def process_call(audio_path: str) -> AnalyzeResponse:
    if not Path(audio_path).exists():
        raise FileNotFoundError(audio_path)
    if not is_audio_file(audio_path):
        raise ValueError("unsupported audio format")

    segments = transcribe_audio(audio_path)
    turns = diarize_audio(audio_path)
    transcript_text = " ".join(segment.text for segment in segments).strip()
    analysis = analyze_transcript(transcript_text)

    call = CallRead(
        id=_uuid_from_text(file_sha256(audio_path)),
        file_name=Path(audio_path).name,
        audio_path=audio_path,
        source_name="upload",
        processing_status=ProcessingStatus.ANALYZED.value,
        duration_seconds=None,
        language_detected=None,
        uploaded_at=now_utc(),
        updated_at=now_utc(),
        advisor_name=None,
        transcript=TranscriptRead(raw_text=transcript_text, merged_text=transcript_text, pii_masked=True),
        score=ScoreRead(
            overall_score=float(analysis.get("overall_quality_score", 0)),
            needs_discovery=float(analysis.get("category_scores", {}).get("needs_discovery", 0)),
            empathy=float(analysis.get("category_scores", {}).get("empathy", 0)),
            product_knowledge=float(analysis.get("category_scores", {}).get("product_knowledge", 0)),
            objection_handling=float(analysis.get("category_scores", {}).get("objection_handling", 0)),
            compliance=float(analysis.get("category_scores", {}).get("compliance", 0)),
            trial_booking=float(analysis.get("category_scores", {}).get("trial_booking", 0)),
            closing=float(analysis.get("category_scores", {}).get("closing", 0)),
            executive_summary=str(analysis.get("executive_summary", "")),
            coaching_recommendations="; ".join(
                analysis.get("action_items", analysis.get("coaching_recommendations", []))
            ),
            compliance_status=str(analysis.get("final_verdict", "")),
        ),
        issue_tags=[],
    )

    for issue in analysis.get("detected_issues", []):
        call.issue_tags.append(
            IssueTagRead(
                id=_uuid_from_text(f"{audio_path}:{issue.get('timestamp', 0)}"),
                timestamp_ms=issue.get("timestamp"),
                speaker=str(issue.get("speaker", "unknown")),
                severity=str(issue.get("severity", "low")),
                exact_quote=str(issue.get("exact_quote", "")),
                reason=str(issue.get("reason", "")),
                confidence=float(issue.get("confidence", 0)),
                issue_type=str(issue.get("issue_type", "")),
            )
        )

    logger.info("Processed call {} with {} turns", call.file_name, len(turns))
    return AnalyzeResponse(call=call, score=call.score, issue_tags=call.issue_tags)


if __name__ == "__main__":
    print("pipeline_ok")