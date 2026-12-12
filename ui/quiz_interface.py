"""Quiz Generator: setup -> interactive question cards -> results dashboard."""
from __future__ import annotations

import streamlit as st

from core.errors import EduBridgeError, NoContextError
from features.quiz_generator import DIFFICULTIES
from ui.components import chips, demo_banner, doc_scope_selector, esc, page_header, stat_card
from ui.state import log_activity

LETTERS = "ABCD"


def _new_state(quiz) -> dict:
    return {"quiz": quiz, "answers": [None] * len(quiz.questions), "current": 0,
            "submitted": False, "evaluation": None, "feedback": None, "feedback_llm": False}


def _setup(services) -> None:
    page_header("📝", "Quiz Generator", "Multiple-choice quizzes generated from your documents, with explanations and personalised feedback.")
    demo_banner(services.llm)
    c1, c2 = st.columns(2)
    n = c1.slider("Number of questions", 3, 15, 5)
    difficulty = c2.select_slider("Difficulty", options=list(DIFFICULTIES), value="Medium")
    topic = st.text_input("Topic or chapter (optional)", placeholder="e.g. neural networks, overfitting, chapter 2")
    doc_ids = doc_scope_selector(services, "quiz_scope")
    if st.button("✨ Generate quiz", type="primary"):
        try:
            with st.spinner("Retrieving context and writing questions…"):
                quiz = services.quiz.generate(n, difficulty, topic or None, doc_ids)
        except NoContextError as exc:
            st.warning(str(exc))
            return
        except EduBridgeError as exc:
            st.error(str(exc))
            return
        if len(quiz.questions) < n and not quiz.demo:
            st.info(f"Only {len(quiz.questions)} of {n} questions passed validation.")
        st.session_state["quiz_state"] = _new_state(quiz)
        log_activity("quiz", f"Generated a {difficulty} quiz ({len(quiz.questions)} questions)")
        st.rerun()


def _question_view(qs: dict) -> None:
    quiz, answers, i = qs["quiz"], qs["answers"], qs["current"]
    q = quiz.questions[i]
    done = sum(a is not None for a in answers)
    st.progress(done / len(answers), text=f"{done} of {len(answers)} answered")
    st.markdown(f'<div class="qcard"><div class="qn">Question {i + 1} of {len(answers)} · {esc(quiz.difficulty)}</div>'
                f'<div class="qt">{esc(q.question)}</div></div>', unsafe_allow_html=True)
    labels = [f"{LETTERS[k]}.  {opt}" for k, opt in enumerate(q.options)]
    choice = st.radio("Select an answer", labels, index=answers[i], key=f"q_{quiz.id}_{i}",
                      label_visibility="collapsed")
    answers[i] = labels.index(choice) if choice is not None else None

    c1, c2, c3, _ = st.columns([1, 1, 1.4, 4])
    if c1.button("← Back", disabled=i == 0):
        qs["current"] -= 1
        st.rerun()
    if i < len(answers) - 1:
        if c2.button("Next →", type="primary"):
            qs["current"] += 1
            st.rerun()
    elif c3.button("🏁 Submit quiz", type="primary"):
        _submit(qs)
        st.rerun()
    if i == len(answers) - 1 and done < len(answers):
        st.caption(f"{len(answers) - done} question(s) unanswered — they will count as incorrect.")


def _submit(services_qs: dict) -> None:
    services = st.session_state["_services"]
    qs = services_qs
    qs["evaluation"] = services.quiz.score(qs["quiz"], qs["answers"])
    try:
        with st.spinner("Preparing your feedback…"):
            qs["feedback"], qs["feedback_llm"] = services.quiz.feedback(qs["evaluation"])
    except EduBridgeError as exc:  # fall back to rule-based feedback
        qs["feedback"] = services.quiz._rule_based_feedback(qs["evaluation"])
        qs["feedback_llm"] = False
        st.session_state["quiz_notice"] = f"AI feedback unavailable ({exc}). Showing basic feedback."
    qs["submitted"] = True
    log_activity("quiz", f"Completed quiz: {qs['evaluation']['percentage']}%")


def _results(qs: dict) -> None:
    ev, quiz = qs["evaluation"], qs["quiz"]
    page_header("🏆", "Quiz results", f"{quiz.difficulty} quiz · {ev['total_questions']} questions")
    if quiz.demo:
        st.markdown('<div class="demo-banner">🧪 Demo mode: this was a <b>sample quiz</b>, not generated from your documents.</div>',
                    unsafe_allow_html=True)
    if st.session_state.get("quiz_notice"):
        st.warning(st.session_state.pop("quiz_notice"))
    pct = ev["percentage"]
    color = "#16A34A" if pct >= 70 else "#D97706" if pct >= 40 else "#DC2626"
    left, right = st.columns([1, 2])
    with left:
        st.markdown(f'<div class="ring" style="background:conic-gradient({color} {pct * 3.6}deg,#E2E8F0 0)">'
                    f'<div class="inner"><div class="pct">{pct:g}%</div>'
                    f'<div class="sub">{ev["correct_answers"]}/{ev["total_questions"]} correct</div></div></div>',
                    unsafe_allow_html=True)
    with right:
        a, b, c = st.columns(3)
        a.markdown(stat_card("Correct", ev["correct_answers"]), unsafe_allow_html=True)
        b.markdown(stat_card("Incorrect", ev["incorrect_answers"]), unsafe_allow_html=True)
        c.markdown(stat_card("Unanswered", ev["unanswered"]), unsafe_allow_html=True)

    st.markdown("### Personalised feedback" + ("" if qs["feedback_llm"] else " (rule-based, not AI-generated)"))
    st.markdown(qs["feedback"])
    if ev["suggested_revision_topics"]:
        st.markdown("**Suggested revision topics**")
        st.markdown(chips(ev["suggested_revision_topics"], "warn"), unsafe_allow_html=True)

    st.markdown("### Question review")
    for f, q in zip(ev["question_feedback"], quiz.questions):
        icon = "✅" if f["is_correct"] else ("➖" if not f["answered"] else "❌")
        with st.expander(f"{icon} Q{f['question_number']}. {f['question']}"):
            if f["is_correct"]:
                st.markdown(f'<div class="answer-ok">Your answer: <b>{esc(f["your_answer"])}</b></div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="answer-bad">Your answer: <b>{esc(f["your_answer"] or "— not answered —")}</b></div>'
                            f'<div class="answer-ok">Correct answer: <b>{esc(f["correct_answer"])}</b></div>',
                            unsafe_allow_html=True)
            if f["explanation"]:
                st.markdown(f"**Why:** {f['explanation']}")
            if q.source:
                st.caption(f"Source: {q.source}")

    c1, c2, _ = st.columns([1.2, 1.2, 4])
    if c1.button("🔁 Retake"):
        st.session_state["quiz_state"] = _new_state(quiz)
        st.rerun()
    if c2.button("🆕 New quiz"):
        st.session_state["quiz_state"] = None
        st.rerun()
    st.caption("Tip: ask the AI Tutor to “evaluate my quiz answers” to see the Quiz Evaluator tool being called by the model.")


def render(services) -> None:
    st.session_state["_services"] = services
    qs = st.session_state.get("quiz_state")
    if qs is None:
        _setup(services)
    elif qs["submitted"]:
        _results(qs)
    else:
        page_header("📝", "Quiz in progress", f"{qs['quiz'].difficulty} · {len(qs['quiz'].questions)} questions")
        if qs["quiz"].demo:
            st.markdown('<div class="demo-banner">🧪 Demo mode: sample questions about EduBridge itself.</div>',
                        unsafe_allow_html=True)
        _question_view(qs)
        if st.button("✖ Abandon quiz"):
            st.session_state["quiz_state"] = None
            st.rerun()
