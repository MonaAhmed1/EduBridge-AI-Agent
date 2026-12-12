"""Text extraction and chunking for supported learning documents."""

import io
import re
from dataclasses import dataclass
from pathlib import PureWindowsPath


SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt"}


@dataclass(frozen=True)
class DocumentPage:
    text: str
    page_number: int | None = None


@dataclass(frozen=True)
class DocumentChunk:
    text: str
    page_number: int | None
    chunk_index: int


def safe_filename(file_name: str) -> str:
    """Reduce an uploaded path to a display name."""
    return PureWindowsPath(file_name).name


def clean_text(text: str) -> str:
    text = text.replace("\x00", "")
    text = text.replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r"\n[ \t]*(?:\n[ \t]*){2,}", "\n\n", text)
    return text.strip()


def extract_pages(file_name: str, content: bytes) -> list[DocumentPage]:
    extension = PureWindowsPath(file_name).suffix.lower()
    if extension not in SUPPORTED_EXTENSIONS:
        raise ValueError("Supported file types are PDF, DOCX, and TXT.")
    if not content:
        raise ValueError("The uploaded document is empty.")

    if extension == ".txt":
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise ValueError("TXT files must use UTF-8 encoding.") from exc
        cleaned = clean_text(text)
        return [DocumentPage(cleaned)] if cleaned else []

    if extension == ".pdf":
        import pymupdf

        try:
            with pymupdf.open(stream=content, filetype="pdf") as pdf:
                pages = [
                    DocumentPage(clean_text(page.get_text()), page_number=index)
                    for index, page in enumerate(pdf, start=1)
                ]
        except Exception as exc:
            raise ValueError(f"Could not read PDF document: {exc}") from exc
        return [page for page in pages if page.text]

    from docx import Document

    try:
        document = Document(io.BytesIO(content))
    except Exception as exc:
        raise ValueError(f"Could not read DOCX document: {exc}") from exc

    paragraphs = [paragraph.text for paragraph in document.paragraphs if paragraph.text]
    for table in document.tables:
        for row in table.rows:
            paragraphs.append(" | ".join(cell.text for cell in row.cells))
    text = clean_text("\n".join(paragraphs))
    return [DocumentPage(text)] if text else []


def split_pages(
    pages: list[DocumentPage], chunk_size: int, chunk_overlap: int
) -> list[DocumentChunk]:
    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError("chunk_overlap must be non-negative and smaller than chunk_size.")

    chunks: list[DocumentChunk] = []
    for page in pages:
        text = clean_text(page.text)
        start = 0
        while start < len(text):
            end = min(start + chunk_size, len(text))
            if end < len(text):
                boundary = text.rfind(" ", start + chunk_size // 2, end)
                if boundary > start:
                    end = boundary
            chunk_text = text[start:end].strip()
            if chunk_text:
                chunks.append(
                    DocumentChunk(
                        text=chunk_text,
                        page_number=page.page_number,
                        chunk_index=len(chunks),
                    )
                )
            if end >= len(text):
                break
            next_start = max(start + 1, end - chunk_overlap)
            boundary = text.rfind(" ", start, next_start)
            if boundary > start:
                next_start = boundary + 1
            else:
                boundary = text.find(" ", next_start, end)
                if boundary >= 0:
                    next_start = boundary + 1
            start = next_start
    return chunks
