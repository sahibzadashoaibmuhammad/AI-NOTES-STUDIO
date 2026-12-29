"""Extract and normalize text from PDF, DOCX and TXT study documents."""
import io, re
from pathlib import Path
from pypdf import PdfReader

def clean_text(text: str) -> str:
    text = (text or '').replace('\x00', ' ').replace('\r', '\n')
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n[ \t]+', '\n', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

def extract_document(filename, content, use_ocr=False):
    suffix = Path(filename).suffix.lower()
    if suffix == '.txt':
        try: text = content.decode('utf-8-sig')
        except UnicodeDecodeError: text = content.decode('cp1252', errors='replace')
        text = clean_text(text)
        if not text: raise ValueError('The TXT file is empty.')
        return text, False
    if suffix == '.docx':
        try:
            from docx import Document
            doc = Document(io.BytesIO(content))
            parts = [p.text for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    parts.append(' | '.join(cell.text.strip() for cell in row.cells))
            text = clean_text('\n'.join(parts))
        except Exception as exc: raise ValueError(f'Could not read DOCX: {exc}')
        if not text: raise ValueError('No readable text was found in this DOCX file.')
        return text, False
    if suffix == '.pdf':
        try: reader = PdfReader(io.BytesIO(content))
        except Exception as exc: raise ValueError(f'Could not open PDF: {exc}')
        if reader.is_encrypted:
            try: reader.decrypt('')
            except Exception: raise ValueError('This PDF is password-protected.')
        text = clean_text('\n'.join(page.extract_text() or '' for page in reader.pages))
        if len(text) >= 40: return text, False
        if use_ocr:
            try:
                from pdf2image import convert_from_bytes
                import pytesseract
                images = convert_from_bytes(content, dpi=180)
                ocr = clean_text('\n'.join(pytesseract.image_to_string(img, lang='eng') for img in images))
                if ocr: return ocr, True
            except Exception as exc:
                raise ValueError('This appears to be a scanned PDF. Optional OCR could not run. Install Tesseract and Poppler, or use a text-based PDF. Details: '+str(exc))
        raise ValueError('No selectable text was found. This may be a scanned PDF; enable OCR and install Tesseract + Poppler.')
    raise ValueError('Unsupported file. Please upload PDF, DOCX or TXT.')
