"""Summary history page with search, filters, analytics, and side-drawer details."""
from __future__ import annotations

import streamlit as st

from analytics import format_reading_time
from ui_helpers import (
    WORKSPACE_PAGE,
    load_user_history_df,
    open_summary_drawer,
)

user = st.session_state.user
history_df = load_user_history_df(user["id"], limit=500)

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Summary history", icon=":material/history:", anchor=False)
    st.space("stretch")
    if st.button("New summary", type="primary", icon=":material/add:", size="medium", key="hist_new"):
        st.switch_page(WORKSPACE_PAGE)

st.caption("Private SQLite archive of summaries saved under your account. Click **View** to inspect, reload, download, or delete.")

if history_df.empty:
    st.info(
        "You have not saved any summaries yet. Generate a summary in the Study workspace and click **Save to history**.",
        title="No saved summaries",
        icon=":material/inbox:",
    )
    st.stop()

# --- Filter Toolbar ---
with st.container(horizontal=True, vertical_alignment="bottom"):
    query = st.text_input(
        "Search filename or summary text",
        placeholder="Search notes, topics, or filenames...",
        icon=":material/search:",
        key="hist_search",
    )
    selected_lengths = st.pills(
        "Summary length",
        ["Short", "Medium", "Detailed"],
        selection_mode="multi",
        key="hist_length_filter",
    )
    sort_by = st.selectbox(
        "Sort by",
        ["Newest first", "Oldest first", "Most words", "Highest compression"],
        key="hist_sort",
    )

filtered = history_df.copy()
if query.strip():
    q = query.strip().lower()
    mask = (
        filtered["filename"].str.lower().str.contains(q, na=False)
        | filtered["summary"].str.lower().str.contains(q, na=False)
    )
    filtered = filtered[mask]
if selected_lengths:
    filtered = filtered[filtered["summary_length"].isin(selected_lengths)]

sort_map = {
    "Newest first": ("id", False),
    "Oldest first": ("id", True),
    "Most words": ("source_words", False),
    "Highest compression": ("compression_pct", False),
}
col_name, ascending = sort_map[sort_by]
filtered = filtered.sort_values(col_name, ascending=ascending).reset_index(drop=True)

# --- Filtered KPIs ---
total_saved_words = int(filtered["words_saved"].sum())
k1, k2, k3 = st.columns(3)
k1.metric("Matching summaries", f"{len(filtered):,}", delta=f"of {len(history_df):,} total", delta_color="off", border=True, height="stretch")
k2.metric("Source words", f"{int(filtered['source_words'].sum()):,}", border=True, height="stretch")
k3.metric("Reading time saved", format_reading_time(total_saved_words), border=True, height="stretch")

st.space("small")

with st.card("Saved records", icon=":material/table_chart:", caption="Sorted and filtered view of your private summaries"):
    if filtered.empty:
        st.warning("No summaries match your current search and length filters.", icon=":material/filter_list_off:")
    else:
        display_df = filtered.copy()
        display_df["snippet"] = display_df["summary"].str.slice(0, 95).str.replace("\n", " ")
        display_df["action"] = ":material/visibility: View"

        def _handle_history_action() -> None:
            click = st.session_state.hist_row_action
            if click is not None and 0 <= click.row < len(display_df):
                open_summary_drawer(display_df.iloc[click.row].to_dict(), user["id"])

        st.dataframe(
            display_df[
                [
                    "filename",
                    "summary_length",
                    "source_words",
                    "summary_words",
                    "compression_pct",
                    "date",
                    "snippet",
                    "action",
                ]
            ],
            hide_index=True,
            alt="Filtered list of saved summaries with compression progress and view action",
            column_config={
                "filename": st.column_config.TextColumn("Document", width="medium"),
                "summary_length": st.column_config.TextColumn("Length"),
                "source_words": st.column_config.NumberColumn("Source words", format="%,d"),
                "summary_words": st.column_config.NumberColumn("Summary words", format="%,d"),
                "compression_pct": st.column_config.ProgressColumn(
                    "Reduced", min_value=0, max_value=100, format="%.0f%%"
                ),
                "date": st.column_config.TextColumn("Saved date"),
                "snippet": st.column_config.TextColumn("Summary preview", width="large"),
                "action": st.column_config.ButtonColumn(
                    "Details",
                    key="hist_row_action",
                    on_click=_handle_history_action,
                    type="tertiary",
                ),
            },
        )
