
import pymupdf
from pathlib import Path


def extract_text_from_pdf(pdf_path: str) -> list[dict]:
    """
    Extract text from every page of a PDF.
    Preserve page numbers and document metadata.
    """

    pdf_file = Path(pdf_path)

    if not pdf_file.exists():
        raise FileNotFoundError(f"PDF not found: {pdf_path}")

    extracted_pages = []

    with pymupdf.open(pdf_file) as document:

        for page_number, page in enumerate(document, start=1):

            text = page.get_text()

            extracted_pages.append({
                "document_name": pdf_file.name,
                "page_number": page_number,
                "text": text
            })

    return extracted_pages
