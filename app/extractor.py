from pathlib import Path

from app.schemas import Invoice


def extract_invoice(pdf_path: Path) -> Invoice:
    """Week 3: write this yourself.

    Read the PDF's text (pypdf), send it to an LLM with `Invoice` as the
    structured-output schema, and return the parsed result. You'll be asked
    to explain this in interviews, so build it by hand, not by copy-paste.
    """
    raise NotImplementedError
