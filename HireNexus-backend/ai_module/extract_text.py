"""Thin wrapper re-exporting document text extraction from app.services.resume_parser."""

from app.services.resume_parser import (
    compute_file_hash,
    extract_resume_text,
    extract_text_from_docx,
    extract_text_from_pdf,
    parse_resume_document,
)

__all__ = [
    "compute_file_hash",
    "extract_resume_text",
    "extract_text_from_docx",
    "extract_text_from_pdf",
    "parse_resume_document",
]
