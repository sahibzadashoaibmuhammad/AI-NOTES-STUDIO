"""Summarization and study helpers with a safe extractive fallback.

The Hugging Face path is used when Transformers and model files are available.
If Windows policy blocks a native dependency (for example regex), the app still
runs using transparent TF-IDF extractive methods instead of crashing at import.
"""
from __future__ import annotations
import re

try:
    import torch
    DEVICE = torch.device("cuda" if torch.cuda.is_available() else "cpu")
except Exception:  # pragma: no cover - unusual CPU-only Python environments
    torch = None
    DEVICE = "cpu"

SUMMARY_MODEL_NAME = "sshleifer/distilbart-cnn-12-6"
ASSISTANT_MODEL_NAME = "google/flan-t5-base"
TRANSLATION_MODEL_NAME = "Helsinki-NLP/opus-mt-en-ur"
AI_BACKEND_ERROR = ""


def _load_model(model_name):
    """Load a Hugging Face model lazily; return (None, None) if unavailable."""
    global AI_BACKEND_ERROR
    try:
        from transformers import AutoTokenizer, AutoModelForSeq2SeqLM
        tokenizer = AutoTokenizer.from_pretrained(model_name)
        model = AutoModelForSeq2SeqLM.from_pretrained(model_name).to(DEVICE)
        model.eval()
        AI_BACKEND_ERROR = ""
        return tokenizer, model
    except Exception as exc:
        AI_BACKEND_ERROR = f"Hugging Face model unavailable: {type(exc).__name__}: {exc}"
        return None, None


def load_summary_model():
    return _load_model(SUMMARY_MODEL_NAME)


def load_assistant_model():
    return _load_model(ASSISTANT_MODEL_NAME)


def load_translation_model():
    return _load_model(TRANSLATION_MODEL_NAME)


def _sentences(text: str) -> list[str]:
    text = re.sub(r"\s+", " ", (text or "")).strip()
    if not text:
        return []
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z0-9(\"'])", text)
    return [p.strip() for p in parts if len(p.split()) >= 4]


def _rank_sentences(text: str, limit: int = 8) -> list[str]:
    sentences = _sentences(text)
    if not sentences:
        return []
    if len(sentences) <= limit:
        return sentences
    try:
        from sklearn.feature_extraction.text import TfidfVectorizer
        from sklearn.metrics.pairwise import cosine_similarity
        matrix = TfidfVectorizer(stop_words="english", ngram_range=(1, 2)).fit_transform(sentences)
        centrality = cosine_similarity(matrix, matrix).mean(axis=1)
        # Small position bonus helps preserve introductory context without dominating.
        scores = [float(s) + (0.08 if i == 0 else 0.02 if i == len(sentences)-1 else 0)
                  for i, s in enumerate(centrality)]
        chosen = sorted(sorted(range(len(sentences)), key=lambda i: scores[i], reverse=True)[:limit])
        return [sentences[i] for i in chosen]
    except Exception:
        return sentences[:limit]


def _extractive_summary(text: str, length: str) -> str:
    limits = {"Short": 3, "Medium": 5, "Detailed": 8,
              "short": 3, "medium": 5, "detailed": 8}
    if length not in limits:
        raise ValueError("Choose Short, Medium, or Detailed.")
    selected = _rank_sentences(text, limits[length])
    if not selected:
        raise ValueError("No readable sentences were found in the document.")
    return " ".join(selected)


def split_into_chunks(text, tokenizer=None, chunk_size=700):
    if tokenizer is not None:
        ids = tokenizer.encode(text, add_special_tokens=False)
        chunks = []
        for start in range(0, len(ids), chunk_size):
            part = tokenizer.decode(ids[start:start + chunk_size], skip_special_tokens=True,
                                    clean_up_tokenization_spaces=True)
            if part.strip():
                chunks.append(part)
        return chunks
    words = (text or "").split()
    return [" ".join(words[i:i + chunk_size]) for i in range(0, len(words), chunk_size)]


def generate_summary(text, length, tokenizer=None, model=None):
    if not (text or "").strip():
        raise ValueError("No text is available to summarize.")
    if tokenizer is None or model is None or torch is None:
        return _extractive_summary(text, length)
    limits = {"Short": 60, "Medium": 110, "Detailed": 160,
              "short": 60, "medium": 110, "detailed": 160}
    if length not in limits:
        raise ValueError("Choose Short, Medium, or Detailed.")
    chunks = split_into_chunks(text, tokenizer, 850)
    outputs = []
    for chunk in chunks:
        inputs = tokenizer(chunk, return_tensors="pt", truncation=True, max_length=1024).to(DEVICE)
        with torch.inference_mode():
            generated = model.generate(**inputs, max_new_tokens=limits[length], num_beams=4,
                                       no_repeat_ngram_size=3, length_penalty=2.0, early_stopping=True)
        outputs.append(tokenizer.decode(generated[0], skip_special_tokens=True))
    return "\n\n".join(x for x in outputs if x.strip())


def flan_generate(prompt, tokenizer=None, model=None, max_new_tokens=180, input_limit=512):
    if tokenizer is None or model is None or torch is None:
        return ""
    inputs = tokenizer(prompt, return_tensors="pt", truncation=True, max_length=input_limit).to(DEVICE)
    with torch.inference_mode():
        output = model.generate(**inputs, max_new_tokens=max_new_tokens, num_beams=4,
                                no_repeat_ngram_size=3)
    return tokenizer.decode(output[0], skip_special_tokens=True).strip()


def extract_key_points(text, tokenizer=None, model=None):
    if tokenizer is not None and model is not None:
        chunks = split_into_chunks(text, tokenizer, 350)
        results = []
        for chunk in chunks:
            prompt = ("Extract important facts, concepts, definitions and examples. Use concise numbered points. "
                      "Use only the notes.\n\nNOTES:\n" + chunk + "\n\nKEY POINTS:")
            answer = flan_generate(prompt, tokenizer, model, 150)
            if answer:
                results.append(answer)
        if results:
            return "\n".join(results)
    points = _rank_sentences(text, 8)
    return "\n".join(f"{i}. {sentence}" for i, sentence in enumerate(points, 1)) or "No key points could be extracted."


def explain_simply(text, tokenizer=None, model=None, topic="the main concepts"):
    if tokenizer is not None and model is not None:
        chunk = " ".join(split_into_chunks(text, tokenizer, 350)[:2])
        prompt = (f"Explain {topic} from these notes in very simple English. Explain difficult terms. "
                  f"Use only the notes and do not invent facts.\n\nNOTES:\n{chunk}\n\nEXPLANATION:")
        answer = flan_generate(prompt, tokenizer, model, 170)
        if answer:
            return answer
    points = _rank_sentences(text, 5)
    return "In simple words, these notes explain:\n" + "\n".join(f"- {p}" for p in points)


def extract_topics_and_keywords(text, tokenizer=None, model=None, max_topics=10, max_keywords=15):
    from sklearn.feature_extraction.text import TfidfVectorizer
    topic_text = ""
    if tokenizer is not None and model is not None:
        chunks = split_into_chunks(text, tokenizer, 350)
        topic_text = "\n".join(flan_generate(
            f"Identify up to {max_topics} topics present in these notes.\n\nNOTES:\n{c}\n\nTOPICS:",
            tokenizer, model, 130) for c in chunks[:3])
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), max_features=100)
        matrix = vectorizer.fit_transform([text])
        terms = vectorizer.get_feature_names_out()
        scores = matrix.toarray()[0]
        keywords = [term for term, score in sorted(zip(terms, scores), key=lambda x: x[1], reverse=True)[:max_keywords] if score > 0]
    except ValueError:
        keywords = []
    if not topic_text.strip():
        topic_text = "Main topics inferred from keywords: " + (", ".join(keywords[:8]) or "Not enough text")
    return topic_text, keywords


def retrieve_relevant_passages(question, text, top_k=4):
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    words = (text or "").split()
    passages = [" ".join(words[i:i+180]) for i in range(0, len(words), 180)]
    if not passages:
        return []
    try:
        vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2))
        matrix = vectorizer.fit_transform(passages + [question])
        similarities = cosine_similarity(matrix[-1], matrix[:-1]).flatten()
    except ValueError:
        return []
    best = similarities.argsort()[::-1][:top_k]
    return [passages[i] for i in best if similarities[i] > 0]


def ask_question_about_notes(question, text, tokenizer=None, model=None):
    if not question.strip():
        return "Please enter a question."
    relevant = retrieve_relevant_passages(question, text)
    if not relevant:
        return "The uploaded notes do not provide enough information to answer this question."
    context = "\n\n".join(relevant)
    if tokenizer is not None and model is not None:
        prompt = ("Answer using ONLY this context. If not stated, say the notes do not provide enough information. "
                  "Be concise.\n\nCONTEXT:\n" + context + "\n\nQUESTION: " + question + "\n\nANSWER:")
        answer = flan_generate(prompt, tokenizer, model, 200)
        if answer:
            return answer
    # Extractive fallback: return the most relevant source sentences, not a guessed answer.
    q_terms = set(re.findall(r"[a-zA-Z]{3,}", question.lower()))
    sentences = _sentences(context)
    ranked = sorted(sentences, key=lambda s: len(q_terms & set(re.findall(r"[a-zA-Z]{3,}", s.lower()))), reverse=True)
    return "Relevant information from your notes:\n" + " ".join(ranked[:3])


def generate_mcqs(text, tokenizer=None, model=None, number_of_questions=10, difficulty="medium"):
    count = max(1, min(int(number_of_questions), 20))
    if tokenizer is not None and model is not None:
        chunks = split_into_chunks(text, tokenizer, 380)
        context = "\n\n".join(chunks[:3])
        prompt = (f"Create exactly {count} {difficulty}-difficulty multiple-choice questions from ONLY these notes. "
                  "Each question has four options A-D, one correct answer and a brief explanation. "
                  "Format: Q1: ...\nA) ...\nB) ...\nC) ...\nD) ...\nCorrect answer: B\nExplanation: ...\n\nNOTES:\n" + context)
        answer = flan_generate(prompt, tokenizer, model, min(1200, 110*count), 512)
        if answer:
            return answer
    sentences = _rank_sentences(text, count)
    if not sentences:
        return "No readable statements were found to create questions."
    return "\n\n".join(f"Q{i}. Which statement is supported by the notes?\nA) {s}\nB) The notes state the opposite.\nC) The notes do not discuss this topic.\nD) None of the above.\nCorrect answer: A\nExplanation: Option A repeats information from the source notes."
                         for i, s in enumerate(sentences[:count], 1))


def generate_flashcards(text, tokenizer=None, model=None, number_of_cards=10):
    count = max(1, min(int(number_of_cards), 20))
    if tokenizer is not None and model is not None:
        chunks = split_into_chunks(text, tokenizer, 380)
        prompt = (f"Create exactly {count} flashcards using ONLY these notes. Format each as Front: ... Back: ...\n\n" + "\n\n".join(chunks[:3]))
        answer = flan_generate(prompt, tokenizer, model, min(900, 65*count), 512)
        if answer:
            return answer
    sentences = _rank_sentences(text, count)
    return "\n\n".join(f"Card {i}\nFront: What is the key point?\nBack: {s}"
                         for i, s in enumerate(sentences[:count], 1)) or "No flashcards could be created."


def translate_english_to_urdu(text, tokenizer=None, model=None):
    if tokenizer is None or model is None or torch is None:
        raise RuntimeError("Urdu translation requires the Hugging Face MarianMT model. The local fallback does not translate languages. Use the Colab notebook for this feature or install an approved Transformers environment.")
    translated = []
    for chunk in split_into_chunks(text, tokenizer, 350):
        inputs = tokenizer(chunk, return_tensors="pt", truncation=True, max_length=512).to(DEVICE)
        with torch.inference_mode():
            output = model.generate(**inputs, max_new_tokens=450, num_beams=4)
        translated.append(tokenizer.decode(output[0], skip_special_tokens=True))
    return "\n\n".join(translated)
