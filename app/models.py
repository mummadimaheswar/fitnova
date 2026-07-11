"""SQLAlchemy models for the FitNova sales intelligence schema.

The schema is normalized around organizations, teams, advisors, and the call
processing artifacts produced by the pipeline.
"""

from __future__ import annotations

import enum
from datetime import datetime
from uuid import UUID, uuid4

from sqlalchemy import Boolean, Column, DateTime, Enum, Float, ForeignKey, Integer, JSON, String, Text, func
from sqlalchemy.dialects.postgresql import UUID as PGUUID
from sqlalchemy.orm import relationship

from app.database import Base


def generate_uuid() -> UUID:
    """Generate a primary key value for UUID columns."""
    return uuid4()


class ProcessingStatus(str, enum.Enum):
    """Lifecycle states for an uploaded call."""

    RECEIVED = "received"
    VALIDATED = "validated"
    TRANSCRIBED = "transcribed"
    DIARIZED = "diarized"
    ANALYZED = "analyzed"
    STORED = "stored"
    FAILED = "failed"


class SpeakerLabel(str, enum.Enum):
    """Speaker labels produced by diarization and transcript merging."""

    ADVISOR = "advisor"
    CUSTOMER = "customer"
    UNKNOWN = "unknown"


class IssueSeverity(str, enum.Enum):
    """Severity levels for detected call issues."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Organization(Base):
    __tablename__ = "organizations"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    name = Column(String(255), nullable=False, unique=True, index=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    teams = relationship("Team", back_populates="organization", cascade="all, delete-orphan")


class Team(Base):
    __tablename__ = "teams"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    organization = relationship("Organization", back_populates="teams")
    advisors = relationship("Advisor", back_populates="team", cascade="all, delete-orphan")


class Advisor(Base):
    __tablename__ = "advisors"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    team_id = Column(PGUUID(as_uuid=True), ForeignKey("teams.id"), nullable=False, index=True)
    name = Column(String(255), nullable=False, index=True)
    email = Column(String(255), nullable=True, unique=True)
    external_advisor_id = Column(String(255), nullable=True, unique=True, index=True)
    active = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    team = relationship("Team", back_populates="advisors")
    calls = relationship("Call", back_populates="advisor")


class Call(Base):
    __tablename__ = "calls"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    organization_id = Column(PGUUID(as_uuid=True), ForeignKey("organizations.id"), nullable=False, index=True)
    team_id = Column(PGUUID(as_uuid=True), ForeignKey("teams.id"), nullable=True, index=True)
    advisor_id = Column(PGUUID(as_uuid=True), ForeignKey("advisors.id"), nullable=True, index=True)

    source_name = Column(String(100), nullable=False, default="upload")
    external_call_id = Column(String(255), nullable=True, index=True)
    file_name = Column(String(255), nullable=False)
    audio_path = Column(String(500), nullable=False)
    mime_type = Column(String(100), nullable=True)
    duration_seconds = Column(Integer, nullable=True)
    language_detected = Column(String(50), nullable=True)
    processing_status = Column(Enum(ProcessingStatus, name="processing_status"), nullable=False, default=ProcessingStatus.RECEIVED)
    uploaded_at = Column(DateTime, nullable=False, server_default=func.now())
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    organization = relationship("Organization")
    team = relationship("Team")
    advisor = relationship("Advisor", back_populates="calls")
    transcript = relationship("Transcript", back_populates="call", uselist=False, cascade="all, delete-orphan")
    score = relationship("Score", back_populates="call", uselist=False, cascade="all, delete-orphan")
    issue_tags = relationship("IssueTag", back_populates="call", cascade="all, delete-orphan")
    feedback = relationship("Feedback", back_populates="call", uselist=False, cascade="all, delete-orphan")


class Transcript(Base):
    __tablename__ = "transcripts"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    call_id = Column(PGUUID(as_uuid=True), ForeignKey("calls.id"), nullable=False, unique=True, index=True)
    raw_text = Column(Text, nullable=False)
    merged_text = Column(Text, nullable=False)
    speaker_json = Column(JSON, nullable=False)
    pii_masked = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    call = relationship("Call", back_populates="transcript")


class Score(Base):
    __tablename__ = "scores"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    call_id = Column(PGUUID(as_uuid=True), ForeignKey("calls.id"), nullable=False, unique=True, index=True)

    overall_score = Column(Float, nullable=False)
    needs_discovery = Column(Float, nullable=False)
    empathy = Column(Float, nullable=False)
    product_knowledge = Column(Float, nullable=False)
    objection_handling = Column(Float, nullable=False)
    compliance = Column(Float, nullable=False)
    trial_booking = Column(Float, nullable=False)
    closing = Column(Float, nullable=False)
    executive_summary = Column(Text, nullable=False)
    coaching_recommendations = Column(Text, nullable=False)
    compliance_status = Column(String(50), nullable=False)
    analysis_json = Column(JSON, nullable=False)
    model_name = Column(String(100), nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    call = relationship("Call", back_populates="score")


class IssueTag(Base):
    __tablename__ = "issue_tags"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    call_id = Column(PGUUID(as_uuid=True), ForeignKey("calls.id"), nullable=False, index=True)
    timestamp_ms = Column(Integer, nullable=True)
    speaker = Column(Enum(SpeakerLabel, name="speaker_label"), nullable=False, default=SpeakerLabel.UNKNOWN)
    severity = Column(Enum(IssueSeverity, name="issue_severity"), nullable=False)
    exact_quote = Column(Text, nullable=False)
    reason = Column(Text, nullable=False)
    confidence = Column(Float, nullable=False, default=0.0)
    issue_type = Column(String(100), nullable=False)
    created_at = Column(DateTime, nullable=False, server_default=func.now())

    call = relationship("Call", back_populates="issue_tags")


class Feedback(Base):
    __tablename__ = "feedback"

    id = Column(PGUUID(as_uuid=True), primary_key=True, default=generate_uuid)
    call_id = Column(PGUUID(as_uuid=True), ForeignKey("calls.id"), nullable=False, unique=True, index=True)
    submitted_by = Column(String(255), nullable=True)
    rating = Column(Integer, nullable=True)
    comments = Column(Text, nullable=True)
    created_at = Column(DateTime, nullable=False, server_default=func.now())
    updated_at = Column(DateTime, nullable=False, server_default=func.now(), onupdate=func.now())

    call = relationship("Call", back_populates="feedback")


if __name__ == "__main__":
    print("tables:")
    for table_name in Base.metadata.tables:
        print(f"- {table_name}")