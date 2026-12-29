# Dataset, Source and Evaluation Documentation

## Dataset strategy and provenance

This project uses pretrained Hugging Face models; it does **not** train a new summarization model. To make the project reproducible without redistributing copyrighted lecture material, the included evaluation file `data/evaluation_samples.csv` contains **five small synthetic examples** authored for software testing. The examples cover short notes, a longer multi-step explanation, definitions, mixed topics, and empty-input validation. They are fictional/educational examples, not records collected from students and not a downloaded public benchmark.

The CSV fields are:

| Field | Type | Meaning |
|---|---|---|
| `sample_id` | string | Unique synthetic example ID |
| `case_type` | string | Test category |
| `topic` | string | Subject represented by the notes |
| `synthetic_source_notes` | text | Input text supplied to the summarizer |
| `reference_summary_draft` | text | Illustrative reference-summary draft for human review; not a model-generated ground truth |

There are five records: four contain sample notes and one is an empty-input validation case. Missing note/summary fields in the validation row are intentional. No personal data is included. Since the examples are created for this project, they have no third-party dataset license; the project author may reuse or modify them. If an external dataset is added later, its dataset card, license, attribution and selected sample count must be recorded before use.

## Optional public research datasets

- **SciTLDR**: https://huggingface.co/datasets/allenai/scitldr — scientific-paper TL;DR pairs. Its summaries are very short and may not represent medium/detailed lecture notes. Inspect the current dataset card and license before downloading or redistributing.
- **arXiv summarization**: https://huggingface.co/datasets/ccdv/arxiv-summarization — article/abstract material for long-document summarization. It is comparatively large; use a documented subset and verify the current dataset card/license.

These public datasets are suggested for future benchmarking, not claimed as already downloaded or used in this project.

## Model and method

- DistilBART CNN (`sshleifer/distilbart-cnn-12-6`) is the primary abstractive summarizer when Transformers and the model files are available.
- FLAN-T5 Base (`google/flan-t5-base`) supports key-point extraction, explanations, question answering, MCQs and flashcards when available.
- TF-IDF and cosine similarity support keyword ranking and retrieval-based question context.
- If a local Windows security policy blocks the Transformers native dependency, the app uses clearly labelled extractive/TF-IDF fallbacks so document handling, summary creation, key points, Q&A and study-resource generation remain usable. These fallback outputs are **not** represented as DistilBART/FLAN-T5 generations. Urdu translation requires MarianMT and is unavailable in fallback mode.

Model references: https://huggingface.co/sshleifer/distilbart-cnn-12-6 ; https://huggingface.co/google/flan-t5-base ; https://huggingface.co/Helsinki-NLP/opus-mt-en-ur . Check each model card and license before external redistribution.

## Test cases

| ID | Input case | Expected check |
|---|---|---|
| T1 | Short note (photosynthesis) | Main idea retained; no unrelated facts |
| T2 | Multi-step note (water cycle) | Key stages remain represented |
| T3 | Definition-heavy note (operating systems) | Terms remain associated with correct definitions |
| T4 | Mixed-topic note (networking/security) | Multiple concepts appear in key information |
| T5 | Empty/malformed/unsupported input | Clear validation error; app remains usable |

## Human evaluation protocol

For each generated summary, compare it with the original notes and the reference-summary draft. Score from 1 (poor) to 5 (strong): factual consistency, coverage, readability and conciseness. Record omissions, unsupported statements, processing time and whether the result came from the Hugging Face model or the local extractive fallback. Calculate mean scores only after a human has actually reviewed the output. Do not claim ROUGE/BLEU/accuracy or completed human-evaluation scores unless they have been measured.

| Test ID | Input words | Factuality (1-5) | Coverage (1-5) | Readability (1-5) | Conciseness (1-5) | Backend / observations |
|---|---:|---:|---:|---:|---:|---|
| T1 | | | | | | |
| T2 | | | | | | |
| T3 | | | | | | |
| T4 | | | | | | |
| T5 | | N/A | N/A | N/A | N/A | Validation/error handling |

## Limitations

Pretrained generative models can omit details, overgeneralize or generate incorrect answers. Extractive fallback outputs select sentences and do not paraphrase; their MCQs/flashcards are simple revision aids rather than high-quality generated assessments. OCR is not enabled by default. Scanned PDFs require separately installed Tesseract and Poppler. Users must verify all outputs against the uploaded source.
