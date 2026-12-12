"""Home dashboard."""
from __future__ import annotations

import datetime as dt

import streamlit as st

from ui.components import chips, demo_banner, esc, stat_card
from ui.state import EXPLORER, LIBRARY, QUIZ, TUTOR, goto

_ICONS = {"document": "📄", "chat": "💬", "quiz": "📝", "map": "🧭"}


def render(services) -> None:
    stats = services.pipeline.stats()
    st.markdown(
        '<div class="hero"><h1>EduBridge AI</h1>'
        '<p>Transform your learning materials into an intelligent, interactive learning experience.</p></div>',
        unsafe_allow_html=True)
    demo_banner(services.llm)

    c1, c2, c3, c4 = st.columns(4)
    c1.markdown(stat_card("Documents", stats.documents, ", ".join(f"{n} {t.upper()}" for t, n in stats.by_type.items()) or "none yet"),
                unsafe_allow_html=True)
    c2.markdown(stat_card("Indexed chunks", stats.chunks, f"≈{services.pipeline.chunk_size} chars each"),
                unsafe_allow_html=True)
    c3.markdown(stat_card("Learning tools", 5, "Tutor · Quiz · Explorer · 2 AI tools"), unsafe_allow_html=True)
    quiz = st.session_state.get("quiz_state")
    c4.markdown(stat_card("Quiz status", "–" if not quiz else ("done" if quiz["submitted"] else "in progress"),
                          "Generate one in Quiz Generator"), unsafe_allow_html=True)

    st.markdown("### Quick start")
    cols = st.columns(4)
    actions = [
        ("📚", "Upload documents", "Add PDF, DOCX or TXT files and index them for semantic search.", LIBRARY),
        ("🎓", "Ask the AI Tutor", "Explain, deep-dive, give examples, summarize or compare.", TUTOR),
        ("📝", "Take a quiz", "Generate MCQs from your documents with instant feedback.", QUIZ),
        ("🧭", "Explore knowledge", "See concept maps and a learning path for any topic.", EXPLORER),
    ]
    for col, (icon, title, text, page) in zip(cols, actions):
        with col:
            st.markdown(f'<div class="card"><h4>{icon} {esc(title)}</h4><p>{esc(text)}</p></div>',
                        unsafe_allow_html=True)
            st.button("Open", key=f"qa_{page}", on_click=goto, args=(page,))

    left, right = st.columns([3, 2])
    with left:
        st.markdown("### Recent learning activity")
        items = st.session_state["activity"].recent(6)
        if not items:
            st.markdown('<div class="card"><p>Nothing yet — upload a document or ask the tutor a question.</p></div>',
                        unsafe_allow_html=True)
        for a in items:
            when = dt.datetime.fromtimestamp(a.timestamp).strftime("%H:%M")
            st.markdown(f'<div class="card"><b>{_ICONS.get(a.kind, "•")} {esc(a.text)}</b>'
                        f'<p>{when}</p></div>', unsafe_allow_html=True)
    with right:
        st.markdown("### Available tools")
        st.markdown('<div class="card"><h4>🧮 Calculator</h4><p>Safe arithmetic the AI calls on its own '
                    '(AST-validated, no <code>eval</code>).</p></div>'
                    '<div class="card"><h4>✅ Quiz Evaluator</h4><p>Scores answers, lists revision topics. '
                    'Ask the tutor: “evaluate my quiz”.</p></div>', unsafe_allow_html=True)
        mode = "Claude · " + esc(services.llm.model_name) if not services.llm.demo_mode else "Demo mode"
        st.markdown(chips([mode, services.settings.embedding_model.split("/")[-1]], "teal"), unsafe_allow_html=True)
