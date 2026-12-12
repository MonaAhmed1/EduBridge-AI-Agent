
# EduBridge AI

EduBridge AI is a local-first study assistant for course documents. It extracts
and indexes PDF, DOCX, and UTF-8 TXT files locally, retrieves relevant passages,
and uses Google's Gemini API for document-grounded tutoring and study materials.

## Screenshots

The app's dashboard and navigation are shown below. The library and generated
content depend on the documents and Gemini configuration on the running machine.

![EduBridge AI dashboard](docs/screenshots/dashboard.png)

## Features

- Index, re-index, and remove PDF, DOCX, and TXT course materials.
- Extract text and page metadata, split into overlapping chunks, and persist
  normalized local embeddings in ChromaDB.
- Retrieve relevant excerpts and show document/page references in the tutor.
- Use Gemini for explanations, summaries, comparisons, examples, and document Q&A.
- Demonstrate Gemini-native function calling for a safe calculator and local quiz
  evaluator.
- Generate structured multiple-choice quizzes from a selected document, then grade
  student answers locally and show explanations and revision topics.
- Build a Smart Study Path with ordered main and related concepts, explanations,
  and references to retrieved document passages.
- Continue local indexing and retrieval without a Gemini API key.

## Technologies

- Python 3.11+
- Streamlit
- Google Gemini API via the official `google-genai` SDK
- Sentence Transformers (`all-MiniLM-L6-v2`)
- ChromaDB
- PyMuPDF and `python-docx`
- python-dotenv and pytest

## Installation

From the project directory:

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Python 3.12 is also supported by the project.

## Configuration

Copy the example configuration and add your Google AI Studio key:

```powershell
Copy-Item .env.example .env
```

Set `GOOGLE_API_KEY` in `.env` to enable Gemini-generated answers, quizzes, study
paths, and function calling. Never put a real key in source control. `.env` is
ignored by `.gitignore`; `.env.example` contains an empty key value.

Optional settings are listed in `.env.example`, including `GEMINI_MODEL`,
`EMBEDDING_MODEL`, chunk settings, retrieval limits, output tokens, and local data
directories. The default Gemini model name is `gemini-3.5-flash-lite`. Model access
and quotas depend on the Google AI Studio project; the app does not make a startup
connection request.

## Execution

```powershell
streamlit run app.py
```

Use the sidebar to open Dashboard, Document Library, AI Tutor, Quiz Generator,
Smart Study Path, or Tool Calling Demo. Upload and index a document before using
document-grounded quiz or study-path generation.

## Testing

```powershell
python -m pytest -q
```

Automated tests use deterministic test embeddings and mocked Gemini responses; they
do not make paid API calls and do not require a Gemini key. A separate local smoke
check has also exercised the cached Sentence Transformers model with PDF extraction,
Chroma storage, and semantic retrieval. See
[the testing report](docs/testing_report.md) for evidence and untested live API
workflows.

## Troubleshooting

- **AI features are unavailable:** confirm `GOOGLE_API_KEY` is set in `.env`, then
  restart Streamlit. Local indexing and retrieval do not need this key.
- **Quota or rate-limit error:** wait before retrying and check the active AI Studio
  model quota. The app does not automatically retry paid requests.
- **No relevant passages:** check the selected document and topic, then try a more
  specific query or re-index the file.
- **Empty or unreadable upload:** confirm that the file is a supported PDF, DOCX,
  or UTF-8 TXT file and contains extractable text. Scanned PDFs need OCR, which is
  not currently included.
- **Embedding model download/load issue:** confirm local disk space and network
  access for the first model download; subsequent runs use the local model cache.
- **Persistent index issue:** stop the app before changing `VECTOR_DB_DIR` or
  removing local vector data.

## Further documentation

- [Technical documentation](docs/technical_documentation.md)
- [Architecture diagrams](docs/architecture.md)
- [Testing report](docs/testing_report.md)
- [Bridge checklist](docs/bridge_checklist.md)
=======
# EduBridge-AI-Agent
>>>>>>> ae1679929090e422adb6e6df9599c318899f8adb
