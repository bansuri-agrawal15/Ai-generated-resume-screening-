import hashlib
import io
import re
from pathlib import Path
import pymupdf
from docx import Document

MIN_READABLE_CHARS = 80
MIN_CHARS_PER_PAGE = 40


def compute_file_hash(file_bytes: bytes) -> str:
    return hashlib.sha256(file_bytes).hexdigest()


def _normalize_text(raw: str) -> str:
    lines = [re.sub(r"[ \t]+", " ", ln).strip() for ln in (raw or "").splitlines()]
    # Collapse excessive blank lines while keeping paragraph boundaries
    cleaned: list[str] = []
    blank_run = 0
    for ln in lines:
        if not ln:
            blank_run += 1
            if blank_run <= 1:
                cleaned.append("")
        else:
            blank_run = 0
            cleaned.append(ln)
    return "\n".join(cleaned).strip()


def _try_ocr_pdf(pdf_doc) -> tuple[str, list[str]]:
    """Run OCR on PDF pages only when standard text extraction is insufficient."""
    limitations: list[str] = []
    try:
        import pytesseract
        from PIL import Image
    except ImportError:
        limitations.append(
            "PDF appears scanned or image-based; OCR libraries (pytesseract/Pillow) are not installed."
        )
        return "", limitations

    ocr_pages: list[str] = []
    try:
        for page_index, page in enumerate(pdf_doc):
            pix = page.get_pixmap(dpi=200)
            img = Image.open(io.BytesIO(pix.tobytes("png")))
            page_text = pytesseract.image_to_string(img) or ""
            if page_text.strip():
                ocr_pages.append(page_text.strip())
    except Exception as exc:
        limitations.append(
            f"PDF appears scanned; OCR attempt could not complete ({type(exc).__name__})."
        )
        return "", limitations

    combined = _normalize_text("\n\n".join(ocr_pages))
    if combined:
        limitations.append(
            "PDF contained little or no selectable text; OCR was applied and some formatting may be approximate."
        )
    else:
        limitations.append(
            "PDF appears scanned or image-based and OCR did not detect readable text."
        )
    return combined, limitations


def _parse_pdf_detailed(file_path: str) -> dict:
    try:
        pages_text: list[str] = []
        with pymupdf.open(file_path) as pdf:
            page_count = len(pdf)
            for page in pdf:
                text_layer = page.get_text("text") or ""
                pages_text.append(text_layer.strip())

            combined = _normalize_text("\n\n".join(p for p in pages_text if p))
            char_count = len(combined)
            is_scanned = page_count > 0 and (
                char_count < MIN_READABLE_CHARS
                or (char_count / max(page_count, 1)) < MIN_CHARS_PER_PAGE
            )
            ocr_used = False
            limitations: list[str] = []

            if is_scanned:
                ocr_text, ocr_notes = _try_ocr_pdf(pdf)
                limitations.extend(ocr_notes)
                if len(ocr_text) > char_count:
                    combined = ocr_text
                    char_count = len(combined)
                    ocr_used = True
            elif page_count > 1 and any(not p for p in pages_text):
                limitations.append(
                    "Some pages in this multi-page PDF had no extractable text (possible embedded images)."
                )

            return {
                "text": combined,
                "page_count": page_count,
                "char_count": char_count,
                "is_scanned": is_scanned,
                "ocr_used": ocr_used,
                "extraction_limitations": limitations,
            }
    except Exception as exc:
        raise ValueError("Unable to read PDF file.") from exc


def _parse_docx_detailed(file_path: str) -> dict:
    try:
        document = Document(file_path)
        chunks: list[str] = []
        seen_header_footer: set[str] = set()

        for section in document.sections:
            for container in (section.header, section.footer):
                for p in container.paragraphs:
                    txt = p.text.strip()
                    if txt and txt not in seen_header_footer:
                        seen_header_footer.add(txt)
                        chunks.append(txt)

        for paragraph in document.paragraphs:
            if paragraph.text.strip():
                chunks.append(paragraph.text.strip())

        for table in document.tables:
            for row in table.rows:
                row_cells = [
                    re.sub(r"\s+", " ", cell.text).strip()
                    for cell in row.cells
                    if cell.text and cell.text.strip()
                ]
                # Deduplicate merged cells in the same row
                deduped_cells: list[str] = []
                for cell_txt in row_cells:
                    if not deduped_cells or deduped_cells[-1] != cell_txt:
                        deduped_cells.append(cell_txt)
                if deduped_cells:
                    chunks.append(" | ".join(deduped_cells))

        combined = _normalize_text("\n".join(chunks))
        limitations: list[str] = []
        if combined and len(combined) < MIN_READABLE_CHARS:
            limitations.append(
                "DOCX contains minimal readable text; some details may be stored inside embedded images."
            )

        return {
            "text": combined,
            "page_count": 1,
            "char_count": len(combined),
            "is_scanned": False,
            "ocr_used": False,
            "extraction_limitations": limitations,
        }
    except Exception as exc:
        raise ValueError("Unable to read DOCX file.") from exc


def parse_resume_document(file_path: str) -> dict:
    """Parse PDF or DOCX and return text plus extraction diagnostics."""
    extension = Path(file_path).suffix.lower()
    if extension == ".pdf":
        result = _parse_pdf_detailed(file_path)
    elif extension == ".docx":
        result = _parse_docx_detailed(file_path)
    else:
        raise ValueError("Unsupported file format. Only PDF and DOCX are supported.")

    if not result["text"]:
        detail = (
            " ".join(result["extraction_limitations"])
            if result["extraction_limitations"]
            else "No readable text found. The resume may be scanned or empty."
        )
        raise ValueError(detail)
    return result


def extract_text_from_pdf(file_path: str) -> str:
    return _parse_pdf_detailed(file_path)["text"]


def extract_text_from_docx(file_path: str) -> str:
    return _parse_docx_detailed(file_path)["text"]


def extract_resume_text(file_path: str) -> str:
    return parse_resume_document(file_path)["text"]