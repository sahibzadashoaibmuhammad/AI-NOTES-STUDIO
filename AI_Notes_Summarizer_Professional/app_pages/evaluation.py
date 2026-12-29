"""Evaluation protocol, synthetic sample explorer, human scoring rubric, and model info."""
from __future__ import annotations

import pandas as pd
import streamlit as st

import summarizer as summarizer_engine
from summarizer import (
    ASSISTANT_MODEL_NAME,
    DEVICE,
    SUMMARY_MODEL_NAME,
    TRANSLATION_MODEL_NAME,
    generate_summary,
)
from ui_helpers import (
    WORKSPACE_PAGE,
    get_eval_samples,
    set_active_document,
)

st.title("Evaluation & models", icon=":material/science:", anchor=False)
st.caption("Model architecture, runtime status, synthetic test samples, and human evaluation scoring sheet.")

# --- Model & Runtime Status Grid ---
with st.grid(4, gap="medium"):
    with st.card("Runtime device", icon=":material/memory:", caption="Compute backend"):
        st.markdown(f"**`{DEVICE}`**")
        st.badge("Active", icon=":material/check_circle:", color="green")
    with st.card("Summarizer", icon=":material/summarize:", caption="Abstractive primary"):
        st.markdown(f"`{SUMMARY_MODEL_NAME}`")
        st.caption("Fallback: TF-IDF extractive ranking")
    with st.card("Study assistant", icon=":material/psychology:", caption="Q&A, MCQs, flashcards"):
        st.markdown(f"`{ASSISTANT_MODEL_NAME}`")
        st.caption("Fallback: retrieval + extractive")
    with st.card("Translation", icon=":material/translate:", caption="English to Urdu"):
        st.markdown(f"`{TRANSLATION_MODEL_NAME}`")
        st.caption("Requires neural model")

if summarizer_engine.AI_BACKEND_ERROR:
    st.warning(
        summarizer_engine.AI_BACKEND_ERROR,
        title="Last Hugging Face backend message",
        icon=":material/warning:",
    )

st.space("small")

# --- Synthetic Samples Explorer ---
samples_df = get_eval_samples()

with st.card(
    "Synthetic evaluation samples",
    icon=":material/dataset:",
    caption="5 synthetic cases from data/evaluation_samples.csv (4 notes + 1 empty validation test)",
):
    if samples_df.empty:
        st.info("No evaluation CSV found at `data/evaluation_samples.csv`.", icon=":material/info:")
    else:
        st.dataframe(
            samples_df[["sample_id", "case_type", "topic", "synthetic_source_notes", "reference_summary_draft"]],
            hide_index=True,
            alt="Synthetic evaluation samples used for software testing and human review",
            column_config={
                "sample_id": st.column_config.TextColumn("ID", width="small"),
                "case_type": st.column_config.TextColumn("Case"),
                "topic": st.column_config.TextColumn("Topic"),
                "synthetic_source_notes": st.column_config.TextColumn("Synthetic source notes", width="large"),
                "reference_summary_draft": st.column_config.TextColumn("Reference draft", width="large"),
            },
        )
        valid = samples_df[samples_df["synthetic_source_notes"].str.len() > 0].reset_index(drop=True)
        with st.container(horizontal=True, vertical_alignment="bottom"):
            selected_id = st.selectbox(
                "Inspect or run a sample case",
                valid["sample_id"].tolist(),
                format_func=lambda sid: f"{sid} — {valid.loc[valid['sample_id'] == sid, 'topic'].iloc[0]}",
                key="eval_sample_select",
            )
            if st.button("Open in workspace", type="primary", icon=":material/open_in_new:", key="eval_open_ws"):
                row = valid[valid["sample_id"] == selected_id].iloc[0]
                set_active_document(f"{row['topic']} ({row['sample_id']})", row["synthetic_source_notes"])
                st.switch_page(WORKSPACE_PAGE)
            if st.button("Preview fallback summary", icon=":material/play_arrow:", key="eval_preview_fb"):
                row = valid[valid["sample_id"] == selected_id].iloc[0]
                st.session_state["eval_fb_preview"] = (
                    selected_id,
                    row["reference_summary_draft"],
                    generate_summary(row["synthetic_source_notes"], "Short"),
                )
        if st.session_state.get("eval_fb_preview"):
            sid, ref_draft, fb_out = st.session_state["eval_fb_preview"]
            c1, c2 = st.columns(2)
            with c1.container(border=True):
                st.caption(f"{sid} — Extractive fallback output (Short)")
                st.write(fb_out)
            with c2.container(border=True):
                st.caption(f"{sid} — Reference summary draft")
                st.write(ref_draft)

st.space("small")

# --- Interactive Human Evaluation Rubric ---
if st.session_state.eval_rubric_df is None:
    st.session_state.eval_rubric_df = pd.DataFrame(
        [
            {"Test ID": "SYN-01", "Topic": "Photosynthesis", "Factuality": None, "Coverage": None, "Readability": None, "Conciseness": None, "Observations": ""},
            {"Test ID": "SYN-02", "Topic": "Water cycle", "Factuality": None, "Coverage": None, "Readability": None, "Conciseness": None, "Observations": ""},
            {"Test ID": "SYN-03", "Topic": "Operating systems", "Factuality": None, "Coverage": None, "Readability": None, "Conciseness": None, "Observations": ""},
            {"Test ID": "SYN-04", "Topic": "Networking and security", "Factuality": None, "Coverage": None, "Readability": None, "Conciseness": None, "Observations": ""},
        ]
    )

with st.card(
    "Human evaluation worksheet",
    icon=":material/rate_review:",
    caption="Score reviewed outputs from 1 (poor) to 5 (strong) — leave blank until reviewed",
):
    edited = st.data_editor(
        st.session_state.eval_rubric_df,
        hide_index=True,
        disabled=["Test ID", "Topic"],
        key="eval_rubric_editor",
        alt="Editable human evaluation scoring rubric for factual consistency, coverage, readability, and conciseness",
        column_config={
            "Factuality": st.column_config.NumberColumn("Factuality (1–5)", min_value=1, max_value=5, step=1),
            "Coverage": st.column_config.NumberColumn("Coverage (1–5)", min_value=1, max_value=5, step=1),
            "Readability": st.column_config.NumberColumn("Readability (1–5)", min_value=1, max_value=5, step=1),
            "Conciseness": st.column_config.NumberColumn("Conciseness (1–5)", min_value=1, max_value=5, step=1),
            "Observations": st.column_config.TextColumn("Backend / observations", width="large"),
        },
    )

    score_cols = ["Factuality", "Coverage", "Readability", "Conciseness"]
    numeric_scores = edited[score_cols].apply(pd.to_numeric, errors="coerce")
    m_cols = st.columns(4)
    for col, metric_name in zip(m_cols, score_cols):
        series = numeric_scores[metric_name].dropna()
        val = f"{series.mean():.2f} / 5" if not series.empty else "—"
        col.metric(f"Mean {metric_name.lower()}", val, delta=f"{len(series)}/4 scored", delta_color="off", border=True, height="stretch")

    st.download_button(
        "Export worksheet CSV",
        data=edited.to_csv(index=False).encode("utf-8"),
        file_name="human_evaluation_scores.csv",
        mime="text/csv",
        icon=":material/download:",
    )

st.space("small")

# --- Limitations & Stack ---
left, right = st.columns(2, gap="medium")
with left.card("Technology stack", icon=":material/layers:", caption="Core libraries used in this application"):
    st.table(
        {
            "Interface": "Streamlit 1.69 with Apache ECharts & Geist theme",
            "Summarization": "DistilBART CNN (`sshleifer/distilbart-cnn-12-6`)",
            "Study assistant": "FLAN-T5 Base (`google/flan-t5-base`)",
            "Retrieval & fallback": "scikit-learn TF-IDF & cosine similarity",
            "Translation": "MarianMT (`Helsinki-NLP/opus-mt-en-ur`)",
            "Documents & export": "pypdf, python-docx, ReportLab",
            "Persistence & auth": "SQLite + PBKDF2-HMAC-SHA256 hashing",
        },
        border="horizontal",
        alt="Technology stack summary table",
    )

with right.card("Known limitations", icon=":material/info:", caption="Important academic & reliability caveats"):
    st.markdown(
        """
- Pretrained generation can omit details or produce inaccurate claims — always verify against the source notes.
- Extractive fallback selects original sentences and does **not** perform abstractive rewriting.
- Fallback MCQs and flashcards are basic revision aids and require human review.
- Scanned PDF OCR requires separately installed Tesseract and Poppler tools.
- Urdu translation requires MarianMT and is unavailable in fallback mode.
- Local SQLite authentication is intended for classroom demonstration, not public production deployment.
        """
    )
