"""Pure, testable PDF/notes extraction foundation (not an upload endpoint)."""
from dataclasses import dataclass
from typing import Iterable
import fitz

MAX_BYTES = 15 * 1024 * 1024
MIN_DOCUMENT_CHARACTERS = 80


@dataclass(frozen=True)
class ExtractedPassage:
    passage_id: str
    page_number: int
    text_content: str


class ExtractionError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def _split_into_passages(
    text: str,
    page_number: int
) -> Iterable[ExtractedPassage]:

    for index, paragraph in enumerate(text.split("\n\n"), start=1):
        clean = " ".join(paragraph.split())

        if clean:
            yield ExtractedPassage(
                passage_id=f"page-{page_number}-passage-{index}",
                page_number=page_number,
                text_content=clean
            )


def extract_pdf_passages(data: bytes) -> list[ExtractedPassage]:
    if len(data) > MAX_BYTES:
        raise ExtractionError("FILE_TOO_LARGE", "PDF exceeds the 15 MB limit.")
    if not data.startswith(b"%PDF"):
        raise ExtractionError("INVALID_PDF", "File is not a valid PDF.")
    try:
        with fitz.open(stream=data, filetype="pdf") as doc:
            if doc.needs_pass:
                raise ExtractionError("PASSWORD_PROTECTED_PDF", "Remove the PDF password.")
            passages: list[ExtractedPassage] = []
            for index, page in enumerate(doc):
                # Sparse pages (cover slides / diagrams) are skipped, not used to reject the entire PDF.
                text = page.get_text("text", sort=True)
                if len(text.strip()) < 50:
                    continue
                passages.extend(_split_into_passages(text, page_number=index + 1))
    except ExtractionError:
        raise
    except (RuntimeError, ValueError) as exc:
        raise ExtractionError("INVALID_PDF", "PDF cannot be read.") from exc
    if sum(len(p.text_content) for p in passages) < MIN_DOCUMENT_CHARACTERS:
        raise ExtractionError(
            "NO_USABLE_TEXT",
            "Not enough selectable text was found. Scanned or mostly diagram-based files aren't supported.",
        )
    return passages


def extract_note_passages(raw_text: str) -> list[ExtractedPassage]:
    if len(raw_text.strip()) < MIN_DOCUMENT_CHARACTERS:
        raise ExtractionError("NOTES_TOO_SHORT", "Provide at least 80 characters of notes.")
    return list(_split_into_passages(raw_text, page_number=1))
