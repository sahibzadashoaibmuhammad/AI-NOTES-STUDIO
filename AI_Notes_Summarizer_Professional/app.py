"""AI Notes Summarizer & Study Assistant — Streamlit dashboard entrypoint."""
from __future__ import annotations

import streamlit as st

from analytics import count_words
from auth import login, register
from database import init_db
from summarizer import DEVICE
from ui_helpers import (
    EVALUATION_PAGE,
    HISTORY_PAGE,
    OVERVIEW_PAGE,
    WORKSPACE_PAGE,
    init_session_state,
    render_logout,
)

st.set_page_config(
    page_title="AI Notes Studio",
    page_icon=":material/auto_stories:",
    layout="wide",
    initial_sidebar_state="expanded",
)

init_db()
init_session_state()

if not st.session_state.user:
    st.title("AI Notes Studio", icon=":material/auto_stories:", anchor=False)
    st.caption(
        "Turn lecture notes and documents into structured summaries, interactive quizzes, flashcards, and study packs."
    )
    st.space("small")

    left, right = st.columns([1.2, 1], gap="large")
    with left:
        with st.grid(2, gap="medium"):
            with st.card("Smart summaries", icon=":material/summarize:", caption="Short, medium, or detailed"):
                st.write("Condense PDF, DOCX, TXT, or pasted lecture notes with DistilBART or a labelled TF-IDF fallback.")
            with st.card("Key insights", icon=":material/lightbulb:", caption="Points, topics, and terms"):
                st.write("Extract core definitions, simple English explanations, and ranked keyword charts automatically.")
            with st.card("Active recall", icon=":material/quiz:", caption="Quizzes and flashcards"):
                st.write("Practice with interactive multiple-choice questions and flip-style flashcard decks from your notes.")
            with st.card("Private history", icon=":material/shield_person:", caption="Local SQLite storage"):
                st.write("Track compression savings, revisit saved summaries, and export study packs to PDF, DOCX, or TXT.")
        st.space("small")
        st.info(
            "This is a local academic prototype. Accounts and saved summaries stay in SQLite on this computer.",
            title="Local workspace",
            icon=":material/info:",
        )

    with right:
        with st.card("Get started", icon=":material/login:", caption="Sign in to access your personal dashboard", height="content"):
            auth_mode = st.segmented_control(
                "Account mode",
                ["Sign in", "Create account"],
                default="Sign in",
                required=True,
                label_visibility="collapsed",
                key="auth_mode",
            )
            if auth_mode == "Create account":
                with st.form("signup_form", border=False):
                    name = st.text_input("Full name", placeholder="e.g. Ayesha Khan", key="signup_name")
                    email = st.text_input("Email address", placeholder="you@university.edu", key="signup_email")
                    password = st.text_input("Password", type="password", placeholder="At least 8 characters", key="signup_pw")
                    confirm = st.text_input("Confirm password", type="password", placeholder="Repeat password", key="signup_confirm")
                    submitted = st.form_submit_button(
                        "Create account",
                        type="primary",
                        icon=":material/person_add:",
                        width="stretch",
                    )
                if submitted:
                    if password != confirm:
                        st.error("Passwords do not match.", icon=":material/error:")
                    else:
                        ok, msg = register(name, email, password)
                        if ok:
                            st.success(msg, icon=":material/check_circle:")
                        else:
                            st.error(msg, icon=":material/error:")
            else:
                with st.form("login_form", border=False):
                    email = st.text_input("Email address", placeholder="you@university.edu", key="login_email")
                    password = st.text_input("Password", type="password", placeholder="Enter your password", key="login_pw")
                    submitted = st.form_submit_button(
                        "Sign in",
                        type="primary",
                        icon=":material/login:",
                        width="stretch",
                    )
                if submitted:
                    user = login(email, password)
                    if user:
                        st.session_state.user = user
                        st.rerun()
                    else:
                        st.error("Incorrect email or password.", icon=":material/error:")
    st.stop()

user = st.session_state.user

overview_page = st.Page(OVERVIEW_PAGE, title="Overview", icon=":material/dashboard:", default=True)
workspace_page = st.Page(WORKSPACE_PAGE, title="Study workspace", icon=":material/auto_stories:")
history_page = st.Page(HISTORY_PAGE, title="Summary history", icon=":material/history:")
evaluation_page = st.Page(EVALUATION_PAGE, title="Evaluation & models", icon=":material/science:")

navigation = st.navigation([overview_page, workspace_page, history_page, evaluation_page])

with st.sidebar:
    st.markdown("### :material/auto_stories: AI Notes Studio")
    st.caption(f"Signed in as **{user['name']}**")

    if st.session_state.doc_text:
        doc_words = count_words(st.session_state.doc_text)
        with st.container(border=True):
            st.caption("Active document")
            st.markdown(f"**{st.session_state.get('doc_name', 'Notes')[:28]}**")
            st.badge(f"{doc_words:,} words loaded", icon=":material/description:", color="blue")
    else:
        with st.container(border=True):
            st.caption("Active document")
            st.markdown("No document loaded yet")
            if st.button("Open workspace", icon=":material/upload_file:", width="stretch", key="sb_open_ws"):
                st.switch_page(WORKSPACE_PAGE)

    st.space("stretch")
    st.caption(f":material/memory: Runtime device: `{DEVICE}`")
    st.caption("Tip: switch Light / Dark mode from the top-right Settings menu.")
    st.button("Sign out", icon=":material/logout:", width="stretch", on_click=render_logout, key="sb_logout")

navigation.run()
