import io
from typing import List, Dict
import pdfplumber
from PIL import Image
import pytesseract
import fitz
import io
from pdfplumber.page import Page


def is_scanned_pdf(path: str) -> bool:
    """Rudimentary check: if pdfplumber can't extract text from first page, treat as scanned."""
    try:
        with pdfplumber.open(path) as pdf:
            if len(pdf.pages) == 0:
                return True
            txt = pdf.pages[0].extract_text() or ""
            return len(txt.strip()) < 20
    except Exception:
        return True


def extract_pages(path: str, use_ocr: bool = True) -> List[Dict]:
    """Return list of page dicts: {page_number, text, width, height, tables}.

    tables: list of raw table (list of rows)
    """
    pages = []
    try:
        with pdfplumber.open(path) as pdf:
            for i, p in enumerate(pdf.pages, start=1):
                txt = p.extract_text() or ""
                tables = []
                try:
                    tables = [t.extract() for t in p.find_tables()]
                except Exception:
                    # older pdfplumber versions may use extract_table
                    try:
                        tables = [p.extract_table(t) for t in p.find_tables()]
                    except Exception:
                        tables = []

                if not txt.strip() and use_ocr:
                    try:
                        im = p.to_image(resolution=200).original
                        txt = pytesseract.image_to_string(im)
                    except Exception:
                        # fallback to fitz render
                        try:
                            doc = fitz.open(path)
                            page = doc.load_page(i - 1)
                            pix = page.get_pixmap(dpi=200)
                            im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                            txt = pytesseract.image_to_string(im)
                        except Exception:
                            txt = ""

                pages.append({
                    "page_number": i,
                    "text": txt,
                    "width": p.width,
                    "height": p.height,
                    "tables": tables,
                })
    except Exception:
        # non-pdfplumber fallback to fitz rendering + OCR
        try:
            doc = fitz.open(path)
            for i in range(len(doc)):
                page = doc.load_page(i)
                pix = page.get_pixmap(dpi=200)
                im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                txt = pytesseract.image_to_string(im) if use_ocr else ""
                pages.append({
                    "page_number": i + 1,
                    "text": txt,
                    "width": pix.width,
                    "height": pix.height,
                    "tables": [],
                })
        except Exception:
            return pages
    return pages


def extract_text_from_pdf(path: str, use_ocr: bool = True) -> List[str]:
    """Compatibility wrapper returning per-page text list."""
    pages = extract_pages(path, use_ocr=use_ocr)
    return [p.get("text", "") for p in pages]
