# EduBridge AI Technical Documentation

## Project objective

EduBridge AI helps students study from their own course materials. It combines
local document processing and retrieval with Gemini-generated tutoring, quizzes,
and study plans. Retrieval and grading remain local; requests that generate
language-model output require a configured Google AI Studio API key.

## Architecture

The Streamlit interface in `app.py` calls services in `services/`. The RAG engine
extracts and chunks uploaded files, uses a local Sentence Transformer to create
embeddings, and stores vectors and metadata in ChromaDB. The Gemini client is
shared by the tutor, native function calling, quiz generation, and study-path
generation.

Detailed system, RAG, and tool-calling diagrams are in
[`architecture.md`](architecture.md).

## Selected LLM and client

The application uses Google's Gemini API through the official `google-genai`
Python SDK. `GEMINI_MODEL` configures the model; the current default in
`config.py` is `gemini-3.5-flash-lite`. The client is created lazily and reused by
`GeminiTutor`, avoiding a network call during application startup.

`GeminiTutor` centralizes request handling, missing-key and quota errors, and
structured generation. Gemini cannot directly modify the vector database or run
arbitrary Python through these features.

## Document processing and RAG

1. A student uploads PDF, DOCX, or UTF-8 TXT files in Document Library.
2. `services/document_loader.py` extracts text, cleans whitespace, preserves PDF
   page numbers, and splits text into overlapping chunks.
3. `services/rag_engine.py` hashes the original bytes to detect duplicates and
   replaces prior indexed versions of a same-named document.
4. `services/embeddings.py` loads and caches the configured Sentence Transformer.
   The default is `all-MiniLM-L6-v2`; embeddings are normalized and computed
   locally.
5. ChromaDB persists each vector with document hash, source name, chunk index,
   and optional page number.
6. A question or topic is embedded and compared with stored vectors using cosine
   distance. Results above `RELEVANCE_THRESHOLD` are filtered, and `top_k`
   controls the maximum retrieval count.
7. Tutor requests include the retrieved excerpt text and source labels. Ask
   Documents mode instructs Gemini to answer only from evidence and abstain when
   context is insufficient. The UI displays the matched document and page
   references with the answer.

Quiz and Smart Study Path retrieval additionally filters on the selected document
hash, so passages from other indexed documents cannot ground those outputs.

## Prompt engineering

`services/gemini_client.py` keeps separate instructions for tutor modes and for
tool, quiz, and study-path requests. Tutor prompts include at most the configured
recent history, source-numbered excerpts, and an instruction to treat document
text as untrusted evidence rather than instructions. The model is asked to cite
excerpt numbers and not claim unsupported document facts.

Quiz and study-path generation use JSON response mode with explicit schemas.
Python validators check counts, fields, option counts, answer indices, step order,
and excerpt references before any generated data is shown.

## Gemini function calling

The Tool Calling Demo declares `calculate(expression)` and
`evaluate_quiz(questions, user_answers)` as official Gemini function declarations
using `google-genai`. The function-calling mode is `AUTO`, allowing Gemini to
decide whether a tool is needed.

The client executes requested tools in Python, returns each result to Gemini, and
uses the follow-up model response for the user-facing answer. No more than three
tool execution rounds are allowed. `services/learning_tools.py` validates input
shapes before dispatch:

- The calculator parses a restricted Python expression AST and permits only
  numeric constants, parentheses, unary signs, addition, subtraction,
  multiplication, and division. It does not use `eval`.
- The quiz evaluator compares positional answers deterministically, calculates
  the percentage, returns per-question feedback, and recommends topics associated
  with incorrect answers.

Invalid tool data is returned to Gemini as an explicit tool error; it is not
replaced with a success-shaped value.

## Quiz generation and evaluation

The student selects a document, topic, difficulty, and count. The app retrieves
relevant chunks only from that document and sends them to Gemini with a JSON
schema requiring four options, a zero-based correct-option index, an explanation,
and a topic for every question. `services/quiz_generator.py` rejects invalid
responses before they reach the quiz form.

On submission, the app maps each answer index to its option text and calls the
local Python quiz evaluator. Scoring does not require another Gemini request.
Students see the percentage, correct answers, explanations, and recommended
revision topics.

## Smart Study Path

The student selects an indexed document and enters a topic. The RAG engine
retrieves up to six relevant chunks from that document. Gemini returns between
three and eight ordered concepts, classified as main or related, each with a
short explanation and one or more excerpt numbers. `services/study_path.py`
validates sequence order, concept uniqueness, both concept categories, and
references against the retrieved excerpt count before the numbered cards render.

## Data and privacy

Original uploaded files and Chroma data are stored under the configured upload
and vector database directories (defaults under `data/`). Embeddings and
retrieval run locally. Retrieved text and student prompts are sent to Gemini only
when the student requests a generated response, quiz, study path, or tool call.
API keys belong in the ignored `.env` file and are not needed for local tests.

## Testing

The pytest suite covers extraction, chunking, duplicates, retrieval, safe
calculation, quiz and study-path validators, missing API keys, quota errors, and
mocked Gemini request/function-call workflows. Automated mocked responses prove
request and validation behavior, not live model quality or service availability.
A separate local smoke check exercised the cached real embedding model with PDF
extraction, Chroma persistence, and semantic retrieval. Current results and
limitations are in [`testing_report.md`](testing_report.md).

## Limitations

- Live Gemini calls require an API key, an accessible model, and available quota;
  no live key was available for this evaluation.
- Generated answers, quizzes, and learning paths can still contain model errors.
  Schema and citation validation checks format and grounding references, not
  factual correctness of every claim.
- Scanned/image-only PDFs are not OCR-processed.
- The default retrieval count and similarity threshold may need tuning for a
  particular course corpus.
- Quiz evaluation is exact after trimming and case-folding; it does not judge
  semantic equivalence for free-form answers.
- Local vector data and conversation state are not multi-user access-controlled.
