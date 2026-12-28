"""
ResumeProcessor — extracts raw text from uploaded PDF and DOCX files.

PDF extraction: tries PyMuPDF (fitz) first, falls back to pdfplumber.
DOCX extraction: uses python-docx.
"""
import logging

logger = logging.getLogger(__name__)

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


class ResumeProcessor:
    @staticmethod
    def extract_text(file_path: str, mime_type: str) -> str:
        """Extract raw text from a PDF or DOCX file.

        For PDF: try PyMuPDF (fitz) first, fall back to pdfplumber.
        For DOCX: use python-docx.
        Returns extracted text string (may be empty if file has no text layer).
        """
        if mime_type == PDF_MIME:
            return ResumeProcessor._extract_pdf(file_path)
        elif mime_type == DOCX_MIME:
            return ResumeProcessor._extract_docx(file_path)
        else:
            logger.warning("Unsupported MIME type for text extraction: %s", mime_type)
            return ""

    @staticmethod
    def _extract_pdf(file_path: str) -> str:
        """Try PyMuPDF first, fall back to pdfplumber."""
        try:
            import fitz  # PyMuPDF

            text_parts = []
            with fitz.open(file_path) as doc:
                for page in doc:
                    text_parts.append(page.get_text())
            return "\n".join(text_parts)
        except Exception as fitz_exc:
            logger.warning("PyMuPDF extraction failed (%s), trying pdfplumber.", fitz_exc)

        try:
            import pdfplumber

            text_parts = []
            with pdfplumber.open(file_path) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text_parts.append(page_text)
            return "\n".join(text_parts)
        except Exception as plumber_exc:
            logger.error("pdfplumber extraction also failed: %s", plumber_exc)
            return ""

    @staticmethod
    def _extract_docx(file_path: str) -> str:
        """Extract text from a DOCX file using python-docx."""
        try:
            from docx import Document

            doc = Document(file_path)
            paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
            return "\n".join(paragraphs)
        except Exception as exc:
            logger.error("python-docx extraction failed: %s", exc)
            return ""
