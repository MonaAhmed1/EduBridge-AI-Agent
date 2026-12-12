import io

import pymupdf
import pytest
from docx import Document

from services.document_loader import DocumentPage, extract_pages, split_pages


def test_extract_and_clean_utf8_text():
    pages = extract_pages("notes.txt", b"\xef\xbb\xbf  Linear   algebra\n\n\n basics ")

    assert len(pages) == 1
    assert pages[0].text == "Linear algebra\n\nbasics"
    assert pages[0].page_number is None


def test_split_pages_preserves_page_and_overlap():
    text = "one two three four five six seven eight nine ten"
    chunks = split_pages([DocumentPage(text, page_number=4)], 20, 5)

    assert len(chunks) > 1
    assert all(chunk.page_number == 4 for chunk in chunks)
    assert chunks[0].chunk_index == 0
    assert any(
        left.text.split()[-1] == right.text.split()[0]
        for left, right in zip(chunks, chunks[1:])
    )


def test_reject_unsupported_extension():
    try:
        extract_pages("slides.pptx", b"content")
    except ValueError as error:
        assert "PDF, DOCX, and TXT" in str(error)
    else:
        raise AssertionError("Unsupported documents should be rejected.")


def test_reject_empty_upload_and_empty_text():
    with pytest.raises(ValueError, match="uploaded document is empty"):
        extract_pages("empty.txt", b"")
    assert extract_pages("blank.txt", b" \n\t ") == []


def test_extract_pdf_keeps_page_numbers():
    pdf = pymupdf.open()
    pdf.new_page().insert_text((72, 72), "First page")
    pdf.new_page().insert_text((72, 72), "Second page")
    content = pdf.tobytes()
    pdf.close()

    pages = extract_pages("lesson.pdf", content)

    assert [(page.text, page.page_number) for page in pages] == [
        ("First page", 1),
        ("Second page", 2),
    ]


def test_extract_docx_paragraphs_and_tables():
    document = Document()
    document.add_paragraph("A study note")
    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Term"
    table.cell(0, 1).text = "Meaning"
    stream = io.BytesIO()
    document.save(stream)

    pages = extract_pages("lesson.docx", stream.getvalue())

    assert pages[0].text == "A study note\nTerm | Meaning"
    assert pages[0].page_number is None
