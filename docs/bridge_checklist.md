# EduBridge AI Bridge Checklist

Status reflects repository tests and smoke checks recorded in
[`testing_report.md`](testing_report.md). Gemini-facing integration entries are
marked as mock-verified where no real API key was available; this does not assert
live model behavior.

| Concept | Implementation | File | Status |
|---|---|---|---|
| LLM Integration | Gemini API through the official `google-genai` client | `services/gemini_client.py` | Verified with mocked client; live API not tested |
| Prompt Engineering | Mode-specific instructions, bounded history, source-numbered evidence, untrusted document guidance | `services/gemini_client.py` | Verified with mocked request assertions |
| Document Processing | PDF/DOCX/TXT extraction and page metadata | `services/document_loader.py` | Verified by pytest |
| Text Chunking | Cleaned, overlapping text chunks | `services/document_loader.py` | Verified by pytest |
| Embeddings | Normalized local Sentence Transformers vectors | `services/embeddings.py` | Verified by actual local model smoke check |
| Vector Database | Persistent ChromaDB collection and document metadata | `services/rag_engine.py` | Verified by pytest and local smoke check |
| Semantic Search | Cosine retrieval, relevance threshold, optional document filter | `services/rag_engine.py` | Verified by pytest and local smoke check |
| RAG | Retrieved context supplied to Gemini; source references retained | `services/rag_engine.py`, `services/gemini_client.py`, `app.py` | Local retrieval and mocked prompt verified; live generation not tested |
| Tool Calling | Gemini `AUTO` function declarations and bounded manual call loop | `services/gemini_client.py` | Mocked native call/response flow verified; live call not tested |
| Function Execution | Restricted-AST calculator; no unrestricted `eval` | `services/learning_tools.py` | Verified by pytest |
| Quiz Evaluation | Deterministic Python scoring and revision topics | `services/learning_tools.py` | Verified by pytest |
| Quiz Generation | Retrieved-document context and validated JSON questions | `services/gemini_client.py`, `services/quiz_generator.py` | Mocked generation and validation verified; live generation not tested |
| Smart Study Path | Retrieved excerpts, ordered concepts, validated source indices | `services/gemini_client.py`, `services/study_path.py` | Mocked generation and validation verified; live generation not tested |
| User Interface | Dashboard, library, tutor, quiz, study path, tool demo | `app.py` | Streamlit AppTest and local server launch verified |
| Testing | pytest unit and mocked integration suite | `tests/` | 56 tests passed (see report) |

The requested `tools/`, `calculator.py`, and `quiz_evaluator.py` paths are not
duplicated: the existing service layout groups local tool implementations in
`services/learning_tools.py`, which is the implementation used by the app.
