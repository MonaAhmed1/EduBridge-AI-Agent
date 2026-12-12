"""Persistent document indexing and semantic retrieval."""

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from services.document_loader import extract_pages, safe_filename, split_pages
from services.embeddings import Embedder, LocalEmbedder


@dataclass(frozen=True)
class RetrievedChunk:
    text: str
    source: str
    page_number: int | None
    distance: float


class RAGEngine:
    def __init__(
        self,
        persist_directory: Path,
        embedding_model_name: str,
        chunk_size: int = 1000,
        chunk_overlap: int = 150,
        top_k: int = 3,
        relevance_threshold: float = 0.65,
        uploads_directory: Path | None = None,
        embedder: Embedder | None = None,
        client: Any | None = None,
    ):
        if chunk_overlap >= chunk_size:
            raise ValueError("chunk_overlap must be smaller than chunk_size.")
        if top_k <= 0:
            raise ValueError("top_k must be greater than zero.")
        if not 0 <= relevance_threshold <= 2:
            raise ValueError("relevance_threshold must be between 0 and 2.")

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.top_k = top_k
        self.relevance_threshold = relevance_threshold
        self.uploads_directory = uploads_directory
        self.embedder = embedder or LocalEmbedder(embedding_model_name)

        if client is None:
            import chromadb

            persist_directory.mkdir(parents=True, exist_ok=True)
            client = chromadb.PersistentClient(path=str(persist_directory))
        self.collection = client.get_or_create_collection(
            name="edubridge_documents",
            metadata={"hnsw:space": "cosine"},
        )

    def index_document(
        self, file_name: str, content: bytes, reindex: bool = False
    ) -> dict[str, Any]:
        display_name = safe_filename(file_name)
        document_hash = hashlib.sha256(content).hexdigest()

        existing = self.collection.get(
            where={"document_hash": document_hash},
            include=["metadatas"],
        )
        if existing["ids"] and not reindex:
            metadata = (existing.get("metadatas") or [{}])[0]
            return {
                "status": "duplicate",
                "source": metadata.get("source", display_name),
                "document_hash": document_hash,
                "chunks": len(existing["ids"]),
            }

        pages = extract_pages(display_name, content)
        chunks = split_pages(pages, self.chunk_size, self.chunk_overlap)
        if not chunks:
            raise ValueError("No readable text was found in the document.")

        vectors = self.embedder.embed([chunk.text for chunk in chunks])
        if len(vectors) != len(chunks):
            raise RuntimeError("The embedding model returned an unexpected number of vectors.")

        if reindex and existing["ids"]:
            self._delete_hash(document_hash)

        previous = self.collection.get(
            where={"source": display_name},
            include=["metadatas"],
        )
        previous_hashes = {
            metadata["document_hash"]
            for metadata in previous.get("metadatas") or []
            if metadata and "document_hash" in metadata
        }
        for previous_hash in previous_hashes:
            self._delete_hash(previous_hash)

        metadata = []
        for chunk in chunks:
            item: dict[str, str | int] = {
                "source": display_name,
                "document_hash": document_hash,
                "chunk_index": chunk.chunk_index,
            }
            if chunk.page_number is not None:
                item["page_number"] = chunk.page_number
            metadata.append(item)

        ids = [f"{document_hash}-{chunk.chunk_index}" for chunk in chunks]
        self.collection.add(
            ids=ids,
            embeddings=vectors,
            documents=[chunk.text for chunk in chunks],
            metadatas=metadata,
        )
        try:
            self._save_upload(document_hash, display_name, content)
        except OSError:
            self._delete_hash(document_hash)
            raise

        return {
            "status": "indexed",
            "source": display_name,
            "document_hash": document_hash,
            "chunks": len(chunks),
        }

    def retrieve(self, query: str, top_k: int | None = None) -> list[RetrievedChunk]:
        query = query.strip()
        if not query or self.collection.count() == 0:
            return []

        count = min(top_k or self.top_k, self.collection.count())
        return self._retrieve(query, count)

    def retrieve_from_document(
        self, query: str, document_hash: str, top_k: int | None = None
    ) -> list[RetrievedChunk]:
        """Retrieve relevant passages while restricting results to one document."""
        query = query.strip()
        if not query:
            return []
        document = self.collection.get(
            where={"document_hash": document_hash},
            include=["metadatas"],
        )
        if not document["ids"]:
            return []

        count = min(top_k or self.top_k, len(document["ids"]))
        return self._retrieve(
            query,
            count,
            where={"document_hash": document_hash},
        )

    def _retrieve(
        self,
        query: str,
        count: int,
        where: dict[str, str] | None = None,
    ) -> list[RetrievedChunk]:
        query_vector = self.embedder.embed([query])
        query_arguments: dict[str, Any] = {
            "query_embeddings": query_vector,
            "n_results": count,
            "include": ["documents", "metadatas", "distances"],
        }
        if where is not None:
            query_arguments["where"] = where
        results = self.collection.query(**query_arguments)

        retrieved: list[RetrievedChunk] = []
        documents = (results.get("documents") or [[]])[0]
        metadatas = (results.get("metadatas") or [[]])[0]
        distances = (results.get("distances") or [[]])[0]
        for text, metadata, distance in zip(documents, metadatas, distances):
            if text is None or metadata is None or distance is None:
                continue
            if distance > self.relevance_threshold:
                continue
            retrieved.append(
                RetrievedChunk(
                    text=text,
                    source=str(metadata["source"]),
                    page_number=metadata.get("page_number"),
                    distance=float(distance),
                )
            )
        return retrieved

    def list_documents(self) -> list[dict[str, Any]]:
        result = self.collection.get(include=["metadatas"])
        grouped: dict[str, dict[str, Any]] = defaultdict(
            lambda: {"chunks": 0, "source": "", "document_hash": ""}
        )
        for metadata in result.get("metadatas") or []:
            if not metadata:
                continue
            document_hash = str(metadata["document_hash"])
            grouped[document_hash]["chunks"] += 1
            grouped[document_hash]["source"] = str(metadata["source"])
            grouped[document_hash]["document_hash"] = document_hash
        return sorted(grouped.values(), key=lambda item: item["source"].lower())

    def delete_document(self, document_hash: str) -> bool:
        deleted = self._delete_hash(document_hash)
        return deleted

    def reindex_document(self, document_hash: str) -> dict[str, Any]:
        result = self.collection.get(
            where={"document_hash": document_hash},
            include=["metadatas"],
        )
        if not result["ids"]:
            raise ValueError("This document is no longer indexed.")
        metadata = (result.get("metadatas") or [{}])[0]
        source = str(metadata.get("source", ""))
        if self.uploads_directory is None:
            raise RuntimeError("Original uploads are not configured for re-indexing.")
        upload_path = self._find_upload(document_hash)
        if upload_path is None:
            raise FileNotFoundError(f"Original file for {source} is missing from storage.")
        return self.index_document(source, upload_path.read_bytes(), reindex=True)

    def _delete_hash(self, document_hash: str) -> bool:
        existing = self.collection.get(
            where={"document_hash": document_hash},
            include=["metadatas"],
        )
        if not existing["ids"]:
            return False
        self.collection.delete(where={"document_hash": document_hash})
        if self.uploads_directory is not None:
            upload_path = self._find_upload(document_hash)
            if upload_path is not None:
                upload_path.unlink()
        return True

    def _save_upload(self, document_hash: str, file_name: str, content: bytes) -> None:
        if self.uploads_directory is None:
            return
        self.uploads_directory.mkdir(parents=True, exist_ok=True)
        extension = Path(file_name).suffix.lower()
        (self.uploads_directory / f"{document_hash}{extension}").write_bytes(content)

    def _find_upload(self, document_hash: str) -> Path | None:
        if self.uploads_directory is None or not self.uploads_directory.exists():
            return None
        matches = list(self.uploads_directory.glob(f"{document_hash}.*"))
        return matches[0] if matches else None
