import io
import logging
import re

logger = logging.getLogger('analyzer')


def extract_text_from_file(file_obj, filename: str) -> str:
    """Extract text from uploaded resume file (PDF, DOCX, TXT)."""
    ext = filename.lower().rsplit('.', 1)[-1]

    try:
        if ext == 'txt':
            return _extract_from_txt(file_obj)
        elif ext == 'pdf':
            return _extract_from_pdf(file_obj)
        elif ext == 'docx':
            return _extract_from_docx(file_obj)
        else:
            raise ValueError(f"Unsupported file type: .{ext}")
    except Exception as e:
        logger.error(f"Text extraction failed for {filename}: {e}")
        raise


def _extract_from_txt(file_obj) -> str:
    """Extract text from TXT file."""
    try:
        content = file_obj.read()
        return content.decode('utf-8', errors='replace').strip()
    except Exception as e:
        raise ValueError(f"Cannot read TXT file: {e}")


def _extract_from_pdf(file_obj) -> str:
    """Extract text from PDF using pypdf."""
    try:
        import pypdf
        reader = pypdf.PdfReader(io.BytesIO(file_obj.read()))
        text_parts = []
        for page in reader.pages:
            text = page.extract_text()
            if text:
                text_parts.append(text)
        return '\n'.join(text_parts).strip()
    except ImportError:
        raise ValueError("pypdf not installed. Run: pip install pypdf")
    except Exception as e:
        raise ValueError(f"Cannot read PDF: {e}")


def _extract_from_docx(file_obj) -> str:
    """Extract text from DOCX using python-docx."""
    try:
        from docx import Document
        doc = Document(io.BytesIO(file_obj.read()))
        paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
        # Also extract from tables
        for table in doc.tables:
            for row in table.rows:
                for cell in row.cells:
                    if cell.text.strip():
                        paragraphs.append(cell.text.strip())
        return '\n'.join(paragraphs).strip()
    except ImportError:
        raise ValueError("python-docx not installed. Run: pip install python-docx")
    except Exception as e:
        raise ValueError(f"Cannot read DOCX: {e}")


def clean_text(text: str) -> str:
    """Clean and normalize extracted text."""
    if not text:
        return ""
    # Remove excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text)
    text = re.sub(r'[ \t]+', ' ', text)
    # Remove non-printable characters
    text = re.sub(r'[^\x20-\x7E\n]', ' ', text)
    return text.strip()

from typing import Tuple

def validate_resume_file(file_obj) -> Tuple[bool, str]:
    """Validate uploaded resume file."""
    filename = file_obj.name
    ext = filename.lower().rsplit('.', 1)[-1] if '.' in filename else ''

    if ext not in ['pdf', 'docx', 'txt']:
        return False, f"Invalid file type '.{ext}'. Allowed: PDF, DOCX, TXT"

    # Check file size (10MB max)
    if file_obj.size > 10 * 1024 * 1024:
        return False, "File too large. Maximum size is 10MB."

    if file_obj.size == 0:
        return False, "File is empty."

    return True, ""
