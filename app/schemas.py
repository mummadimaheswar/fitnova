"""Pydantic schemas for API requests and responses."""

from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class UploadResponse(BaseModel):
    call_id: UUID
    status: str


class IssueTagRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    timestamp_ms: int | None = None
    speaker: str
    severity: str
    exact_quote: str
    reason: str
    confidence: float
    issue_type: str


class ScoreRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    overall_score: float
    needs_discovery: float
    empathy: float
    product_knowledge: float
    objection_handling: float
    compliance: float
    trial_booking: float
    closing: float
    executive_summary: str
    coaching_recommendations: str
    compliance_status: str


class TranscriptRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    raw_text: str
    merged_text: str
    pii_masked: bool


class CallRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    file_name: str
    audio_path: str
    source_name: str
    processing_status: str
    duration_seconds: int | None = None
    language_detected: str | None = None
    uploaded_at: datetime
    updated_at: datetime
    advisor_name: str | None = Field(default=None)
    transcript: TranscriptRead | None = None
    score: ScoreRead | None = None
    issue_tags: list[IssueTagRead] = Field(default_factory=list)


class FeedbackCreate(BaseModel):
    submitted_by: str | None = None
    rating: int | None = Field(default=None, ge=1, le=5)
    comments: str | None = None


class FeedbackRead(FeedbackCreate):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    call_id: UUID
    created_at: datetime


class AnalyzeResponse(BaseModel):
    call: CallRead
    score: ScoreRead | None = None
    issue_tags: list[IssueTagRead] = Field(default_factory=list)


if __name__ == "__main__":
    print("schemas_ok")