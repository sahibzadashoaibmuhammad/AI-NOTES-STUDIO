# AI Notes Studio

**A privacy-conscious academic study assistant that transforms lecture notes into summaries, revision material, quizzes, flashcards, and export-ready study packs.**

[![Python](https://img.shields.io/badge/Python-3.10%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.35%2B-FF4B4B?logo=streamlit&logoColor=white)](https://streamlit.io/)
[![SQLite](https://img.shields.io/badge/SQLite-Local%20Storage-003B57?logo=sqlite&logoColor=white)](https://sqlite.org/)
[![PyTorch](https://img.shields.io/badge/PyTorch-Inference-EE4C2C?logo=pytorch&logoColor=white)](https://pytorch.org/)
[![Tests](https://img.shields.io/badge/Tests-10%20Passed-2ea44f?logo=pytest&logoColor=white)](docs/TESTING_CHECKLIST.md)
[![GitHub stars](https://img.shields.io/github/stars/sahibzadashoaibmuhammad/AI-NOTES-STUDIO?style=flat&logo=github)](https://github.com/sahibzadashoaibmuhammad/AI-NOTES-STUDIO/stargazers)
[![GitHub forks](https://img.shields.io/github/forks/sahibzadashoaibmuhammad/AI-NOTES-STUDIO?style=flat&logo=github)](https://github.com/sahibzadashoaibmuhammad/AI-NOTES-STUDIO/network/members)
[![GitHub issues](https://img.shields.io/github/issues/sahibzadashoaibmuhammad/AI-NOTES-STUDIO?style=flat&logo=github)](https://github.com/sahibzadashoaibmuhammad/AI-NOTES-STUDIO/issues)

> Built as an academic prototype for processing text-based PDF, DOCX, TXT, and pasted lecture notes with a modern Streamlit interface.

---

## Overview

**AI Notes Studio** helps students turn source material into structured, useful study resources. It combines pretrained Hugging Face summarization and language models with a clearly labelled TF-IDF extractive fallback, local account management, private summary history, and multiple export formats.

Uploaded documents remain in local application memory. Account information and saved summaries are stored in a local SQLite database on the user's computer.

## Key Features

| Feature | Description |
|---|---|
| Document ingestion | Upload text-based PDF, DOCX, or TXT files, or paste lecture notes directly |
| Summarization | Choose short, medium, or detailed summaries |
| Key insights | Generate key points, topics, simple explanations, and ranked keywords |
| Notes-based Q&A | Ask questions answered by the active source document |
| Active recall | Create multiple-choice questions and interactive flashcards |
| English-to-Urdu | Translate generated or source text with MarianMT when available |
| Private history | Save summaries to a per-user SQLite history |
| Analytics | Review word savings, reading time saved, and recent study activity |
| Study-pack exports | Download results as TXT, PDF, or DOCX |
| Resilient fallback | Continue core study tasks with TF-IDF extraction when neural models cannot load |

## Application Preview

The application includes:

- A welcome and account experience
- A dashboard overview with usage analytics
- A document workspace
- Summary history and saved resources
- A model and evaluation status page

> Screenshots can be added here after running the application locally.

## Technology Stack

| Area | Technology |
|---|---|
| User interface | Streamlit |
| Application language | Python |
| Neural inference | PyTorch and Hugging Face Transformers |
| Primary summarizer | DistilBART CNN |
| Study-resource generation | FLAN-T5 |
| Translation | MarianMT English-to-Urdu |
| Fallback retrieval | scikit-learn TF-IDF and cosine similarity |
| Document extraction | pypdf and python-docx |
| Export | ReportLab and python-docx |
| Authentication | PBKDF2-HMAC-SHA256 |
| Data storage | SQLite |

## Models and Processing Modes

### Hugging Face models

When the required dependencies and model files are available, the application uses:

| Purpose | Model |
|---|---|
| Abstractive summarization | `sshleifer/distilbart-cnn-12-6` |
| Key points, explanation, Q&A, MCQs, and flashcards | `google/flan-t5-base` |
| English-to-Urdu translation | `Helsinki-NLP/opus-mt-en-ur` |

Models are downloaded on first use and require internet access. CPU and CUDA devices are supported where PyTorch can detect them.

### Extractive fallback

Some managed Windows environments block native Python extension modules or Transformers imports. In that situation, AI Notes Studio automatically uses a clearly labelled TF-IDF/extractive fallback instead of presenting extractive output as model-generated text.

Fallback mode supports document handling, summarization, key points, keyword ranking, notes-based retrieval, and basic MCQs and flashcards. MarianMT translation is unavailable in fallback mode. Extractive MCQs and flashcards should be reviewed before exam preparation.

## Project Structure

```text
AI_Notes_Summarizer_Professional/
├── app.py                                  # Streamlit entry point
├── analytics.py                            # Usage and compression calculations
├── auth.py                                 # Account registration and login
├── database.py                             # SQLite initialization and history
├── summarizer.py                           # Models, fallbacks, and generation logic
├── export_utils.py                         # TXT, PDF, and DOCX export helpers
├── ui_helpers.py                           # Shared navigation and session state
├── app_pages/
│   ├── overview.py                         # Dashboard and analytics
│   ├── workspace.py                        # Document, generation, and export tools
│   ├── history.py                          # Private summary history
│   └── evaluation.py                       # Model and evaluation information
├── utils/
│   └── document_reader.py                  # PDF, DOCX, and TXT extraction
├── tests/
│   └── test_core.py                        # Automated core tests
├── data/
│   └── evaluation_samples.csv              # Synthetic evaluation examples
├── docs/
│   ├── DATASET_AND_EVALUATION.md           # Data and evaluation methodology
│   └── TESTING_CHECKLIST.md                # Manual verification plan
├── requirements.txt
├── START_APP.bat
└── README.md
```

## Installation

### Prerequisites

- Windows 10 or Windows 11
- Python 3.10 or newer
- Internet access for initial model downloads
- 8 GB RAM recommended for local model inference

### 1. Clone the repository

```powershell
git clone https://github.com/sahibzadashoaibmuhammad/AI-NOTES-STUDIO.git
cd AI-NOTES-STUDIO
```

### 2. Create a virtual environment

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks the activation script, run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Running the Application

### Recommended on Windows

```powershell
.\START_APP.bat
```

### Manual Streamlit command

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Open the local URL printed by Streamlit, normally:

```text
http://localhost:8501
```

Create a local account, upload or paste lecture notes, and begin generating study resources.

## Supported Input

- Text-based PDF files
- DOCX documents with paragraphs or tables
- UTF-8 text files
- Pasted text
- Synthetic sample notes for testing

The uploader supports files up to 20 MB. Scanned PDFs and image-only documents are not supported by OCR unless separate OCR tooling is added. Verify extracted text before generating study materials.

## Authentication and Data Privacy

- Passwords are stored as salted PBKDF2-HMAC-SHA256 hashes
- Saved summaries are scoped to the authenticated local user
- Account and history records are stored in `data/app.db`
- Uploaded document text is processed locally and is not submitted by the app to a separate upload service
- The included `data/app.db` database is excluded from Git
- Never reuse an important password in this local academic prototype

This is a classroom and portfolio application, not a production authentication or privacy system.

## Testing

Run the automated test suite from the project root:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The automated suite covers:

- TXT, DOCX, and PDF text extraction
- Empty and unsupported input validation
- Extractive fallback summary and study tools
- Model-import failure handling
- Long-document summarization
- Invalid summary-length validation
- TXT, PDF, and DOCX exports
- Password hashing and login
- Per-user summary history isolation

Use [docs/TESTING_CHECKLIST.md](docs/TESTING_CHECKLIST.md) for the manual browser verification process.

## Dataset and Evaluation

The project does not train or fine-tune a new model. Its included evaluation file contains five small synthetic records authored for software testing.

The synthetic dataset is not:

- A benchmark collected from real students
- A third-party public dataset
- Evidence of measured model accuracy
- A source of real or private student information

Future use of public datasets such as SciTLDR or arXiv summarization requires checking the applicable dataset cards and licenses, documenting the selected sample, and reporting human evaluation results honestly. See [docs/DATASET_AND_EVALUATION.md](docs/DATASET_AND_EVALUATION.md).

## Limitations

- Generated summaries can omit details or produce unsupported statements
- Extractive fallback output does not paraphrase source text
- FLAN-T5 or DistilBART results require successful model downloads
- Fall-back MCQs and flashcards are basic revision aids
- Source-grounded Q&A can only answer from the loaded document
- OCR for scanned PDFs is not enabled
- Inference speed depends on CPU, GPU, available memory, and document length
- All AI-generated output should be verified against the original notes

## Troubleshooting

### Virtual environment not found

Run the setup commands in the Installation section or confirm that `.venv\Scripts\python.exe` exists.

### Streamlit does not open

Verify that dependencies are installed in the virtual environment and run:

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py
```

### Model download or loading fails

Check internet access and available disk space. The application may then switch to its labelled extractive fallback.

### PDF text is missing

The PDF may contain images rather than selectable text. AI Notes Studio does not perform OCR by default.

### Native package or Transformers error

Use the supplied virtual environment and approved Python runtime. Do not disable Windows security controls to bypass an application error.

## Contributing

Contributions are welcome for:

- Automated testing
- Accessibility improvements
- Better document parsing
- UI and responsive design
- Evaluation tooling
- Optional OCR support
- Additional export formats

Before submitting a contribution, run the test suite and document how the change was verified.

## Security and Responsible Use

Do not commit passwords, API keys, private source documents, the SQLite database, model caches, or personal student records. Review model licenses and dataset terms before public redistribution. AI-generated study aids are support tools and should not replace the original course material or professional academic guidance.
