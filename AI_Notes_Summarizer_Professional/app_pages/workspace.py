"""Interactive study workspace: upload, summarize, analyze, Q&A, quiz, translate, and export."""
from __future__ import annotations

import pandas as pd
import streamlit as st

import summarizer as summarizer_engine
from analytics import (
    compute_document_stats,
    count_words,
    parse_flashcards,
    parse_mcqs,
)
from database import save_summary
from export_utils import make_docx, make_pdf, make_txt
from summarizer import (
    ask_question_about_notes,
    explain_simply,
    extract_key_points,
    extract_topics_and_keywords,
    generate_flashcards,
    generate_mcqs,
    generate_summary,
    translate_english_to_urdu,
)
from ui_helpers import (
    get_assistant_model,
    get_eval_samples,
    get_summary_model,
    get_translation_model,
    model_mode_badge,
    set_active_document,
)
from utils.document_reader import extract_document

user = st.session_state.user

with st.container(horizontal=True, vertical_alignment="center"):
    st.title("Study workspace", icon=":material/auto_stories:", anchor=False)
    st.space("stretch")
    if st.session_state.doc_text and st.button(
        "Clear notes", icon=":material/close:", type="secondary", size="medium", key="ws_clear_doc"
    ):
        set_active_document("", "")
        st.rerun()

st.caption(
    "Upload PDF, DOCX, or TXT notes, paste text, or load a synthetic sample. Uses pretrained Hugging Face models when available, with labelled TF-IDF extractive fallbacks."
)

# --- Document input section ---
with st.expander(
    "Add or change study document",
    icon=":material/upload_file:",
    expanded=not bool(st.session_state.doc_text),
):
    in_left, in_right = st.columns([1, 1.15], gap="medium")
    with in_left:
        upload = st.file_uploader(
            "Upload document (PDF, DOCX, or TXT)",
            type=["pdf", "docx", "txt"],
            help="Supported formats: text-based PDF, DOCX, and TXT (up to 20 MB).",
            key="ws_uploader",
        )
        if upload is not None and st.button(
            "Process uploaded file",
            type="primary",
            icon=":material/document_scanner:",
            width="stretch",
            key="ws_process_upload",
        ):
            try:
                with st.spinner("Extracting text from document..."):
                    extracted, ocr = extract_document(upload.name, upload.getvalue(), use_ocr=False)
                set_active_document(upload.name, extracted, ocr_used=ocr)
                st.toast(f"Loaded {upload.name}", icon=":material/check_circle:")
                st.rerun()
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")

        samples_df = get_eval_samples()
        valid_samples = samples_df[samples_df["synthetic_source_notes"].str.len() > 0].reset_index(drop=True)
        if not valid_samples.empty:
            st.caption("Or try a synthetic sample note:")
            chosen_topic = st.pills(
                "Sample notes",
                valid_samples["topic"].tolist(),
                selection_mode="single",
                label_visibility="collapsed",
                key="ws_sample_pill",
            )
            if chosen_topic and st.button(
                f"Load '{chosen_topic}' sample",
                icon=":material/science:",
                width="stretch",
                key="ws_load_sample_btn",
            ):
                row = valid_samples[valid_samples["topic"] == chosen_topic].iloc[0]
                set_active_document(f"{row['topic']} (sample)", row["synthetic_source_notes"])
                st.rerun()

    with in_right:
        pasted = st.text_area(
            "Paste lecture notes",
            height=175,
            placeholder="Paste lecture notes, article paragraphs, or study material here...",
            key="ws_pasted_text",
        )
        if st.button(
            "Load pasted text",
            type="primary",
            icon=":material/content_paste_go:",
            disabled=not pasted.strip(),
            width="stretch",
            key="ws_load_pasted",
        ):
            set_active_document("Pasted notes", pasted.strip())
            st.rerun()

# --- Stop cleanly if no document loaded ---
if not st.session_state.doc_text:
    st.info(
        "Upload a document, paste notes, or pick one of the sample topics above to activate the study studio.",
        title="No document loaded",
        icon=":material/upload_file:",
    )
    st.stop()

text = st.session_state.doc_text
doc_name = st.session_state.get("doc_name", "Notes")
stats = compute_document_stats(text)
r = st.session_state.results

# --- Document KPI Strip ---
kpi_cols = st.columns(4)
kpi_cols[0].metric("Source words", f"{stats['words']:,}", border=True, height="stretch")
kpi_cols[1].metric("Sentences", f"{stats['sentences']:,}", border=True, height="stretch")
kpi_cols[2].metric("Est. reading time", stats["read_time_label"], border=True, height="stretch")
kpi_cols[3].metric(
    "Lexical richness",
    f"{stats['lexical_diversity_pct']:.0f}%",
    help="Percentage of unique words relative to total words.",
    border=True,
    height="stretch",
)

with st.expander(f"Preview source text — {doc_name}", icon=":material/article:"):
    st.text(text[:10000])
    if len(text) > 10000:
        st.caption("Preview truncated to 10,000 characters. All processing uses the full document.")

st.space("small")

# --- Studio Tool Switcher (prevents hidden tabs from running every rerun) ---
tool = st.segmented_control(
    "Study tool",
    [
        ":material/summarize: Summary",
        ":material/lightbulb: Key insights",
        ":material/chat: Ask notes",
        ":material/quiz: Quiz & flashcards",
        ":material/translate: Urdu",
        ":material/download: Export",
    ],
    default=":material/summarize: Summary",
    required=True,
    label_visibility="collapsed",
    key="ws_tool_switch",
)

# ==================== 1. SUMMARY ====================
if tool.endswith("Summary"):
    with st.card("Generate summary", icon=":material/summarize:", caption="Choose output detail and save to your history") as sum_card:
        with sum_card.header_extras:
            model_mode_badge(st.session_state.summary_fallback, "DistilBART")

        c1, c2 = st.columns([1.4, 1], vertical_alignment="bottom")
        length = c1.segmented_control(
            "Summary length",
            ["Short", "Medium", "Detailed"],
            default=r.get("summary_length", "Medium"),
            required=True,
            key="ws_sum_length",
        )
        run_sum = c2.button(
            "Generate summary",
            type="primary",
            icon=":material/auto_awesome:",
            width="stretch",
            key="ws_gen_sum",
        )
        if run_sum:
            try:
                with st.spinner("Loading DistilBART and generating summary..."):
                    tok, model = get_summary_model()
                    st.session_state.summary_fallback = tok is None or model is None
                    r["summary"] = generate_summary(text, length, tok, model)
                    r["summary_length"] = length
            except Exception as exc:
                st.error(f"Summary generation failed: {exc}", icon=":material/error:")

    if r.get("summary"):
        if st.session_state.get("summary_fallback") is True:
            detail = f" {summarizer_engine.AI_BACKEND_ERROR[:220]}" if summarizer_engine.AI_BACKEND_ERROR else ""
            st.warning(
                "Hugging Face could not load in this environment. This output uses TF-IDF extractive summarization, not DistilBART generation." + detail,
                title="Extractive fallback mode",
                icon=":material/warning:",
            )

        sum_words = count_words(r["summary"])
        reduced_pct = round(max(0.0, ((stats["words"] - sum_words) / max(1, stats["words"])) * 100.0), 1)

        m_cols = st.columns(3)
        m_cols[0].metric("Original words", f"{stats['words']:,}", border=True, height="stretch")
        m_cols[1].metric("Summary words", f"{sum_words:,}", border=True, height="stretch")
        m_cols[2].metric("Compression", f"{reduced_pct:.0f}% shorter", border=True, height="stretch")

        with st.card(f"{r.get('summary_length', 'Medium')} summary", icon=":material/description:") as out_card:
            st.write(r["summary"])
            with st.container(horizontal=True):
                if st.button(
                    "Save to history",
                    type="primary",
                    icon=":material/bookmark_add:",
                    key="ws_save_sum",
                ):
                    save_summary(
                        user["id"],
                        doc_name,
                        stats["words"],
                        r.get("summary_length", "Medium"),
                        r["summary"],
                        text,
                    )
                    st.success("Saved to your private summary history.", icon=":material/check_circle:")
                st.download_button(
                    "Download TXT",
                    data=r["summary"],
                    file_name=f"{doc_name.rsplit('.', 1)[0]}_summary.txt",
                    mime="text/plain",
                    icon=":material/download:",
                )

# ==================== 2. KEY INSIGHTS ====================
elif tool.endswith("Key insights"):
    with st.card("Extract key insights", icon=":material/lightbulb:", caption="Run one or more extractors on the loaded notes") as ki_card:
        with ki_card.header_extras:
            model_mode_badge(st.session_state.assistant_fallback, "FLAN-T5")

        b1, b2, b3 = st.columns(3)
        if b1.button("Key points", icon=":material/format_list_numbered:", width="stretch", key="ws_btn_kp"):
            try:
                with st.spinner("Extracting key points..."):
                    tok, model = get_assistant_model()
                    st.session_state.assistant_fallback = tok is None or model is None
                    r["keypoints"] = extract_key_points(text, tok, model)
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")
        if b2.button("Simple explanation", icon=":material/school:", width="stretch", key="ws_btn_exp"):
            try:
                with st.spinner("Preparing simple explanation..."):
                    tok, model = get_assistant_model()
                    st.session_state.assistant_fallback = tok is None or model is None
                    r["explanation"] = explain_simply(text, tok, model)
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")
        if b3.button("Topics & keywords", icon=":material/tag:", width="stretch", key="ws_btn_kw"):
            try:
                with st.spinner("Analyzing topics and TF-IDF keywords..."):
                    tok, model = get_assistant_model()
                    st.session_state.assistant_fallback = tok is None or model is None
                    r["topics"], r["keywords"] = extract_topics_and_keywords(text, tok, model)
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")

    if st.session_state.get("assistant_fallback") is True and any(
        r.get(k) for k in ("keypoints", "explanation", "topics", "keywords")
    ):
        st.warning(
            "FLAN-T5 is unavailable here. Insights use transparent extractive/TF-IDF fallbacks; verify against your source notes.",
            title="Extractive fallback mode",
            icon=":material/warning:",
        )

    c_left, c_right = st.columns(2, gap="medium")
    with c_left.card("Key points", icon=":material/format_list_numbered:", caption="Important facts and takeaways"):
        if r.get("keypoints"):
            st.write(r["keypoints"])
        else:
            st.caption("Click **Key points** above to extract numbered takeaways.")
    with c_right.card("Simple explanation", icon=":material/school:", caption="Plain-English overview"):
        if r.get("explanation"):
            st.write(r["explanation"])
        else:
            st.caption("Click **Simple explanation** above for an easy-to-read walkthrough.")

    if r.get("topics") or not stats["top_terms"].empty:
        with st.card("Topics & TF-IDF keyword weights", icon=":material/bar_chart:", caption="Relative term prominence within the loaded notes"):
            if r.get("topics"):
                st.write(r["topics"])
            if r.get("keywords"):
                with st.container(horizontal=True):
                    for kw in r["keywords"][:12]:
                        st.badge(kw, color="blue")
            if not stats["top_terms"].empty:
                terms_df = stats["top_terms"].rename(columns={"term": "Term", "score": "Score"})
                st.echarts_chart(
                    {
                        "tooltip": {"trigger": "axis", "axisPointer": {"type": "shadow"}},
                        "grid": {"left": "3%", "right": "6%", "bottom": "8%", "top": "6%", "containLabel": True},
                        "dataset": {"source": terms_df},
                        "xAxis": {"type": "value", "max": 100},
                        "yAxis": {"type": "category", "inverse": True},
                        "series": [{"type": "bar", "name": "Relative score", "encode": {"x": "Score", "y": "Term"}}],
                    },
                    height=290,
                    alt="Horizontal bar chart of top TF-IDF keyword weights in the notes",
                )

# ==================== 3. ASK NOTES (CHAT) ====================
elif tool.endswith("Ask notes"):
    with st.card("Ask your notes", icon=":material/chat:", caption="Questions are answered strictly using retrieved passages from your loaded document") as qa_card:
        with qa_card.header_extras:
            model_mode_badge(st.session_state.assistant_fallback, "FLAN-T5")
            if st.session_state.qa_history and qa_card.header_extras.button(
                "Clear chat", icon=":material/delete_sweep:", key="ws_clear_qa"
            ):
                st.session_state.qa_history = []
                st.rerun()

        if not st.session_state.qa_history:
            st.caption("Try asking a specific question like: *What are the main concepts defined in these notes?*")

        for msg in st.session_state.qa_history:
            with st.chat_message(msg["role"]):
                st.write(msg["content"])
                if msg.get("mode"):
                    st.caption(msg["mode"])

        prompt = st.chat_input(placeholder="Ask a question about your uploaded notes...", key="ws_qa_input")
        if prompt:
            st.session_state.qa_history.append({"role": "user", "content": prompt})
            with st.chat_message("user"):
                st.write(prompt)
            with st.chat_message("assistant"):
                with st.spinner("Retrieving relevant passages and preparing answer..."):
                    tok, model = get_assistant_model()
                    is_fb = tok is None or model is None
                    st.session_state.assistant_fallback = is_fb
                    answer = ask_question_about_notes(prompt, text, tok, model)
                    r["answer"] = answer
                st.write(answer)
                mode_label = (
                    "Source mode: extractive evidence from your notes (not FLAN-T5 generation)."
                    if is_fb
                    else "Source mode: FLAN-T5 answer grounded in retrieved passages."
                )
                st.caption(mode_label)
            st.session_state.qa_history.append({"role": "assistant", "content": answer, "mode": mode_label})

# ==================== 4. QUIZ & FLASHCARDS ====================
elif tool.endswith("Quiz & flashcards"):
    q_col, f_col = st.columns(2, gap="medium")

    with q_col.card("Multiple-choice quiz", icon=":material/quiz:", caption="Generate and test your recall interactively"):
        with st.container(horizontal=True, vertical_alignment="bottom"):
            mcq_count = st.number_input("Questions", 1, 20, 4, key="ws_mcq_count")
            difficulty = st.segmented_control(
                "Difficulty",
                ["easy", "medium", "hard"],
                default="medium",
                required=True,
                key="ws_mcq_diff",
            )
        if st.button("Generate MCQs", type="primary", icon=":material/psychology:", width="stretch", key="ws_gen_mcq"):
            try:
                with st.spinner("Generating multiple-choice questions..."):
                    tok, model = get_assistant_model()
                    st.session_state.assistant_fallback = tok is None or model is None
                    r["mcqs"] = generate_mcqs(text, tok, model, int(mcq_count), difficulty)
                    st.session_state.mcq_answers = {}
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")

        if r.get("mcqs"):
            if st.session_state.get("assistant_fallback") is True:
                st.caption("Basic extractive MCQ fallback — review distractors against your notes.")
            parsed_qs = parse_mcqs(r["mcqs"])
            if parsed_qs:
                answered = 0
                correct_count = 0
                for idx, item in enumerate(parsed_qs):
                    with st.container(border=True):
                        st.markdown(f"**Q{idx + 1}.** {item['question']}")
                        opts = [f"{k}) {v}" for k, v in item["options"].items()]
                        choice = st.radio(
                            f"Select answer for question {idx + 1}",
                            opts,
                            index=None,
                            label_visibility="collapsed",
                            key=f"ws_mcq_q_{idx}",
                        )
                        if choice:
                            answered += 1
                            picked_letter = choice[0]
                            if picked_letter == item["correct"]:
                                correct_count += 1
                                st.success(f"Correct! {item['explanation']}", icon=":material/check_circle:")
                            else:
                                st.error(
                                    f"Incorrect — answer is {item['correct']}. {item['explanation']}",
                                    icon=":material/cancel:",
                                )
                if answered:
                    st.progress(correct_count / len(parsed_qs), text=f"Score: {correct_count}/{len(parsed_qs)} correct ({answered} answered)")
                with st.expander("View raw MCQ text", icon=":material/code:"):
                    st.text(r["mcqs"])
            else:
                st.write(r["mcqs"])

    with f_col.card("Flashcard deck", icon=":material/style:", caption="Flip cards and track mastered concepts"):
        card_count = st.number_input("Number of flashcards", 1, 20, 4, key="ws_fc_count")
        if st.button("Generate flashcards", type="primary", icon=":material/layers:", width="stretch", key="ws_gen_fc"):
            try:
                with st.spinner("Generating flashcards..."):
                    tok, model = get_assistant_model()
                    st.session_state.assistant_fallback = tok is None or model is None
                    r["flashcards"] = generate_flashcards(text, tok, model, int(card_count))
                    st.session_state.flashcard_index = 0
                    st.session_state.flashcard_revealed = False
                    st.session_state.flashcard_mastered = set()
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")

        if r.get("flashcards"):
            if st.session_state.get("assistant_fallback") is True:
                st.caption("Basic extractive flashcard fallback — review before exam prep.")
            cards = parse_flashcards(r["flashcards"])
            if cards:
                total_cards = len(cards)
                idx = min(max(0, st.session_state.flashcard_index), total_cards - 1)
                mastered = st.session_state.flashcard_mastered
                st.progress(
                    len(mastered) / total_cards,
                    text=f"Card {idx + 1} of {total_cards} · {len(mastered)}/{total_cards} mastered",
                )
                current = cards[idx]
                is_mastered = idx in mastered
                with st.container(border=True):
                    if is_mastered:
                        st.badge("Mastered", icon=":material/check_circle:", color="green")
                    else:
                        st.badge("Needs review", icon=":material/schedule:", color="gray")
                    st.markdown(f"**Front:** {current['front']}")
                    if st.session_state.flashcard_revealed:
                        st.info(current["back"], title="Answer", icon=":material/lightbulb:")
                    else:
                        st.caption("Click **Reveal answer** below when you're ready to check.")

                with st.container(horizontal=True):
                    if st.button("Previous", icon=":material/chevron_left:", disabled=idx == 0, key="ws_fc_prev"):
                        st.session_state.flashcard_index = idx - 1
                        st.session_state.flashcard_revealed = False
                        st.rerun()
                    if st.button(
                        "Hide answer" if st.session_state.flashcard_revealed else "Reveal answer",
                        icon=":material/visibility_off:" if st.session_state.flashcard_revealed else ":material/visibility:",
                        type="primary",
                        key="ws_fc_flip",
                    ):
                        st.session_state.flashcard_revealed = not st.session_state.flashcard_revealed
                        st.rerun()
                    if st.button("Next", icon=":material/chevron_right:", disabled=idx >= total_cards - 1, key="ws_fc_next"):
                        st.session_state.flashcard_index = idx + 1
                        st.session_state.flashcard_revealed = False
                        st.rerun()
                if st.button(
                    "Unmark mastered" if is_mastered else "Mark as mastered",
                    icon=":material/check:",
                    width="stretch",
                    key="ws_fc_master",
                ):
                    if is_mastered:
                        mastered.discard(idx)
                    else:
                        mastered.add(idx)
                    st.session_state.flashcard_mastered = mastered
                    st.rerun()

                with st.expander("View all flashcards", icon=":material/list:"):
                    st.text(r["flashcards"])
            else:
                st.write(r["flashcards"])

# ==================== 5. URDU TRANSLATION ====================
elif tool.endswith("Urdu"):
    with st.card("English to Urdu translation", icon=":material/translate:", caption="Powered by Helsinki-NLP/opus-mt-en-ur (MarianMT)"):
        st.warning(
            "Translation requires downloading the separate MarianMT model and cannot run in TF-IDF fallback mode.",
            title="Model requirement",
            icon=":material/warning:",
        )
        if st.button("Translate notes to Urdu", type="primary", icon=":material/translate:", key="ws_gen_urdu"):
            try:
                with st.spinner("Loading translation model and translating..."):
                    tok, model = get_translation_model()
                    r["urdu"] = translate_english_to_urdu(text, tok, model)
            except Exception as exc:
                st.error(str(exc), icon=":material/error:")
        if r.get("urdu"):
            with st.container(border=True):
                st.write(r["urdu"])

# ==================== 6. EXPORT ====================
elif tool.endswith("Export"):
    all_sections = [
        ("Summary", r.get("summary")),
        ("Key points", r.get("keypoints")),
        ("Simple explanation", r.get("explanation")),
        ("Topics", r.get("topics")),
        ("Keywords", ", ".join(r.get("keywords", []))),
        ("Question answer", r.get("answer")),
        ("MCQs", r.get("mcqs")),
        ("Flashcards", r.get("flashcards")),
        ("Urdu translation", r.get("urdu")),
    ]
    ready_sections = [(k, v) for k, v in all_sections if v]

    with st.card("Export study pack", icon=":material/download:", caption="Bundle every generated section into TXT, PDF, or DOCX"):
        if not ready_sections:
            st.info(
                "Generate at least one study aid (Summary, Key insights, Ask notes, or Quiz & flashcards) before exporting.",
                title="Nothing ready to export yet",
                icon=":material/inventory_2:",
            )
        else:
            pack_title = f"AI Notes Study Pack — {doc_name}"
            st.markdown(f"**{len(ready_sections)} of {len(all_sections)}** sections included:")
            with st.container(horizontal=True):
                for name, _ in ready_sections:
                    st.badge(name, icon=":material/check_circle:", color="green")

            e1, e2, e3 = st.columns(3)
            with e1:
                st.download_button(
                    "Download TXT",
                    data=make_txt(pack_title, ready_sections),
                    file_name="AI_Notes_Study_Pack.txt",
                    mime="text/plain",
                    icon=":material/description:",
                    width="stretch",
                    type="primary",
                )
            with e2:
                try:
                    st.download_button(
                        "Download PDF",
                        data=make_pdf(pack_title, ready_sections),
                        file_name="AI_Notes_Study_Pack.pdf",
                        mime="application/pdf",
                        icon=":material/picture_as_pdf:",
                        width="stretch",
                        type="primary",
                    )
                except Exception as exc:
                    st.error(f"PDF export unavailable: {exc}", icon=":material/error:")
            with e3:
                try:
                    st.download_button(
                        "Download DOCX",
                        data=make_docx(pack_title, ready_sections),
                        file_name="AI_Notes_Study_Pack.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        icon=":material/article:",
                        width="stretch",
                        type="primary",
                    )
                except Exception as exc:
                    st.error(f"DOCX export unavailable: {exc}", icon=":material/error:")

            st.space("small")
            preview_df = pd.DataFrame(
                [
                    {"Section": name, "Words": count_words(str(body)), "Preview": str(body)[:120].replace("\n", " ")}
                    for name, body in ready_sections
                ]
            )
            st.dataframe(
                preview_df,
                hide_index=True,
                alt="Study pack sections included in the export download",
                column_config={
                    "Words": st.column_config.NumberColumn("Words", format="%,d"),
                },
            )
