import fitz
import pytest
from app.services.pdf_parser import extract_pdf_passages, extract_note_passages, ExtractionError


def test_notes():
    notes = "An example lecture with more than eighty characters and enough words for useful revision. " * 2
    assert extract_note_passages(notes)[0].page_number == 1


def test_sparse_page_is_skipped_but_rest_works():
    pdf = fitz.open()
    pdf.new_page().insert_text((50, 50), "Title")
    page = pdf.new_page()
    page.insert_text((50, 50), "TCP handshake sends SYN, SYN-ACK, ACK. " * 4)
    extracted = extract_pdf_passages(pdf.tobytes())
    assert len(extracted) >= 1
    assert all(p.page_number == 2 for p in extracted)


def test_scanned_only_pdf_has_explanatory_error():
    pdf = fitz.open()
    pdf.new_page()
    with pytest.raises(ExtractionError, match="Not enough selectable text"):
        extract_pdf_passages(pdf.tobytes())
