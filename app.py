"""EduBridge AI Streamlit application."""

from typing import Any

import streamlit as st

from config import Settings
from services.gemini_client import (
    GeminiServiceError,
    GeminiTutor,
    MissingAPIKeyError,
)
from services.learning_tools import evaluate_quiz
from services.quiz_generator import DIFFICULTIES, MAX_QUIZ_QUESTIONS
from services.rag_engine import RAGEngine, RetrievedChunk

st.set_page_config(
    page_title="EduBridge AI",
    page_icon="📚",
    layout="wide",
    initial_sidebar_state="expanded",
)


@st.cache_resource
def get_engine(settings: Settings) -> RAGEngine:
    return RAGEngine(
        persist_directory=settings.vector_db_dir,
        embedding_model_name=settings.embedding_model,
        chunk_size=settings.chunk_size,
        chunk_overlap=settings.chunk_overlap,
        top_k=settings.retrieval_top_k,
        relevance_threshold=settings.relevance_threshold,
        uploads_directory=settings.uploads_dir,
    )


@st.cache_resource
def get_tutor(settings: Settings) -> GeminiTutor:
    return GeminiTutor(
        api_key=settings.google_api_key,
        model_name=settings.gemini_model,
        max_output_tokens=settings.max_output_tokens,
    )


def apply_styles() -> None:
    st.markdown(
        """
        <style>
        .stApp { background: #f5f7fb; }
        [data-testid="stSidebar"] { background: #102a43; }
        [data-testid="stSidebar"] * { color: #f3f7fb; }
        .hero { padding: 1.5rem 1.7rem; border-radius: 18px; color: white;
                background: linear-gradient(120deg, #123b62, #287c91); margin-bottom: 1.2rem;
                box-shadow: 0 8px 24px rgba(16, 42, 67, .12); }
        .hero h1 { margin: 0 0 .35rem 0; font-size: 2rem; }
        .hero p { margin: 0; opacity: .9; }
        [data-testid="stMetric"] { background: white; border: 1px solid #e6ebf2;
                border-radius: 12px; padding: .8rem 1rem; }
        [data-testid="stChatMessage"] { background: white; border: 1px solid #e6ebf2;
                border-radius: 14px; padding: .8rem 1rem; }
        [data-testid="stSidebar"] [data-testid="stRadio"] label { padding: .35rem .15rem; }
        .feature-card { background: white; border: 1px solid #e6ebf2; border-radius: 14px;
                padding: 1rem 1.15rem; min-height: 118px; }
        .muted { color: #607387; font-size: .92rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(title: str, subtitle: str) -> None:
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


def render_references(chunks: list[RetrievedChunk]) -> None:
    if not chunks:
        return
    st.markdown("**References**")
    for index, chunk in enumerate(chunks, start=1):
        location = f", page {chunk.page_number}" if chunk.page_number else ""
        st.markdown(f"{index}. `{chunk.source}{location}`")


def render_dashboard(settings: Settings, engine: RAGEngine, tutor: GeminiTutor) -> None:
    render_header(
        "Learn with clarity.",
        "Your personal, document-grounded AI learning assistant.",
    )
    documents = engine.list_documents()
    chunks = sum(item["chunks"] for item in documents)
    metric_row_one = st.columns(2)
    metric_row_one[0].metric("Documents", len(documents))
    metric_row_one[1].metric("Indexed chunks", chunks)
    metric_row_two = st.columns(2)
    metric_row_two[0].metric("Embeddings", "Local")
    metric_row_two[1].metric(
        "Gemini",
        "Ready" if tutor.is_configured else "Key needed",
    )
    st.caption(
        f"Embedding model: `{settings.embedding_model}` · "
        f"Gemini model: `{settings.gemini_model}`"
    )

    if tutor.is_configured:
        st.success(
            f"Gemini is configured for **{settings.gemini_model}**. "
            "Connection is checked only when you request a response."
        )
    else:
        st.info(
            "Documents can be uploaded, indexed, and searched locally. "
            "Add `GOOGLE_API_KEY` to `.env` to enable AI-generated tutor responses."
        )

    st.subheader("Your learning workspace")
    cards = st.columns(2)
    features = [
        ("Build a library", "Upload PDF, DOCX, and TXT materials for local indexing."),
        ("Ask the tutor", "Get explanations grounded in retrieved document passages."),
        ("Make a study path", "Review concepts in a suggested, source-referenced order."),
        ("Practice and check", "Generate document-based quizzes and review weak topics."),
    ]
    for index, (heading, description) in enumerate(features):
        cards[index % len(cards)].markdown(
            f'<div class="feature-card"><strong>{heading}</strong>'
            f'<p class="muted">{description}</p></div>',
            unsafe_allow_html=True,
        )

    if documents:
        st.subheader("Your library")
        for item in documents[:5]:
            st.markdown(f"- **{item['source']}** · {item['chunks']} indexed chunks")
        if len(documents) > 5:
            st.caption(f"Showing 5 of {len(documents)} indexed documents.")
    else:
        st.info("Your library is empty. Open Document Library to index your first file.")


def render_document_library(engine: RAGEngine) -> None:
    render_header(
        "Document Library",
        "Add course materials and keep them searchable on this device.",
    )
    st.caption(
        "Text extraction, chunking, and semantic indexing run locally. "
        "Supported formats: PDF, DOCX, and UTF-8 TXT."
    )
    uploads = st.file_uploader(
        "Choose documents",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
        help=(
            "Text is extracted locally. Original files and vector data remain in "
            "the configured project data folders."
        ),
    )
    reindex = st.checkbox("Re-index uploaded files, replacing the stored version")
    if st.button("Index selected documents", type="primary", disabled=not uploads):
        for upload in uploads or []:
            try:
                with st.spinner(f"Processing {upload.name}..."):
                    result = engine.index_document(
                        upload.name,
                        upload.getvalue(),
                        reindex=reindex,
                    )
                if result["status"] == "duplicate":
                    st.info(f"{result['source']} is already indexed; skipped duplicate content.")
                else:
                    st.success(
                        f"Indexed {result['source']} into {result['chunks']} chunks."
                    )
            except (ValueError, RuntimeError, OSError) as exc:
                st.error(f"Could not index {upload.name}: {exc}")
            except Exception as exc:
                st.error(f"Unexpected indexing error for {upload.name}: {exc}")

    st.subheader("Your documents")
    documents = engine.list_documents()
    if not documents:
        st.caption("No documents indexed yet.")
        return

    for item in documents:
        with st.container(border=True):
            file_col, chunk_col, action_col = st.columns([6, 2, 2])
            file_col.markdown(f"**{item['source']}**")
            chunk_col.caption(f"{item['chunks']} chunks")
            if action_col.button("Re-index", key=f"reindex-{item['document_hash']}"):
                try:
                    with st.spinner(f"Re-indexing {item['source']}..."):
                        result = engine.reindex_document(item["document_hash"])
                    st.success(f"Re-indexed {result['source']}.")
                    st.rerun()
                except (OSError, RuntimeError, ValueError) as exc:
                    st.error(f"Could not re-index {item['source']}: {exc}")
            if st.button("Delete", key=f"delete-{item['document_hash']}"):
                try:
                    engine.delete_document(item["document_hash"])
                    st.success(f"Deleted {item['source']}.")
                    st.rerun()
                except OSError as exc:
                    st.error(f"Could not remove the stored file for {item['source']}: {exc}")


def _context_for_prompt(chunks: list[RetrievedChunk]) -> list[dict[str, Any]]:
    return [
        {
            "text": chunk.text[:4000],
            "source": chunk.source,
            "page_number": chunk.page_number,
        }
        for chunk in chunks
    ]


def render_tutor(
    settings: Settings,
    engine: RAGEngine,
    tutor: GeminiTutor,
) -> None:
    render_header(
        "AI Tutor",
        "Ask a question, choose a learning style, and explore the answer.",
    )
    st.session_state.setdefault("messages", [])
    mode_col, clear_col = st.columns([4, 1])
    mode = mode_col.selectbox(
        "Learning mode",
        ["Ask Documents", "Explain", "Summarize", "Compare", "Examples"],
        help="Ask Documents answers only from relevant indexed materials.",
    )
    if clear_col.button("Clear chat", disabled=not st.session_state.messages):
        st.session_state.messages = []
        st.rerun()
    st.caption(
        "Ask Documents is grounded in your library. Other modes can use retrieved "
        "passages as supporting context."
    )

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])
            if message.get("references"):
                render_references(message["references"])
            if message.get("inspection"):
                with st.expander("Retrieved document excerpts"):
                    for index, excerpt in enumerate(message["inspection"], start=1):
                        st.markdown(f"**Excerpt {index} · {excerpt['label']}**")
                        st.write(excerpt["text"])

    question = st.chat_input("What would you like to learn?")
    if not question:
        return

    st.session_state.messages.append({"role": "user", "content": question})
    try:
        with st.spinner("Searching your library..."):
            matches = engine.retrieve(question)
    except Exception as exc:
        st.session_state.messages.append(
            {"role": "assistant", "content": f"Document search failed: {exc}"}
        )
        st.rerun()

    if mode == "Ask Documents" and not matches:
        answer = (
            "I couldn't find relevant information in the indexed documents, so I can't "
            "answer this from your materials. Try a more specific question or upload a "
            "document covering the topic."
        )
        st.session_state.messages.append({"role": "assistant", "content": answer})
        st.rerun()

    if not tutor.is_configured:
        answer = (
            "AI-generated responses are unavailable until `GOOGLE_API_KEY` is configured. "
            "You can still inspect the locally retrieved excerpts below."
        )
        inspection = [
            {
                "label": f"{item.source}, page {item.page_number}"
                if item.page_number
                else item.source,
                "text": item.text,
            }
            for item in matches
        ]
        st.session_state.messages.append(
            {"role": "assistant", "content": answer, "inspection": inspection}
        )
        st.rerun()

    history = st.session_state.messages[:-1][-settings.history_messages :]
    try:
        with st.spinner("Preparing a grounded explanation..."):
            answer = tutor.generate_response(
                question=question,
                mode=mode,
                context=_context_for_prompt(matches),
                history=history,
            )
    except MissingAPIKeyError as exc:
        answer = str(exc)
    except GeminiServiceError as exc:
        answer = str(exc)
    st.session_state.messages.append(
        {
            "role": "assistant",
            "content": answer,
            "references": matches,
        }
    )
    st.rerun()


def render_tool_calling(tutor: GeminiTutor) -> None:
    render_header(
        "Tool Calling Demo",
        "Gemini decides whether to call a validated local learning tool.",
    )
    st.caption(
        "Tool execution uses Gemini's native function-calling API. "
        "The calculator and quiz grading run locally in Python."
    )
    st.session_state.setdefault(
        "tool_prompt",
        "Calculate the average of 85, 90, and 95.",
    )
    example_col1, example_col2 = st.columns(2)
    if example_col1.button("Load calculator example"):
        st.session_state["tool_prompt"] = (
            "Calculate the average of 85, 90, and 95."
        )
    if example_col2.button("Load quiz evaluation example"):
        st.session_state["tool_prompt"] = (
            'Evaluate my quiz. Questions: [{"question":"What is 2 + 2?",'
            '"correct_answer":"4","topic":"Arithmetic"},'
            '{"question":"What is the capital of France?",'
            '"correct_answer":"Paris","topic":"Geography"}]. '
            'My answers are ["4","London"].'
        )
    request = st.text_area("Request to Gemini", key="tool_prompt", height=130)
    if st.button(
        "Ask Gemini",
        type="primary",
        disabled=not tutor.is_configured or not request.strip(),
    ):
        try:
            with st.spinner("Gemini is deciding whether to call a tool..."):
                result = tutor.run_tool_calling(request)
        except (GeminiServiceError, ValueError) as exc:
            st.error(str(exc))
            return
        if result.tool_calls:
            st.subheader("Tools called")
            for index, call in enumerate(result.tool_calls, start=1):
                st.markdown(f"**{index}. `{call['name']}` result**")
                st.json(call["result"])
        else:
            st.info("Gemini did not request a tool for this prompt.")
        st.subheader("Gemini response")
        st.markdown(result.answer)

    if not tutor.is_configured:
        st.info("Configure `GOOGLE_API_KEY` to run a genuine Gemini function-calling demo.")


def render_study_path(engine: RAGEngine, tutor: GeminiTutor) -> None:
    render_header(
        "Smart Study Path",
        "Turn a topic in your course materials into an ordered, referenced learning plan.",
    )
    documents = engine.list_documents()
    if not documents:
        st.info("Index a document in Document Library before creating a study path.")
        return

    document_by_hash = {item["document_hash"]: item for item in documents}
    selected_hash = st.selectbox(
        "Document for this path",
        options=list(document_by_hash),
        format_func=lambda value: document_by_hash[value]["source"],
        key="study_path_document",
    )
    topic = st.text_input(
        "Study topic",
        placeholder="For example: photosynthesis",
        key="study_path_topic",
    )
    if st.button(
        "Build study path",
        type="primary",
        disabled=not tutor.is_configured or not topic.strip(),
    ):
        try:
            with st.spinner("Finding relevant passages and organizing concepts..."):
                matches = engine.retrieve_from_document(
                    topic,
                    selected_hash,
                    top_k=6,
                )
                if not matches:
                    raise ValueError(
                        "No relevant passages were found for that topic in the selected document."
                    )
                context = _context_for_prompt(matches)
                steps = tutor.generate_study_path(topic, context)
            previous_id = st.session_state.get("study_path", {}).get("id", 0)
            st.session_state["study_path"] = {
                "id": previous_id + 1,
                "topic": topic.strip(),
                "document": document_by_hash[selected_hash]["source"],
                "steps": steps,
                "sources": [
                    f"{item['source']}, page {item['page_number']}"
                    if item["page_number"]
                    else item["source"]
                    for item in context
                ],
            }
        except (GeminiServiceError, ValueError, RuntimeError) as exc:
            st.error(f"Could not build the study path: {exc}")

    if not tutor.is_configured:
        st.info("Configure `GOOGLE_API_KEY` to generate a study path.")

    path = st.session_state.get("study_path")
    if not path:
        return
    st.markdown(f"**{path['topic']} · {path['document']}**")
    st.caption("Follow the numbered sequence. Main ideas introduce the topic; related ideas extend it.")
    for step in path["steps"]:
        with st.container(border=True):
            number_col, content_col = st.columns([1, 11])
            number_col.markdown(f"## {step['learning_order']}")
            content_col.markdown(f"### {step['concept']}")
            content_col.caption(f"{step['category'].capitalize()} concept")
            content_col.write(step["explanation"])
            references = [
                path["sources"][reference - 1]
                for reference in step["references"]
            ]
            content_col.caption("Document references: " + "; ".join(references))


def render_quiz_generator(engine: RAGEngine, tutor: GeminiTutor) -> None:
    render_header(
        "Quiz Generator",
        "Create and take multiple-choice quizzes grounded in one indexed document.",
    )
    documents = engine.list_documents()
    if not documents:
        st.info("Index a document in Document Library before generating a quiz.")
        return

    document_by_hash = {item["document_hash"]: item for item in documents}
    selected_hash = st.selectbox(
        "Document",
        options=list(document_by_hash),
        format_func=lambda value: document_by_hash[value]["source"],
    )
    topic = st.text_input("Topic", placeholder="For example: photosynthesis")
    difficulty = st.selectbox("Difficulty", DIFFICULTIES)
    question_count = st.number_input(
        "Number of questions",
        min_value=1,
        max_value=MAX_QUIZ_QUESTIONS,
        value=5,
        step=1,
    )
    if st.button(
        "Generate quiz",
        type="primary",
        disabled=not tutor.is_configured or not topic.strip(),
    ):
        try:
            with st.spinner("Retrieving document passages and generating questions..."):
                matches = engine.retrieve_from_document(
                    topic,
                    selected_hash,
                    top_k=min(max(int(question_count), 3), 12),
                )
                if not matches:
                    raise ValueError(
                        "No relevant passages were found for that topic in the selected document."
                    )
                questions = tutor.generate_quiz(
                    topic=topic,
                    difficulty=difficulty,
                    question_count=int(question_count),
                    context=_context_for_prompt(matches),
                )
            previous_id = st.session_state.get("generated_quiz", {}).get("id", 0)
            st.session_state["generated_quiz"] = {
                "id": previous_id + 1,
                "document": document_by_hash[selected_hash]["source"],
                "topic": topic.strip(),
                "difficulty": difficulty,
                "questions": questions,
                "sources": [
                    f"{item.source}, page {item.page_number}"
                    if item.page_number
                    else item.source
                    for item in matches
                ],
            }
            st.session_state.pop("quiz_result", None)
        except (GeminiServiceError, ValueError, RuntimeError) as exc:
            st.error(f"Could not generate the quiz: {exc}")

    if not tutor.is_configured:
        st.info("Configure `GOOGLE_API_KEY` to generate a document-grounded quiz.")

    quiz = st.session_state.get("generated_quiz")
    if not quiz:
        return

    st.markdown(
        f"**{quiz['topic']} · {quiz['difficulty']} · {quiz['document']}**"
    )
    st.caption("Retrieved from: " + "; ".join(quiz["sources"]))
    quiz_id = quiz["id"]
    submitted = False
    with st.form(f"quiz_answers_{quiz_id}"):
        answers = []
        for index, item in enumerate(quiz["questions"]):
            st.markdown(f"**{index + 1}. {item['question']}**")
            answer = st.selectbox(
                "Choose an answer",
                options=["", *item["options"]],
                format_func=lambda value: value or "Select an answer",
                key=f"quiz_answer_{quiz_id}_{index}",
                label_visibility="collapsed",
            )
            answers.append(answer)
        submitted = st.form_submit_button("Submit answers", type="primary")

    if submitted:
        if any(not answer for answer in answers):
            st.error("Select an answer for every question before submitting.")
        else:
            grading_questions = [
                {
                    "question": item["question"],
                    "correct_answer": item["options"][item["correct_answer"]],
                    "topic": item["topic"],
                }
                for item in quiz["questions"]
            ]
            st.session_state["quiz_result"] = {
                "quiz_id": quiz_id,
                "evaluation": evaluate_quiz(grading_questions, answers),
            }

    result = st.session_state.get("quiz_result")
    if not result or result["quiz_id"] != quiz_id:
        return
    evaluation = result["evaluation"]
    st.metric(
        "Your score",
        f"{evaluation['percentage']:.2f}%",
        f"{evaluation['correct_answers']} / {evaluation['total_questions']} correct",
    )
    if evaluation["recommended_topics"]:
        st.markdown(
            "**Topics to review:** " + ", ".join(evaluation["recommended_topics"])
        )
    else:
        st.success("All answers are correct. Great work!")
    st.subheader("Answer review")
    for index, (item, feedback) in enumerate(
        zip(quiz["questions"], evaluation["individual_feedback"]), start=1
    ):
        label = "Correct" if feedback["is_correct"] else "Review"
        with st.expander(f"{index}. {label}: {item['question']}"):
            st.markdown(f"**Your answer:** {feedback['user_answer']}")
            st.markdown(f"**Correct answer:** {feedback['correct_answer']}")
            st.write(item["explanation"])


def main() -> None:
    apply_styles()
    settings = Settings.from_env()
    engine = get_engine(settings)
    tutor = get_tutor(settings)

    with st.sidebar:
        st.markdown("## 📚 EduBridge AI")
        st.caption("A thoughtful companion for learning")
        section = st.radio(
            "Navigate",
            [
                "Dashboard",
                "Document Library",
                "AI Tutor",
                "Quiz Generator",
                "Smart Study Path",
                "Tool Calling Demo",
            ],
            format_func=lambda value: {
                "Dashboard": "🏠  Dashboard",
                "Document Library": "📚  Document Library",
                "AI Tutor": "💬  AI Tutor",
                "Quiz Generator": "✍️  Quiz Generator",
                "Smart Study Path": "🧭  Smart Study Path",
                "Tool Calling Demo": "🛠️  Tool Calling Demo",
            }[value],
            label_visibility="collapsed",
        )
        st.divider()
        st.caption(f"Embeddings run locally · {settings.embedding_model}")
        st.caption(f"Gemini model · {settings.gemini_model}")

    if section == "Dashboard":
        render_dashboard(settings, engine, tutor)
    elif section == "Document Library":
        render_document_library(engine)
    elif section == "AI Tutor":
        render_tutor(settings, engine, tutor)
    elif section == "Quiz Generator":
        render_quiz_generator(engine, tutor)
    elif section == "Smart Study Path":
        render_study_path(engine, tutor)
    else:
        render_tool_calling(tutor)


if __name__ == "__main__":
    main()
