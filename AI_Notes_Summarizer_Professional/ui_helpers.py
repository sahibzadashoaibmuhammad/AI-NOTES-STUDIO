"""Shared UI helpers, cached loaders, dialogs, and session-state management."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from analytics import load_eval_samples_df, rows_to_history_df
from database import delete_summary, list_summaries
from summarizer import (
    load_assistant_model,
    load_summary_model,
    load_translation_model,
)

WORKSPACE_PAGE = "app_pages/workspace.py"
OVERVIEW_PAGE = "app_pages/overview.py"
HISTORY_PAGE = "app_pages/history.py"
EVALUATION_PAGE = "app_pages/evaluation.py"


def init_session_state() -> None:
    """Initialize all application session-state keys in one place."""
    defaults = {
        "user": None,
        "doc_text": "",
        "doc_name": "",
        "ocr_used": False,
        "results": {},
        "qa_history": [],
        "summary_fallback": None,
        "assistant_fallback": None,
        "mcq_answers": {},
        "flashcard_index": 0,
        "flashcard_revealed": False,
        "flashcard_mastered": set(),
        "eval_rubric_df": None,
        "workspace_tool": "Summary",
    }
    for key, value in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = value


def set_active_document(name: str, text: str, ocr_used: bool = False) -> None:
    """Load a new document into session state and reset derived study outputs."""
    st.session_state.doc_name = name
    st.session_state.doc_text = text.strip()
    st.session_state.ocr_used = ocr_used
    st.session_state.results = {}
    st.session_state.qa_history = []
    st.session_state.mcq_answers = {}
    st.session_state.flashcard_index = 0
    st.session_state.flashcard_revealed = False
    st.session_state.flashcard_mastered = set()


@st.cache_resource(show_spinner=False)
def get_summary_model():
    return load_summary_model()


@st.cache_resource(show_spinner=False)
def get_assistant_model():
    return load_assistant_model()


@st.cache_resource(show_spinner=False)
def get_translation_model():
    return load_translation_model()


@st.cache_data(ttl=300, show_spinner=False)
def get_eval_samples() -> pd.DataFrame:
    return load_eval_samples_df()


def load_user_history_df(user_id: int, limit: int = 200) -> pd.DataFrame:
    """Fetch and enrich summaries owned by the signed-in user."""
    rows = list_summaries(user_id, limit=limit)
    return rows_to_history_df(rows)


def model_mode_badge(is_fallback: bool | None, model_label: str) -> None:
    """Display a clear text + icon status badge for neural vs fallback inference."""
    if is_fallback is True:
        st.badge("Extractive fallback (TF-IDF)", icon=":material/info:", color="orange")
    elif is_fallback is False:
        st.badge(f"{model_label} (neural)", icon=":material/auto_awesome:", color="green")
    else:
        st.badge("On-demand loading", icon=":material/memory:", color="gray")


@st.dialog("Summary details", width="large", position="right")
def open_summary_drawer(record: dict, user_id: int) -> None:
    """Side drawer displaying a saved summary, its source text, and actions."""
    st.subheader(record["filename"], icon=":material/description:", anchor=False)
    created = record["created_at"]
    created_str = created.strftime("%b %d, %Y at %H:%M") if pd.notna(created) else str(record.get("date", ""))
    st.caption(f"Saved {created_str}")

    with st.container(horizontal=True):
        st.badge(record["summary_length"], icon=":material/tune:", color="blue")
        st.badge(f"{record['source_words']:,} source words", icon=":material/notes:", color="gray")
        st.badge(f"{record['compression_pct']:.0f}% shorter", icon=":material/compress:", color="green")

    with st.card("Summary", icon=":material/summarize:"):
        st.write(record["summary"])

    if record.get("source_text"):
        with st.expander("Source notes preview", icon=":material/article:"):
            preview = record["source_text"]
            st.text(preview[:12000])
            if len(preview) > 12000:
                st.caption("Showing the first 12,000 characters.")

    with st.container(horizontal=True):
        st.download_button(
            "Download TXT",
            data=record["summary"],
            file_name=f"{record['filename'].rsplit('.', 1)[0]}_summary.txt",
            mime="text/plain",
            icon=":material/download:",
        )
        if record.get("source_text") and st.button(
            "Load into workspace",
            icon=":material/open_in_new:",
            key=f"drawer_load_{record['id']}",
        ):
            set_active_document(record["filename"], record["source_text"])
            st.switch_page(WORKSPACE_PAGE)
        if st.button(
            "Delete",
            icon=":material/delete:",
            type="secondary",
            key=f"drawer_del_{record['id']}",
        ):
            delete_summary(user_id, record["id"])
            st.toast("Summary deleted.", icon=":material/delete:")
            st.rerun()


def render_logout() -> None:
    """Clear user session state and return to the sign-in screen."""
    st.session_state.user = None
    st.session_state.doc_text = ""
    st.session_state.doc_name = ""
    st.session_state.results = {}
    st.session_state.qa_history = []
    st.session_state.mcq_answers = {}
    st.session_state.flashcard_index = 0
    st.session_state.flashcard_revealed = False
    st.session_state.flashcard_mastered = set()
    st.rerun()
