"""Document Library: upload, index, remove and re-index documents."""
from __future__ import annotations

from pathlib import Path

import streamlit as st

from rag.models import IngestResult
from ui.components import esc, page_header
from ui.state import log_activity

SAMPLE_DIR = Path(__file__).resolve().parent.parent / "sample_documents"
_TYPE_ICON = {"pdf": "📕", "docx": "📘", "txt": "📄"}
_STATUS = {"indexed": ("✅", "ok"), "duplicate": ("♻️", "warn"), "rejected": ("⛔", "bad"),
           "empty": ("⚠️", "warn"), "error": ("❌", "bad")}


def _show_results(results: list[IngestResult]) -> None:
    for r in results:
        icon, kind = _STATUS.get(r.status, ("•", ""))
        st.markdown(f'<span class="chip {kind}">{icon} {esc(r.status)}</span> <b>{esc(r.filename)}</b> '
                    f'— {esc(r.message)}', unsafe_allow_html=True)


def render(services) -> None:
    pipe = services.pipeline
    page_header("📚", "Document Library", "Upload PDF, DOCX or TXT files. They are cleaned, chunked, embedded and stored locally.")

    uploaded = st.file_uploader(
        f"Drop files here (max {services.settings.max_upload_mb} MB each)", type=["pdf", "docx", "txt"],
        accept_multiple_files=True, key=f"uploader_{st.session_state['uploader_nonce']}")
    col_a, col_b, _ = st.columns([1.3, 1.6, 4])
    if col_a.button("⚡ Index documents", type="primary", disabled=not uploaded):
        results = []
        bar = st.progress(0.0, text="Starting…")
        for i, f in enumerate(uploaded, start=1):
            bar.progress((i - 1) / len(uploaded), text=f"Indexing {f.name} (the first run downloads the embedding model)…")
            res = pipe.ingest_bytes(f.name, f.getvalue())
            results.append(res)
            if res.ok:
                log_activity("document", f"Indexed {res.filename} ({res.chunks} chunks)")
        bar.empty()
        st.session_state["ingest_results"] = results
        st.session_state["uploader_nonce"] += 1  # clears the uploader widget
        st.rerun()
    if col_b.button("🎁 Load sample documents", disabled=not SAMPLE_DIR.exists()):
        results = []
        with st.spinner("Indexing sample documents…"):
            for path in sorted(SAMPLE_DIR.iterdir()):
                if path.suffix.lower() in {".pdf", ".docx", ".txt"}:
                    res = pipe.ingest_path(path)
                    results.append(res)
                    if res.ok:
                        log_activity("document", f"Indexed sample {res.filename}")
        st.session_state["ingest_results"] = results
        st.rerun()

    if st.session_state["ingest_results"]:
        _show_results(st.session_state["ingest_results"])

    st.markdown("### Indexed documents")
    docs = pipe.list_documents()
    if not docs:
        st.markdown('<div class="card"><p>No documents yet. Upload files above or load the samples.</p></div>',
                    unsafe_allow_html=True)
    for d in docs:
        c1, c2 = st.columns([9, 1.3])
        pages = f" · {d.pages} pages" if d.pages else ""
        c1.markdown(
            f'<div class="card doc-row"><div class="doc-icon">{_TYPE_ICON.get(d.file_type, "📄")}</div>'
            f'<div><div class="doc-name">{esc(d.source)}</div>'
            f'<div class="doc-meta">{d.file_type.upper()} · {d.chunk_count} chunks{pages}</div></div></div>',
            unsafe_allow_html=True)
        if c2.button("🗑 Remove", key=f"rm_{d.doc_id}"):
            pipe.remove_document(d.doc_id)
            log_activity("document", f"Removed {d.source}")
            st.session_state["ingest_results"] = []
            st.rerun()

    with st.expander("⚙️ Chunking settings & re-indexing"):
        st.caption("Smaller chunks give more precise retrieval; larger chunks give more context per hit. "
                   "Changing the settings applies to new uploads; re-index to apply them to existing documents.")
        size = st.slider("Chunk size (characters)", 300, 3000, pipe.chunk_size, 100)
        overlap = st.slider("Chunk overlap (characters)", 0, min(500, size // 2), min(pipe.chunk_overlap, size // 2), 25)
        if st.button("🔄 Apply & re-index all documents", disabled=not docs):
            with st.spinner("Re-indexing…"):
                results = pipe.reindex(size, overlap)
            st.session_state["ingest_results"] = results
            log_activity("document", f"Re-indexed {len(results)} documents (chunk {size}/{overlap})")
            st.rerun()
        elif (size, overlap) != (pipe.chunk_size, pipe.chunk_overlap):
            pipe.chunk_size, pipe.chunk_overlap = size, overlap
