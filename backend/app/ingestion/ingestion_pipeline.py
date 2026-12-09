
import hashlib

from app.ingestion.pdf_extractor import extract_text_from_pdf
from app.ingestion.text_cleaner import clean_text
from app.ingestion.chunker import create_chunks


def process_pdf(
    pdf_path: str,
    document_name: str | None = None
) -> list[dict]:

    with open(pdf_path, "rb") as file:
        document_id = hashlib.sha256(file.read()).hexdigest()

    pages = extract_text_from_pdf(pdf_path)

    all_chunks = []

    for page in pages:

        cleaned_text = clean_text(page["text"])

        chunks = create_chunks(
            cleaned_text,
            chunk_size=100,
            chunk_overlap=20
        )

        for chunk_index, chunk_text in enumerate(chunks):

            chunk_id = hashlib.sha256(
                f"{document_id}:{page['page_number']}:{chunk_index}:{chunk_text}".encode("utf-8")
            ).hexdigest()

            all_chunks.append({
                "chunk_id": chunk_id,
                "document_id": document_id,
                "document_name": document_name or page["document_name"],
                "page_number": page["page_number"],
                "chunk_index": chunk_index,
                "text": chunk_text
            })

    return all_chunks
