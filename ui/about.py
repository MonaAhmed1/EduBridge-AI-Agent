"""About page."""
from __future__ import annotations

import streamlit as st

from ui.components import chips, page_header


def render(services) -> None:
    s = services.settings
    page_header("ℹ️", "About EduBridge AI", "An intelligent learning and research assistant.")
    st.markdown('<div class="card"><h4>What it does</h4><p>EduBridge AI turns your own PDF, DOCX and TXT files '
                'into a study companion: grounded Q&A with citations, six tutoring modes, quizzes with feedback, '
                'and a knowledge map with a learning path.</p></div>', unsafe_allow_html=True)
    st.markdown("### How it works")
    st.markdown(
        "1. **Ingest** – extract text, clean it, split it into overlapping chunks.\n"
        "2. **Embed & store** – Sentence-Transformers vectors in a local ChromaDB collection.\n"
        "3. **Retrieve** – semantic (cosine) search for the passages closest in meaning to the question.\n"
        "4. **Generate** – Claude answers *only* from those passages and cites them; it can call tools "
        "(calculator, quiz evaluator) when needed.\n"
        "5. **Validate** – citations are checked, JSON outputs are schema-validated, unsupported map links are flagged.")
    st.markdown("### Current configuration")
    st.markdown(chips([
        "LLM: " + (s.claude_model if s.llm_configured else "demo mode (no API key)"),
        "Embeddings: " + s.embedding_model, f"Chunks: {services.pipeline.chunk_size}/{services.pipeline.chunk_overlap}",
        f"Top-k: {s.top_k}", f"Min similarity: {s.min_similarity}", f"Upload limit: {s.max_upload_mb} MB"]), unsafe_allow_html=True)
    st.markdown("### Limitations")
    st.markdown(
        "- Scanned (image-only) PDFs have no extractable text; OCR is not included.\n"
        "- Answers are only as good as the retrieved passages; very short or ambiguous questions may retrieve poorly.\n"
        "- LLM output can still contain mistakes – always check the cited sources.\n"
        "- Documents and the index are shared by everyone using this running instance (single-user design).")
