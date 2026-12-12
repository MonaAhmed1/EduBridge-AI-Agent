"""AI Tutor chat with six learning modes, streaming, sources and tool calls."""
from __future__ import annotations

import streamlit as st

from core.errors import EduBridgeError
from core.prompt_manager import LearningMode
from ui.components import demo_banner, doc_scope_selector, page_header, render_sources, render_tool_calls
from ui.state import log_activity


def _active_quiz() -> dict | None:
    """Quiz + the student's answers so far, made available to the evaluate_quiz tool."""
    qs = st.session_state.get("quiz_state")
    if not qs:
        return None
    return {"questions": qs["quiz"].tool_questions(), "user_answers": list(qs["answers"])}


def _render_message(msg) -> None:
    with st.chat_message(msg.role, avatar="🧑‍🎓" if msg.role == "user" else "🎓"):
        if msg.role == "user" and msg.mode:
            st.caption(f"Mode: {msg.mode}")
        st.markdown(msg.content)
        if msg.role == "assistant":
            for w in msg.warnings:
                st.warning(w, icon="⚠️")
            render_tool_calls(msg.tool_calls)
            render_sources(msg.sources)


def render(services) -> None:
    conv = st.session_state["conversation"]
    page_header("🎓", "AI Tutor", "Learn from your own documents. Answers are grounded in retrieved passages and cite their sources.")
    demo_banner(services.llm)

    mode = LearningMode(st.radio("Learning mode", [m.value for m in LearningMode], horizontal=True,
                                 key="tutor_mode", label_visibility="collapsed"))
    st.caption(f"{mode.icon} **{mode.value}** — {mode.description}")

    c1, c2 = st.columns([3, 1])
    with c1:
        doc_ids = doc_scope_selector(services, "tutor_scope")
    with c2:
        st.write("")
        if st.button("🧹 Clear conversation", disabled=len(conv) == 0):
            conv.clear()
            st.rerun()
    compare_with = None
    if mode is LearningMode.COMPARE:
        compare_with = st.text_input("Second concept to compare with", key="compare_with",
                                     placeholder="e.g. Unsupervised learning")

    if len(conv) == 0:
        st.markdown('<div class="card"><h4>Try asking…</h4><p>“What are the main concepts in my documents?” · '
                    '“Explain overfitting simply” · “Calculate the average of 72, 85 and 90” · '
                    '“Evaluate my quiz answers”</p></div>', unsafe_allow_html=True)
    for msg in conv.messages:
        _render_message(msg)

    placeholder_text = {LearningMode.SUMMARIZE: "What should the summary focus on? (e.g. “the whole document”)…",
                        LearningMode.COMPARE: "First concept…"}.get(mode, "Ask about your documents…")
    prompt = st.chat_input(placeholder_text)
    if not prompt:
        return
    if mode is LearningMode.COMPARE and not (compare_with or "").strip():
        st.warning("Enter the second concept above to use Compare mode.")
        return

    with st.chat_message("user", avatar="🧑‍🎓"):
        st.caption(f"Mode: {mode.value}")
        st.markdown(prompt)
    with st.chat_message("assistant", avatar="🎓"):
        box = st.empty()
        buffer = []

        def on_text(delta: str) -> None:  # streaming callback
            buffer.append(delta)
            box.markdown("".join(buffer) + " ▌")

        try:
            with st.spinner("Searching your documents and thinking…"):
                resp = services.tutor.respond(
                    prompt, mode, conv, doc_ids=doc_ids, compare_with=compare_with,
                    active_quiz=_active_quiz(), on_text=on_text)
        except EduBridgeError as exc:
            box.empty()
            st.error(str(exc))
            return
        box.markdown(resp.text)
        for w in resp.warnings:
            st.warning(w, icon="⚠️")
        render_tool_calls(resp.tool_calls)
        render_sources([s.to_dict() for s in resp.sources])
    log_activity("chat", f"{mode.value}: {prompt[:60]}")
