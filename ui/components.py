"""Small reusable UI building blocks (all user-controlled text is HTML-escaped)."""
from __future__ import annotations

import html
from typing import Optional, Sequence

import streamlit as st


def esc(value: object) -> str:
    return html.escape(str(value), quote=True)


def page_header(icon: str, title: str, subtitle: str) -> None:
    st.markdown(f'<div class="page-head"><h1>{icon} {esc(title)}</h1><p>{esc(subtitle)}</p></div>',
                unsafe_allow_html=True)


def stat_card(label: str, value: object, hint: str = "") -> str:
    return (f'<div class="stat"><div class="l">{esc(label)}</div><div class="v">{esc(value)}</div>'
            f'<div class="h">{esc(hint)}</div></div>')


def chips(items: Sequence[str], kind: str = "") -> str:
    return "".join(f'<span class="chip {kind}">{esc(i)}</span>' for i in items)


def demo_banner(llm) -> None:
    if llm.demo_mode:
        st.markdown('<div class="demo-banner">🧪 <b>Demo mode</b> – no <code>ANTHROPIC_API_KEY</code> / '
                    '<code>CLAUDE_MODEL</code> configured. Document upload, indexing and semantic search '
                    'are real; generated content (answers, quiz, map) is replaced by clearly-labelled '
                    'samples. See the README to enable Claude.</div>', unsafe_allow_html=True)


def render_sources(sources: Sequence[dict], expanded: bool = False) -> None:
    """Reference list shown below every grounded answer."""
    if not sources:
        return
    with st.expander(f"📎 Sources ({len(sources)})", expanded=expanded):
        for s in sources:
            where = esc(s["source"])
            if s.get("page"):
                where += f", page {int(s['page'])}"
            if s.get("section"):
                where += f" · {esc(s['section'])}"
            snippet = esc(s["text"][:420].replace("\n", " ")) + ("…" if len(s["text"]) > 420 else "")
            st.markdown(f'<div class="src"><span class="sc">similarity {s["score"]:.2f}</span>'
                        f'<b>[{int(s["ref"])}] {where}</b><br>{snippet}</div>', unsafe_allow_html=True)


def render_tool_calls(calls: Sequence[dict]) -> None:
    if not calls:
        return
    with st.expander(f"🛠️ Tool calls ({len(calls)})"):
        for c in calls:
            icon = "✅" if c["ok"] else "⚠️"
            st.markdown(f"{icon} **{esc(c['name'])}**")
            st.json({"input": c["input"], "output": c["output"]}, expanded=False)


def doc_scope_selector(services, key: str, label: str = "Limit to documents (default: all)") -> Optional[list[str]]:
    """Multiselect of indexed documents -> list of doc_ids, or None for 'all'."""
    docs = services.pipeline.list_documents()
    if not docs:
        return None
    by_name = {d.source: d.doc_id for d in docs}
    chosen = st.multiselect(label, list(by_name), key=key)
    return [by_name[n] for n in chosen] if chosen else None
