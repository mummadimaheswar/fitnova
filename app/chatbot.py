"""Small call assistant helper."""

from __future__ import annotations

import os

from loguru import logger

try:
    import google.generativeai as genai
except ImportError:
    genai = None


def answer_question(question: str, transcript_text: str, summary: str = "") -> str:
    api_key = os.getenv("GEMINI_API_KEY", "")
    if not api_key or genai is None:
        return _mock_answer(question, transcript_text, summary)

    prompt = (
        "You are a FitNova call coach. Answer only from the transcript and summary. "
        "If the answer is not supported, say you do not know.\n\n"
        f"SUMMARY:\n{summary}\n\nTRANSCRIPT:\n{transcript_text}\n\nQUESTION:\n{question}"
    )
    try:
        genai.configure(api_key=api_key)
        response = genai.GenerativeModel("gemini-2.5-flash").generate_content(prompt)
        return (response.text or "").strip() or _mock_answer(question, transcript_text, summary)
    except Exception:
        logger.exception("Gemini chat failed")
        return _mock_answer(question, transcript_text, summary)


def _mock_answer(question: str, transcript_text: str, summary: str) -> str:
    text = transcript_text.lower()
    if "next step" in question.lower() or "booking" in question.lower():
        return "The next step is to confirm the booking time and send a follow-up message."
    if "summary" in question.lower():
        return summary or "No summary available."
    if "issue" in question.lower() or "problem" in question.lower():
        return "I do not see a clear issue in the current transcript."
    return "I can answer from the transcript, but this fallback is limited."


if __name__ == "__main__":
    print(answer_question("What is the next step?", "hello there"))