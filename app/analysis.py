"""Gemini analysis helpers."""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

from loguru import logger

if __package__ is None:
    sys.path.append(str(Path(__file__).resolve().parent.parent))

from app.prompts import ANALYSIS_PROMPT

try:
    import google.generativeai as genai
except ImportError:  # optional at runtime
    genai = None


def build_analysis_payload(transcript_text: str) -> dict:
    return {"prompt": ANALYSIS_PROMPT, "transcript": transcript_text}


def analyze_transcript(transcript_text: str) -> dict:
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or genai is None:
        return _mock_analysis(transcript_text)

    try:
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-2.5-flash")
        response = model.generate_content(f"{ANALYSIS_PROMPT}\n\nTRANSCRIPT:\n{transcript_text}")
        return json.loads(response.text)
    except Exception:
        logger.exception("Gemini analysis failed")
        return _mock_analysis(transcript_text)


def _mock_analysis(transcript_text: str) -> dict:
    words = transcript_text.split()
    score = 70 if len(words) > 20 else 40
    return {
        "executive_summary": "Mock analysis result.",
        "overall_quality_score": score,
        "category_scores": {
            "needs_discovery": 7,
            "empathy": 6,
            "product_knowledge": 7,
            "objection_handling": 6,
            "compliance": 8,
            "trial_booking": 6,
            "closing": 6,
        },
        "detected_issues": [],
        "action_items": ["Ask more discovery questions.", "Confirm the next booking step."],
        "coaching_recommendations": ["Ask more discovery questions."],
        "positive_highlights": ["Conversation completed."],
        "final_verdict": "pass" if score >= 60 else "review",
    }


if __name__ == "__main__":
    print(json.dumps(analyze_transcript("hello there"), indent=2))