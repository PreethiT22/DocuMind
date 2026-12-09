
import re


def clean_text(text: str) -> str:
    """
    Clean extracted PDF text.
    """

    # Replace multiple spaces and tabs with one space
    text = re.sub(r"[ \t]+", " ", text)

    # Remove unnecessary spaces around newlines
    text = re.sub(r" *\n *", "\n", text)

    # Replace three or more consecutive newlines
    # with two newlines
    text = re.sub(r"\n{3,}", "\n\n", text)

    # Remove spaces at the beginning and end
    text = text.strip()

    return text
