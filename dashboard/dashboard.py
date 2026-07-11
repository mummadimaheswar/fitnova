"""Streamlit dashboard for FitNova calls."""

from __future__ import annotations

from collections import Counter
from datetime import datetime
from tempfile import NamedTemporaryFile

import streamlit as st
from sqlalchemy import desc, func

from app.database import SessionLocal, init_db
from app.chatbot import answer_question
from app.pipeline import process_call
from app.models import Advisor, Call, IssueTag, ProcessingStatus, Score, Transcript


def _fmt_dt(value: datetime | None) -> str:
    return value.strftime("%Y-%m-%d %H:%M") if value else "-"


def _score_label(value: float | None) -> str:
    return "-" if value is None else f"{value:.1f}/100"


def load_overview() -> dict:
    with SessionLocal() as db:
        total_calls = db.query(func.count(Call.id)).scalar() or 0
        status_rows = db.query(Call.processing_status).all()
        avg_score = db.query(func.avg(Score.overall_score)).scalar()
        scored_calls = db.query(func.count(Score.id)).scalar() or 0
        tag_rows = db.query(IssueTag.issue_type, func.count(IssueTag.id)).group_by(IssueTag.issue_type).all()
        advisor_rows = db.query(Advisor.name).order_by(Advisor.name).all()

    return {
        "total_calls": total_calls,
        "by_status": Counter(status.value for (status,) in status_rows),
        "avg_score": float(avg_score) if avg_score is not None else None,
        "scored_calls": scored_calls,
        "tags": tag_rows,
        "advisors": [name for (name,) in advisor_rows],
    }


def load_calls(status_filter: str, advisor_filter: str) -> list[dict]:
    with SessionLocal() as db:
        query = (
            db.query(Call.id, Call.external_call_id, Call.processing_status, Call.uploaded_at, Call.duration_seconds, Advisor.name.label("advisor_name"))
            .outerjoin(Advisor, Call.advisor_id == Advisor.id)
            .order_by(desc(Call.uploaded_at).nullslast(), desc(Call.created_at))
        )
        if status_filter != "All":
            query = query.filter(Call.processing_status == ProcessingStatus(status_filter))
        if advisor_filter != "All":
            query = query.filter(Advisor.name == advisor_filter)

        return [
            {
                "id": row.id,
                "external_call_id": row.external_call_id,
                "status": row.processing_status,
                "started_at": row.uploaded_at,
                "duration_seconds": row.duration_seconds,
                "advisor_name": row.advisor_name,
            }
            for row in query.all()
        ]


def load_details(call_id: str):
    with SessionLocal() as db:
        call = (
            db.query(Call.id, Call.external_call_id, Call.processing_status, Call.uploaded_at, Call.duration_seconds, Advisor.name.label("advisor_name"))
            .outerjoin(Advisor, Call.advisor_id == Advisor.id)
            .filter(Call.id == call_id)
            .first()
        )
        if not call:
            return None
        score = db.query(Score).filter(Score.call_id == call_id).first()
        transcript = db.query(Transcript).filter(Transcript.call_id == call_id).first()
        tags = db.query(IssueTag).filter(IssueTag.call_id == call_id).all()
        return call, score, transcript, tags


def _set_chat_context(source_label: str, transcript_text: str, summary_text: str) -> None:
    st.session_state["chat_source_label"] = source_label
    st.session_state["chat_text"] = transcript_text
    st.session_state["chat_summary"] = summary_text


def main() -> None:
    init_db()
    overview = load_overview()

    st.set_page_config(page_title="FitNova Dashboard", page_icon="📞", layout="wide")
    st.title("FitNova Call Intelligence")
    st.caption("Minimal dashboard for call quality review")

    tab_dashboard, tab_upload, tab_chat = st.tabs(["Dashboard", "Audio Upload", "Chatbot"])

    with tab_dashboard:
        cols = st.columns(4)
        cols[0].metric("Total calls", overview["total_calls"])
        cols[1].metric("Scored calls", overview["scored_calls"])
        cols[2].metric("Average score", _score_label(overview["avg_score"]))
        cols[3].metric("Failed", overview["by_status"].get(ProcessingStatus.FAILED.value, 0))

        left, right = st.columns([1, 2])
        with left:
            status_filter = st.selectbox("Status", ["All"] + [s.value for s in ProcessingStatus])
            advisor_filter = st.selectbox("Advisor", ["All"] + overview["advisors"])
            st.subheader("Issue tags")
            for tag_type, count in overview["tags"]:
                st.write(f"{tag_type}: {count}")

        calls = load_calls(status_filter, advisor_filter)
        with right:
            if not calls:
                st.info("No calls found.")
                return
            options = {f"{row['external_call_id']} · {row['status'].value} · {row['advisor_name'] or 'Unassigned'}": row["id"] for row in calls}
            selected_label = st.selectbox("Call", list(options.keys()))

        details = load_details(options[selected_label])
        if not details:
            st.warning("No call details available.")
            return

        call, score, transcript, tags = details
        selected_call_id = str(call.id)
        if st.session_state.get("selected_call_id") != selected_call_id:
            st.session_state["selected_call_id"] = selected_call_id
            _set_chat_context(
                f"Selected call: {call.external_call_id}",
                transcript.merged_text if transcript else "",
                score.executive_summary if score else "",
            )
        detail_cols = st.columns(4)
        detail_cols[0].metric("Status", call.processing_status.value)
        detail_cols[1].metric("Advisor", call.advisor_name or "Unassigned")
        detail_cols[2].metric("Started", _fmt_dt(call.uploaded_at))
        detail_cols[3].metric("Duration", f"{call.duration_seconds or 0}s")

        if score:
            st.subheader("Scorecard")
            score_cols = st.columns(4)
            score_cols[0].metric("Overall", _score_label(score.overall_score))
            score_cols[1].metric("Discovery", f"{score.needs_discovery:.1f}")
            score_cols[2].metric("Compliance", f"{score.compliance:.1f}")
            score_cols[3].metric("Closing", f"{score.closing:.1f}")
            st.subheader("Actions")
            st.write(score.coaching_recommendations)

        st.subheader("Transcript")
        st.text_area("Transcript", transcript.merged_text if transcript else "", height=240)

        st.subheader("Issue timeline")
        for tag in tags:
            st.write(f"{tag.timestamp_ms or '-'} | {tag.speaker.value} | {tag.severity.value} | {tag.exact_quote}")

    with tab_upload:
        st.subheader("Upload Audio")
        uploaded_file = st.file_uploader("Choose a .wav, .mp3, or .m4a file", type=["wav", "mp3", "m4a"])
        if uploaded_file and st.button("Analyze uploaded audio"):
            suffix = "." + uploaded_file.name.split(".")[-1]
            with NamedTemporaryFile(delete=False, suffix=suffix) as temp_file:
                temp_file.write(uploaded_file.getbuffer())
                temp_path = temp_file.name
            st.session_state["uploaded_result"] = process_call(temp_path)
            uploaded_result = st.session_state["uploaded_result"]
            _set_chat_context(
                f"Uploaded audio: {uploaded_file.name}",
                uploaded_result.call.transcript.merged_text if uploaded_result.call.transcript else "",
                uploaded_result.score.executive_summary if uploaded_result.score else "",
            )
            st.success("Audio analyzed")

        uploaded_result = st.session_state.get("uploaded_result")
        if uploaded_result:
            st.metric("Uploaded score", _score_label(uploaded_result.score.overall_score if uploaded_result.score else None))
            st.write(uploaded_result.call.transcript.merged_text if uploaded_result.call.transcript else "")

    with tab_chat:
        st.subheader("Call Assistant")
        chat_source_label = st.session_state.get("chat_source_label", "No call selected")
        chat_text = st.session_state.get("chat_text", "")
        summary = st.session_state.get("chat_summary", "")
        st.caption(f"Current context: {chat_source_label}")

        question = st.chat_input("Ask about a call")
        if question:
            st.session_state.setdefault("chat_messages", []).append(("user", question))
            reply = answer_question(question, chat_text, summary)
            st.session_state["chat_messages"].append(("assistant", reply))

        for role, message in st.session_state.get("chat_messages", []):
            with st.chat_message(role):
                st.write(message)


if __name__ == "__main__":
    main()