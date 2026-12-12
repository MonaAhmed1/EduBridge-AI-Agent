from pathlib import Path

import chromadb
import pymupdf

from services.rag_engine import RAGEngine


class DeterministicEmbedder:
    def embed(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for text in texts:
            lowered = text.lower()
            vectors.append([1.0, 0.0] if "plant" in lowered else [0.0, 1.0])
        return vectors


def make_engine(tmp_path: Path) -> RAGEngine:
    return RAGEngine(
        persist_directory=tmp_path / "vectors",
        uploads_directory=tmp_path / "uploads",
        embedding_model_name="unused-in-test",
        chunk_size=100,
        chunk_overlap=10,
        top_k=3,
        relevance_threshold=0.3,
        embedder=DeterministicEmbedder(),
        client=chromadb.PersistentClient(path=str(tmp_path / "vectors")),
    )


def test_index_duplicate_retrieve_and_delete(tmp_path):
    engine = make_engine(tmp_path)
    content = b"Plants use photosynthesis to turn sunlight into chemical energy."

    indexed = engine.index_document("biology.txt", content)
    duplicate = engine.index_document("copy.txt", content)
    retrieved = engine.retrieve("plant sunlight")

    assert indexed["status"] == "indexed"
    assert duplicate["status"] == "duplicate"
    assert len(retrieved) == 1
    assert retrieved[0].source == "biology.txt"
    assert retrieved[0].text.startswith("Plants use")
    assert len(engine.list_documents()) == 1

    assert engine.delete_document(indexed["document_hash"])
    assert engine.retrieve("plant sunlight") == []
    assert engine.list_documents() == []


def test_unrelated_results_are_filtered(tmp_path):
    engine = make_engine(tmp_path)
    engine.index_document("history.txt", b"Ancient history describes old civilizations.")

    assert engine.retrieve("plant sunlight") == []


def test_reindex_uses_persisted_original_file(tmp_path):
    engine = make_engine(tmp_path)
    result = engine.index_document("biology.txt", b"Plants absorb sunlight.")

    reindexed = engine.reindex_document(result["document_hash"])

    assert reindexed["status"] == "indexed"
    assert reindexed["document_hash"] == result["document_hash"]
    assert (tmp_path / "uploads" / f"{result['document_hash']}.txt").exists()


def test_retrieve_from_document_only_returns_selected_document(tmp_path):
    engine = make_engine(tmp_path)
    engine.index_document("plants.txt", b"Plants use photosynthesis.")
    history = engine.index_document("history.txt", b"Ancient history studies empires.")

    retrieved = engine.retrieve_from_document(
        "ancient history",
        history["document_hash"],
    )

    assert retrieved
    assert all(item.source == "history.txt" for item in retrieved)
    assert engine.retrieve_from_document("ancient history", "missing-document") == []


def test_pdf_index_extracts_chunks_persists_vectors_and_retrieves_page(tmp_path):
    pdf = pymupdf.open()
    pdf.new_page().insert_text(
        (72, 72),
        "Plants use photosynthesis to convert sunlight into stored energy.",
    )
    content = pdf.tobytes()
    pdf.close()
    engine = make_engine(tmp_path)

    indexed = engine.index_document("biology.pdf", content)
    retrieved = engine.retrieve("plants and photosynthesis")

    assert indexed["status"] == "indexed"
    assert indexed["chunks"] == 1
    assert retrieved[0].source == "biology.pdf"
    assert retrieved[0].page_number == 1
    assert (tmp_path / "uploads" / f"{indexed['document_hash']}.pdf").exists()


def test_index_rejects_document_with_no_readable_text(tmp_path):
    engine = make_engine(tmp_path)

    try:
        engine.index_document("blank.txt", b" \n\t ")
    except ValueError as error:
        assert "No readable text" in str(error)
    else:
        raise AssertionError("Documents without readable text should not be indexed.")
