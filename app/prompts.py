"""Prompt templates for Gemini analysis."""

ANALYSIS_PROMPT = """You are analyzing a sales call transcript for FitNova.
Return JSON only.

Include:
- executive_summary
- overall_quality_score
- category_scores for needs_discovery, empathy, product_knowledge, objection_handling, compliance, trial_booking, closing
- detected_issues with timestamp, speaker, severity, exact_quote, reason, confidence
- action_items for concrete next steps
- coaching_recommendations
- positive_highlights
- final_verdict

Rules:
- Use only evidence from the transcript.
- Do not invent issues.
- If evidence is missing, do not create a flag.
"""


if __name__ == "__main__":
    print("prompts_ok")