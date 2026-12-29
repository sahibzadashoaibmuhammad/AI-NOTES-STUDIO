"""Document analytics, history aggregations, and study-material parsers."""
from __future__ import annotations

import math
import re
from pathlib import Path
from typing import Any

import pandas as pd

READING_WPM = 200.0
EVAL_CSV_PATH = Path(__file__).parent / "data" / "evaluation_samples.csv"


def count_words(text: str) -> int:
    """Count whitespace-separated words in text."""
    return len((text or "").split())


def estimate_reading_minutes(words: int) -> float:
    """Estimate reading time in minutes at ~200 words/min."""
    return round(words / READING_WPM, 1) if words > 0 else 0.0


def format_reading_time(words: int) -> str:
    """Format an estimated reading time concisely for KPI displays."""
    if words <= 0:
        return "0 sec"
    seconds = int(math.ceil((words / READING_WPM) * 60))
    if seconds < 60:
        return f"{seconds} sec"
    minutes = round(words / READING_WPM, 1)
    if minutes >= 10:
        return f"{int(round(minutes))} min"
    return f"{minutes:g} min"


def compute_document_stats(text: str) -> dict[str, Any]:
    """Compute descriptive text metrics and top TF-IDF terms for a note."""
    clean = (text or "").strip()
    if not clean:
        return {
            "words": 0,
            "characters": 0,
            "sentences": 0,
            "paragraphs": 0,
            "unique_words": 0,
            "lexical_diversity_pct": 0.0,
            "avg_sentence_words": 0.0,
            "read_minutes": 0.0,
            "read_time_label": "0 sec",
            "top_terms": pd.DataFrame({"term": pd.Series(dtype="string"), "score": pd.Series(dtype="float")}),
        }

    words_list = re.findall(r"[A-Za-z0-9']+", clean)
    words = len(clean.split())
    paragraphs = len([p for p in re.split(r"\n\s*\n", clean) if p.strip()])
    sentences_list = [s.strip() for s in re.split(r"(?<=[.!?])\s+", re.sub(r"\s+", " ", clean)) if len(s.split()) >= 2]
    sentence_count = max(1, len(sentences_list))
    unique_words = len({w.lower() for w in words_list})
    lexical_pct = round((unique_words / max(1, len(words_list))) * 100.0, 1)
    avg_sentence_words = round(words / sentence_count, 1)

    top_terms = extract_tfidf_term_scores(clean, top_n=10)

    return {
        "words": words,
        "characters": len(clean),
        "sentences": sentence_count,
        "paragraphs": max(1, paragraphs),
        "unique_words": unique_words,
        "lexical_diversity_pct": lexical_pct,
        "avg_sentence_words": avg_sentence_words,
        "read_minutes": estimate_reading_minutes(words),
        "read_time_label": format_reading_time(words),
        "top_terms": top_terms,
    }


def extract_tfidf_term_scores(text: str, top_n: int = 10) -> pd.DataFrame:
    """Return a DataFrame of top TF-IDF terms and normalized scores."""
    empty = pd.DataFrame({"term": pd.Series(dtype="string"), "score": pd.Series(dtype="float")})
    if not (text or "").strip():
        return empty
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer

        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=80)
        matrix = vectorizer.fit_transform([text])
        terms = vectorizer.get_feature_names_out()
        scores = matrix.toarray()[0]
        pairs = sorted(
            ((str(t), float(s)) for t, s in zip(terms, scores) if s > 0),
            key=lambda item: item[1],
            reverse=True,
        )[:top_n]
        if not pairs:
            return empty
        max_score = pairs[0][1] or 1.0
        return pd.DataFrame(
            {
                "term": [p[0] for p in pairs],
                "score": [round((p[1] / max_score) * 100.0, 1) for p in pairs],
            }
        )
    except Exception:
        return empty


def rows_to_history_df(rows: list[Any]) -> pd.DataFrame:
    """Convert SQLite summary rows into an analytics-ready DataFrame."""
    if not rows:
        return pd.DataFrame(
            {
                "id": pd.Series(dtype="int64"),
                "filename": pd.Series(dtype="string"),
                "summary_length": pd.Series(dtype="string"),
                "source_words": pd.Series(dtype="int64"),
                "summary_words": pd.Series(dtype="int64"),
                "compression_pct": pd.Series(dtype="float"),
                "words_saved": pd.Series(dtype="int64"),
                "minutes_saved": pd.Series(dtype="float"),
                "created_at": pd.Series(dtype="datetime64[ns]"),
                "date": pd.Series(dtype="string"),
                "summary": pd.Series(dtype="string"),
                "source_text": pd.Series(dtype="string"),
            }
        )

    records = []
    for row in rows:
        source_words = int(row["word_count"] or 0)
        summary_text = str(row["summary"] or "")
        summary_words = count_words(summary_text)
        words_saved = max(0, source_words - summary_words)
        compression_pct = (
            round(min(100.0, max(0.0, (words_saved / source_words) * 100.0)), 1)
            if source_words > 0
            else 0.0
        )
        created_raw = row["created_at"]
        created_dt = pd.to_datetime(created_raw, errors="coerce")
        date_str = created_dt.strftime("%Y-%m-%d") if pd.notna(created_dt) else "Unknown"
        records.append(
            {
                "id": int(row["id"]),
                "filename": str(row["filename"]),
                "summary_length": str(row["summary_length"]).capitalize(),
                "source_words": source_words,
                "summary_words": summary_words,
                "compression_pct": compression_pct,
                "words_saved": words_saved,
                "minutes_saved": estimate_reading_minutes(words_saved),
                "created_at": created_dt,
                "date": date_str,
                "summary": summary_text,
                "source_text": str(row["source_text"] or ""),
            }
        )
    return pd.DataFrame(records)


def build_length_breakdown(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate saved summary counts by summary length category."""
    order = ["Short", "Medium", "Detailed"]
    if df.empty:
        return pd.DataFrame({"length": order, "count": [0, 0, 0]})
    counts = df["summary_length"].value_counts().to_dict()
    extras = [k for k in counts if k not in order]
    labels = order + extras
    return pd.DataFrame({"length": labels, "count": [int(counts.get(lbl, 0)) for lbl in labels]})


def build_daily_activity(df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate daily saved summaries and source vs summary word counts."""
    if df.empty:
        return pd.DataFrame(
            {
                "date": pd.Series(dtype="string"),
                "summaries": pd.Series(dtype="int64"),
                "source_words": pd.Series(dtype="int64"),
                "summary_words": pd.Series(dtype="int64"),
            }
        )
    grouped = (
        df.groupby("date", as_index=False)
        .agg(
            summaries=("id", "count"),
            source_words=("source_words", "sum"),
            summary_words=("summary_words", "sum"),
        )
        .sort_values("date")
        .reset_index(drop=True)
    )
    return grouped


def load_eval_samples_df() -> pd.DataFrame:
    """Read the synthetic evaluation samples CSV if available."""
    if not EVAL_CSV_PATH.exists():
        return pd.DataFrame(
            columns=["sample_id", "case_type", "topic", "synthetic_source_notes", "reference_summary_draft"]
        )
    df = pd.read_csv(EVAL_CSV_PATH).fillna("")
    return df


def parse_mcqs(raw_text: str) -> list[dict[str, Any]]:
    """Parse formatted MCQ blocks into interactive quiz dictionaries."""
    if not (raw_text or "").strip():
        return []
    blocks = re.split(r"\n\s*\n+", raw_text.strip())
    questions: list[dict[str, Any]] = []
    for block in blocks:
        lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
        if len(lines) < 5:
            continue
        q_match = re.match(r"^Q\d+[\.\):]\s*(.+)$", lines[0], flags=re.IGNORECASE)
        if not q_match:
            continue
        options: dict[str, str] = {}
        correct = ""
        explanation = ""
        for line in lines[1:]:
            opt_match = re.match(r"^([A-D])[\)\.:]\s*(.+)$", line)
            ans_match = re.match(r"^Correct\s+answer\s*:\s*([A-D])", line, flags=re.IGNORECASE)
            exp_match = re.match(r"^Explanation\s*:\s*(.+)$", line, flags=re.IGNORECASE)
            if opt_match:
                options[opt_match.group(1).upper()] = opt_match.group(2).strip()
            elif ans_match:
                correct = ans_match.group(1).upper()
            elif exp_match:
                explanation = exp_match.group(1).strip()
        if len(options) >= 2 and correct in options:
            questions.append(
                {
                    "question": q_match.group(1).strip(),
                    "options": options,
                    "correct": correct,
                    "explanation": explanation,
                }
            )
    return questions


def parse_flashcards(raw_text: str) -> list[dict[str, str]]:
    """Parse formatted flashcard blocks into interactive front/back dicts."""
    if not (raw_text or "").strip():
        return []
    cards: list[dict[str, str]] = []
    blocks = re.split(r"\n\s*\n+", raw_text.strip())
    for block in blocks:
        front_match = re.search(r"Front\s*:\s*(.+?)(?=\n?\s*Back\s*:)", block, flags=re.IGNORECASE | re.DOTALL)
        back_match = re.search(r"Back\s*:\s*(.+)$", block, flags=re.IGNORECASE | re.DOTALL)
        if front_match and back_match:
            front = re.sub(r"\s+", " ", front_match.group(1)).strip()
            back = re.sub(r"\s+", " ", back_match.group(1)).strip()
            if front and back:
                cards.append({"front": front, "back": back})
    return cards
