"""Knowledge Explorer page: interactive map, learning path, relations, outline."""
from __future__ import annotations

import streamlit as st
import streamlit.components.v1 as components

from core.errors import EduBridgeError, NoContextError
from features.knowledge_explorer import render_tree
from ui.components import chips, demo_banner, doc_scope_selector, esc, page_header
from ui.graph_component import build_graph_html
from ui.state import log_activity


def render(services) -> None:
    page_header("🧭", "Knowledge Explorer", "Turn a topic into a concept map, a learning path and suggested reading — based on your documents.")
    demo_banner(services.llm)
    c1, c2 = st.columns([3, 1])
    topic = c1.text_input("Topic", placeholder="e.g. Machine learning, neural networks, spaced repetition")
    max_nodes = c2.slider("Max concepts", 5, 14, 9)
    doc_ids = doc_scope_selector(services, "explorer_scope")
    if st.button("🧭 Explore", type="primary", disabled=not topic.strip()):
        try:
            with st.spinner("Retrieving passages, extracting concepts and building the map…"):
                km = services.explorer.explore(topic, doc_ids, max_nodes)
        except NoContextError as exc:
            st.warning(str(exc))
            return
        except EduBridgeError as exc:
            st.error(str(exc))
            return
        st.session_state["knowledge_map"] = km
        log_activity("map", f"Explored “{km.topic}” ({len(km.nodes)} concepts)")

    km = st.session_state.get("knowledge_map")
    if km is None:
        st.markdown('<div class="card"><p>Enter a topic to generate a knowledge map. Relationships are only shown '
                    'as facts when a passage of your documents supports them; others are flagged <b>inferred</b>.</p></div>',
                    unsafe_allow_html=True)
        return
    if km.demo:
        st.markdown('<div class="demo-banner">🧪 Demo mode: this is a <b>fixed sample map</b>, not built from your documents.</div>',
                    unsafe_allow_html=True)

    unsupported = sum(not e.supported for e in km.edges)
    st.markdown(chips([f"{len(km.nodes)} concepts", f"{len(km.edges)} relationships"], "teal")
                + (chips([f"{unsupported} inferred"], "warn") if unsupported and not km.demo else ""),
                unsafe_allow_html=True)

    tab_map, tab_path, tab_rel, tab_tree, tab_src = st.tabs(
        ["🗺️ Knowledge map", "🛤️ Learning path", "🔗 Relationships", "🌳 Outline", "📎 Sources"])
    with tab_map:
        components.html(build_graph_html(km.model_dump()), height=600, scrolling=False)
    with tab_path:
        if not km.learning_path:
            st.info("No learning path was generated.")
        for i, step in enumerate(km.learning_path, start=1):
            reads = "".join(
                f'<span class="chip">{esc(s["source"])}' + (f' · p.{int(s["page"])}' if s.get("page") else "")
                + (f' · {esc(s["section"])}' if s.get("section") else "") + f' [{s["ref"]}]</span>'
                for s in step.sections)
            st.markdown(f'<div class="timeline-step"><div class="step"><div class="n">{i}</div><div>'
                        f'<b>{esc(step.title)}</b><br><span style="color:#64748B">{esc(step.why)}</span>'
                        f'<div style="margin-top:.4rem">{("Read next: " + reads) if reads else ""}</div></div></div></div>',
                        unsafe_allow_html=True)
    with tab_rel:
        labels = {n.id: n.label for n in km.nodes}
        for e in km.edges:
            tag = chips(["stated in documents"], "ok") if e.supported else chips(["inferred"], "warn")
            refs = " ".join(f"[{r}]" for r in e.evidence)
            st.markdown(f'<div class="card"><b>{esc(labels[e.source])}</b> → <i>{esc(e.relation or "related to")}</i> → '
                        f'<b>{esc(labels[e.target])}</b> {tag} <span style="color:#64748B">{esc(refs)}</span></div>',
                        unsafe_allow_html=True)
        if not km.edges:
            st.info("No relationships were identified.")
        for n in km.nodes:
            if n.summary:
                st.markdown(f"**{n.label}** — {n.summary} " + " ".join(f"[{r}]" for r in n.evidence))
    with tab_tree:
        st.code(render_tree(km), language=None)
        st.caption("Spanning tree of the map. “(inferred)” marks relationships not stated in your documents.")
    with tab_src:
        if not km.sources:
            st.info("No document sources (demo sample).")
        for s in km.sources:
            where = esc(s["source"]) + (f", page {int(s['page'])}" if s.get("page") else "") + (f" · {esc(s['section'])}" if s.get("section") else "")
            st.markdown(f'<div class="src"><b>[{int(s["ref"])}] {where}</b><br>{esc(s["text"])}…</div>', unsafe_allow_html=True)
