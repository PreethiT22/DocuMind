
import re


def create_chunks(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50
) -> list[str]:

    if chunk_size <= 0:
        raise ValueError("chunk_size must be positive")

    if chunk_overlap < 0 or chunk_overlap >= chunk_size:
        raise ValueError(
            "chunk_overlap must be non-negative and smaller than chunk_size"
        )

    text = text.strip()

    if not text:
        return []

    # 1. Split text into sentences
    sentences = re.split(r'(?<=[.!?])\s+', text)

    # 2. Create sentence units
    units = []

    for sentence in sentences:

        words = sentence.split()

        if not words:
            continue

        # Handle sentences larger than chunk_size
        if len(words) > chunk_size:

            for start in range(0, len(words), chunk_size):
                units.append(" ".join(words[start:start + chunk_size]))

        else:
            units.append(sentence)

    # 3. Combine sentences into chunks
    chunks = []
    current_units = []
    current_word_count = 0

    for unit in units:

        unit_word_count = len(unit.split())

        # Check whether adding this sentence exceeds the limit
        if current_word_count + unit_word_count > chunk_size:

            # Save the current chunk
            if current_units:
                chunks.append(" ".join(current_units))

            # 4. Preserve overlap using previous sentences
            overlap_units = []
            overlap_word_count = 0

            for previous_unit in reversed(current_units):

                previous_word_count = len(previous_unit.split())

                if overlap_word_count + previous_word_count > chunk_overlap:
                    break

                overlap_units.insert(0, previous_unit)
                overlap_word_count += previous_word_count

            current_units = overlap_units
            current_word_count = overlap_word_count

        # Add the new sentence
        current_units.append(unit)
        current_word_count += unit_word_count

    # 5. Save the final chunk
    if current_units:
        chunks.append(" ".join(current_units))

    return chunks
