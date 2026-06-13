import io
from pypdf import PdfReader
from loguru import logger

def extract_text_from_pdf(pdf_bytes: bytes) -> str:
    """Extracts all text from a PDF byte stream."""
    try:
        reader = PdfReader(io.BytesIO(pdf_bytes))
        text = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text()
            if page_text:
                text.append(page_text)
        return "\n".join(text)
    except Exception as e:
        logger.exception("Failed to parse PDF bytes")
        raise ValueError(f"Error parsing PDF file: {str(e)}")
