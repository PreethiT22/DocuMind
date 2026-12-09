
from app.ingestion.pdf_extractor import extract_text_from_pdf
from app.ingestion.text_cleaner import clean_text
from app.ingestion.chunker import create_chunks
import uuid

PDF_PATH = "sample_documents/machine_learning_notes.pdf"


def process_pdf(pdf_path: str):

    # 1. Extract PDF text
    pages = extract_text_from_pdf(pdf_path)
    document_id = str(uuid.uuid4())
    all_chunks = []

    # 2. Clean and chunk each page
    for page in pages:

        cleaned_text = clean_text(page["text"])

        chunks = create_chunks(
            cleaned_text,
            chunk_size=100,
            chunk_overlap=20
        )

        # 3. Preserve metadata for every chunk
        for chunk_index, chunk in enumerate(chunks):

            all_chunks.append({
    "chunk_id": str(uuid.uuid4()),
    "document_id": document_id,
    "document_name": page["document_name"],
    "page_number": page["page_number"],
    "chunk_index": chunk_index,
    "text": chunk
})

    return all_chunks



if __name__ == "__main__":

    chunks = process_pdf(PDF_PATH)

    print(f"\nTotal chunks created: {len(chunks)}")

    for chunk in chunks:

        print("\n" + "=" * 60)

        print(f"Document: {chunk['document_name']}")
        print(f"Document ID: {chunk['document_id']}")
        print(f"Chunk ID: {chunk['chunk_id']}")
        print(f"Page: {chunk['page_number']}")
        print(f"Chunk: {chunk['chunk_index']}")

        print("\nText:")
        print(chunk["text"])
