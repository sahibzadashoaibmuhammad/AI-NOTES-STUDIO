"""Dashboard overview: KPIs, charts, quick-start samples, and recent activity."""
from __future__ import annotations

import pandas as pd
import streamlit as st

from analytics import (
    build_daily_activity,
    build_length_breakdown,
    compute_document_stats,
    format_reading_time,
)
from ui_helpers import (
    EVALUATION_PAGE,
    HISTORY_PAGE,
    WORKSPACE_PAGE,
    get_eval_samples,
    load_user_history_df,
    open_summary_drawer,
    set_active_document,
)

user = st.session_state.user
history_df = load_user_history_df(user["id"], limit=250)
doc_text = st.session_state.doc_text
doc_stats = compute_document_stats(doc_text)

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Study dashboard", icon=":material/dashboard:", anchor=False)
    st.space("stretch")
    if st.button("Open workspace", type="primary", icon=":material/add:", size="medium", key="ov_new_note"):
        st.switch_page(WORKSPACE_PAGE)

st.caption(
    f"Welcome back, {user['name']}. Track summarized notes, reading time saved, and jump straight into studying."
)

# --- KPI Row ---
total_summaries = len(history_df)
total_source_words = int(history_df["source_words"].sum()) if not history_df.empty else 0
total_words_saved = int(history_df["words_saved"].sum()) if not history_df.empty else 0
avg_compression = float(history_df["compression_pct"].mean()) if not history_df.empty else 0.0

daily_df = build_daily_activity(history_df)
spark_words = daily_df["source_words"].tolist()[-12:] if len(daily_df) >= 2 else None
spark_counts = daily_df["summaries"].tolist()[-12:] if len(daily_df) >= 2 else None

kpi_cols = st.columns(4)
kpi_cols[0].metric(
    "Saved summaries",
    f"{total_summaries:,}",
    delta=f"{len(daily_df)} active day(s)" if total_summaries else "0 saved yet",
    delta_color="off",
    chart_data=spark_counts,
    chart_type="bar",
    border=True,
    height="stretch",
)
kpi_cols[1].metric(
    "Words processed",
    f"{total_source_words:,}",
    delta=f"{total_words_saved:,} words condensed" if total_summaries else "No notes saved",
    delta_color="off",
    chart_data=spark_words,
    chart_type="area",
    border=True,
    height="stretch",
)
kpi_cols[2].metric(
    "Avg. compression",
    f"{avg_compression:.0f}%",
    delta=f"~{format_reading_time(total_words_saved)} saved" if total_words_saved else "0 sec saved",
    delta_color="off",
    border=True,
    height="stretch",
)
kpi_cols[3].metric(
    "Active document",
    f"{doc_stats['words']:,} words" if doc_text else "None",
    delta=f"{doc_stats['read_time_label']} read" if doc_text else "Upload or load a sample",
    delta_color="off",
    border=True,
    height="stretch",
)

st.space("small")

# --- Charts Row ---
left_col, right_col = st.columns([1.6, 1], gap="medium")

with left_col.card(
    "Summarization volume",
    icon=":material/monitoring:",
    caption="Source words vs. summary words by date",
):
    if not daily_df.empty:
        chart_df = daily_df[["date", "source_words", "summary_words"]].rename(
            columns={"date": "Date", "source_words": "Source words", "summary_words": "Summary words"}
        )
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "legend": {"bottom": 0},
                "grid": {"left": "3%", "right": "4%", "bottom": "16%", "top": "10%", "containLabel": True},
                "dataset": {"source": chart_df},
                "xAxis": {"type": "category"},
                "yAxis": {"type": "value"},
                "series": [
                    {"type": "bar", "name": "Source words", "encode": {"x": "Date", "y": "Source words"}},
                    {"type": "bar", "name": "Summary words", "encode": {"x": "Date", "y": "Summary words"}},
                ],
            },
            height=280,
            alt="Daily source words compared with condensed summary words",
        )
    else:
        st.info(
            "Save your first summary in the Study workspace to populate daily volume trends here.",
            title="No saved history yet",
            icon=":material/bar_chart:",
        )
        st.caption("Quick start: load a sample lecture note below to explore live summarization and charts.")

with right_col.card(
    "Summary length mix",
    icon=":material/donut_large:",
    caption="Distribution across Short, Medium, and Detailed",
):
    if not history_df.empty:
        mix_df = build_length_breakdown(history_df)
        mix_df = mix_df[mix_df["count"] > 0].reset_index(drop=True)
        st.echarts_chart(
            {
                "tooltip": {"trigger": "item", "formatter": "{b}: {c} ({d}%)"},
                "legend": {"bottom": 0},
                "dataset": {"source": mix_df},
                "series": [
                    {
                        "type": "pie",
                        "radius": ["48%", "76%"],
                        "center": ["50%", "44%"],
                        "avoidLabelOverlap": True,
                        "label": {"show": False},
                        "emphasis": {"label": {"show": True, "fontWeight": "bold"}},
                        "encode": {"itemName": "length", "value": "count"},
                    }
                ],
            },
            height=280,
            alt="Share of saved summaries by length setting",
        )
    else:
        samples_df = get_eval_samples()
        valid_samples = samples_df[samples_df["synthetic_source_notes"].str.len() > 0].copy()
        if not valid_samples.empty:
            valid_samples["words"] = valid_samples["synthetic_source_notes"].str.split().str.len()
            preview_df = valid_samples[["topic", "words"]].rename(columns={"topic": "Topic", "words": "Words"})
            st.echarts_chart(
                {
                    "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                    "grid": {"left": "3%", "right": "6%", "bottom": "8%", "top": "10%", "containLabel": True},
                    "dataset": {"source": preview_df},
                    "xAxis": {"type": "value"},
                    "yAxis": {"type": "category", "inverse": True},
                    "series": [{"type": "bar", "name": "Words", "encode": {"x": "Words", "y": "Topic"}}],
                },
                height=240,
                alt="Word counts for the four included synthetic sample notes",
            )
            st.caption("Showing included synthetic sample notes (not user history).")
        else:
            st.caption("No summary breakdown available yet.")

st.space("small")

# --- Bottom Row: Recent summaries + Quick actions / Active doc keywords ---
rec_col, act_col = st.columns([1.6, 1], gap="medium")

with rec_col.card(
    "Recent saved summaries",
    icon=":material/history:",
    caption="Click View to open details, download, or reload notes",
) as recent_card:
    if not history_df.empty and recent_card.header_extras.button(
        "View all", icon=":material/arrow_forward:", key="ov_view_all"
    ):
        st.switch_page(HISTORY_PAGE)

    if not history_df.empty:
        recent = history_df.head(6).copy().reset_index(drop=True)
        recent["action"] = ":material/visibility: View"

        def _open_recent_row() -> None:
            click = st.session_state.ov_recent_action
            if click is not None and 0 <= click.row < len(recent):
                open_summary_drawer(recent.iloc[click.row].to_dict(), user["id"])

        st.dataframe(
            recent[
                ["filename", "summary_length", "source_words", "compression_pct", "date", "action"]
            ],
            hide_index=True,
            alt="Most recently saved summaries with quick view action",
            column_config={
                "filename": st.column_config.TextColumn("Document", width="medium"),
                "summary_length": st.column_config.TextColumn("Length"),
                "source_words": st.column_config.NumberColumn("Words", format="%,d"),
                "compression_pct": st.column_config.ProgressColumn(
                    "Reduced", min_value=0, max_value=100, format="%.0f%%"
                ),
                "date": st.column_config.TextColumn("Saved"),
                "action": st.column_config.ButtonColumn(
                    "Details",
                    key="ov_recent_action",
                    on_click=_open_recent_row,
                    type="tertiary",
                ),
            },
        )
    else:
        st.write("Pick a synthetic sample note to test summarization, keywords, Q&A, quizzes, and flashcards immediately:")
        samples_df = get_eval_samples()
        valid_samples = samples_df[samples_df["synthetic_source_notes"].str.len() > 0].reset_index(drop=True)
        for idx, row in valid_samples.iterrows():
            with st.container(horizontal=True, vertical_alignment="center"):
                st.markdown(f"**{row['topic']}** · `{row['case_type']}`")
                st.space("stretch")
                if st.button("Load note", key=f"ov_sample_{idx}", icon=":material/play_arrow:", size="small"):
                    set_active_document(f"{row['topic']} (sample)", row["synthetic_source_notes"])
                    st.switch_page(WORKSPACE_PAGE)

with act_col.card(
    "Active document focus" if doc_text else "Quick workflow",
    icon=":material/hub:" if doc_text else ":material/bolt:",
    caption="Top TF-IDF keywords in loaded notes" if doc_text else "Recommended steps to study faster",
):
    if doc_text and not doc_stats["top_terms"].empty:
        terms_df = doc_stats["top_terms"].head(8).rename(columns={"term": "Term", "score": "Score"})
        st.echarts_chart(
            {
                "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                "grid": {"left": "3%", "right": "8%", "bottom": "8%", "top": "6%", "containLabel": True},
                "dataset": {"source": terms_df},
                "xAxis": {"type": "value", "max": 100},
                "yAxis": {"type": "category", "inverse": True},
                "series": [{"type": "bar", "name": "Relative score", "encode": {"x": "Score", "y": "Term"}}],
            },
            height=220,
            alt="Top keywords ranked by TF-IDF score in the active document",
        )
        if st.button("Continue in workspace", icon=":material/arrow_forward:", width="stretch", key="ov_continue"):
            st.switch_page(WORKSPACE_PAGE)
    else:
        st.markdown(
            """
1. **Upload or paste** a PDF, DOCX, or TXT file in the Study workspace.
2. **Generate a summary** and inspect extracted key points and keywords.
3. **Quiz yourself** with interactive MCQs and flashcards grounded in your notes.
4. **Save & export** your study pack to TXT, PDF, or DOCX.
            """
        )
        st.space("stretch")
        with st.container(horizontal=True):
            if st.button("Study workspace", type="primary", icon=":material/auto_stories:", width="stretch", key="ov_go_ws"):
                st.switch_page(WORKSPACE_PAGE)
            if st.button("Evaluation", icon=":material/science:", width="stretch", key="ov_go_eval"):
                st.switch_page(EVALUATION_PAGE)
