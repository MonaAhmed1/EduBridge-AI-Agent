# EduBridge AI Testing Report

## Environment and summary

- Python: project virtual environment, Python 3.12.
- Test command: `python -m pytest -q`
- Result at evaluation: **56 passed**.
- API key: `GOOGLE_API_KEY` was not configured.
- Gemini requests in unit tests: mocked; no paid or remote inference calls were made.
- Local embedding smoke check: the cached `all-MiniLM-L6-v2` model was used with a
  generated PDF, ChromaDB persistence, and semantic retrieval; the check passed.
- Streamlit UI: AppTest rendered the dashboard and all five feature sections
  without exceptions and without an API key. A separate AppTest seeded a sample
  answer/reference and confirmed the tutor displayed the source and page. A local
  Streamlit server returned HTTP 200 and the browser rendered the dashboard.

## Automated cases and results

| Area | Test coverage | Result |
|---|---|---|
| Document extraction | UTF-8 TXT cleanup, PDF page numbers, DOCX paragraphs/tables | Passed |
| Chunking | Page metadata and overlapping chunk boundaries | Passed |
| Unsupported files | Unsupported extension rejected with an actionable error | Passed |
| PDF-to-RAG workflow | Create PDF, extract text, chunk, index, persist vector, retrieve relevant chunk and page | Passed |
| Duplicate and lifecycle | Duplicate content, re-index, delete, document listing | Passed |
| Semantic retrieval | Relevant results returned, unrelated results filtered, selected-document filter enforced | Passed |
| Calculator | Arithmetic, parentheses, decimals, invalid syntax, division by zero, disallowed code/operators | Passed |
| Quiz evaluator | Deterministic count, percentage, per-answer feedback, weak topics; invalid data rejected | Passed |
| Quiz generation validation | Four options, valid answer index, count and required fields | Passed |
| Gemini quiz integration | Mocked structured JSON request includes retrieved source context; response validated | Passed |
| Gemini tool integration | Mocked native function call, Python execution, function result and final response; round limit | Passed |
| Study path validation | Main/related concepts, contiguous order, unique concepts and valid references | Passed |
| Gemini study path integration | Mocked structured response includes retrieved document context and citations | Passed |
| API key and quota handling | Missing-key errors, missing-context validation, simulated quota exhaustion | Passed |
| UI navigation | Dashboard, Document Library, AI Tutor, Quiz Generator, Smart Study Path, Tool Calling Demo render | Passed |

Test modules: `test_config.py`, `test_document_loader.py`, `test_gemini_client.py`,
`test_learning_tools.py`, `test_quiz_generator.py`, `test_rag_engine.py`, and
`test_study_path.py`.

The deterministic embedder in the automated Chroma tests avoids model downloads.
The separate local smoke check used the actual cached Sentence Transformer model.

## Requested workflow verification

| Workflow | Evidence | Status |
|---|---|---|
| Upload/index PDF and extract text | Generated PDF indexed through `RAGEngine.index_document`; document loader tests | Verified locally |
| Generate embedding and store vector | Actual local model smoke check and Chroma persistence assertions | Verified locally |
| Ask question and retrieve relevant chunks | Actual local semantic retrieval smoke check; targeted pytest coverage | Verified locally |
| Generate AI answer and display references | Mocked Gemini response verifies source context; AppTest confirms the tutor displays a seeded answer and PDF page reference | Mock/UI verified; live generation not run |
| Call calculator through Gemini | Mocked SDK-native function-call loop verifies tool declaration, dispatch, result handoff, and final response | Mock-verified; live generation not run |
| Generate a quiz | Mocked Gemini structured response and validator; UI renders quiz entry state | Mock-verified; live generation not run |
| Evaluate quiz answers | Actual local deterministic Python evaluator tests | Verified locally |
| Generate a Smart Study Path | Mocked Gemini structured response and citation/order validator; UI renders navigation state | Mock-verified; live generation not run |

## Edge cases checked

- Empty uploaded bytes and empty extracted documents are rejected by document
  extraction/indexing guards.
- Duplicate document bytes are detected by SHA-256 and do not create another
  indexed copy.
- Unsupported file extensions are rejected.
- Missing API keys fail explicitly; local extraction, retrieval, and grading still
  work.
- Invalid calculator expressions, unsupported AST nodes, and division by zero are
  rejected without executing arbitrary Python.
- Invalid quiz arguments, answer counts, generated question shapes, and study-path
  references are rejected before display or grading.
- A simulated `429 RESOURCE_EXHAUSTED` response maps to an actionable quota error.
- Empty retrieved context blocks quiz and study-path generation before an API call.

## Not tested / limitations

- No live Gemini answer, native function call, quiz generation, or study-path
  generation was executed because no API key was configured. The mocked tests
  verify the SDK request shape and Python handoff, not model decisions, output
  quality, model availability, or live quota behavior.
- Quota exhaustion was simulated in a unit test; no actual quota was consumed.
- Streamlit UI navigation and page rendering were tested, but browser automation
  did not submit a real uploaded document through the file-picker widget or
  complete a live Gemini-backed quiz.
