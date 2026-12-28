"""
Checkpoint tests for Phase 2 — Resume Processing.

Uses pytest + Flask test client with an in-memory SQLite database.
Mocks python-magic where needed to avoid binary dependency issues.
"""
import io
import os
import tempfile
from unittest.mock import patch

import pytest

from backend.app import create_app, db as _db


# ---------------------------------------------------------------------------
# Minimal valid PDF/DOCX bytes
# ---------------------------------------------------------------------------

# 1-page minimal valid PDF (no images, just structure)
_MINIMAL_PDF = (
    b"%PDF-1.4\n"
    b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n"
    b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n"
    b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] >>\nendobj\n"
    b"xref\n0 4\n"
    b"0000000000 65535 f \n"
    b"0000000009 00000 n \n"
    b"0000000058 00000 n \n"
    b"0000000115 00000 n \n"
    b"trailer\n<< /Size 4 /Root 1 0 R >>\n"
    b"startxref\n190\n%%EOF\n"
)

# Minimal DOCX: a valid zip archive with [Content_Types].xml (the minimum required)
def _make_minimal_docx() -> bytes:
    """Return bytes of a minimal valid DOCX (zip) file."""
    import zipfile

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/word/document.xml" '
            'ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>'
            "</Types>",
        )
        z.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" '
            'Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" '
            'Target="word/document.xml"/>'
            "</Relationships>",
        )
        z.writestr(
            "word/document.xml",
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
            '<w:document xmlns:wpc="http://schemas.microsoft.com/office/word/2010/wordprocessingCanvas" '
            'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">'
            "<w:body><w:p><w:r><w:t>Hello World</w:t></w:r></w:p></w:body>"
            "</w:document>",
        )
    return buf.getvalue()


_MINIMAL_DOCX = _make_minimal_docx()

PDF_MIME = "application/pdf"
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"


# ---------------------------------------------------------------------------
# Fixtures
# ---------------------------------------------------------------------------

@pytest.fixture(scope="module")
def upload_dir():
    """Temporary directory used as UPLOAD_DIR for the test session."""
    with tempfile.TemporaryDirectory() as d:
        yield d


@pytest.fixture(scope="module")
def app(upload_dir):
    """Create a Flask app instance configured for in-memory SQLite testing."""
    _app = create_app(
        {
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite:///:memory:",
            "UPLOAD_DIR": upload_dir,
            "MAX_CONTENT_LENGTH": 5 * 1024 * 1024,
        }
    )
    with _app.app_context():
        _db.create_all()
        yield _app
        _db.drop_all()


@pytest.fixture()
def client(app):
    return app.test_client()


# ---------------------------------------------------------------------------
# Helper: post a file to /api/resume/upload
# ---------------------------------------------------------------------------

def _upload(client, filename: str, data: bytes, mime: str):
    """Post a file upload; magic.from_buffer is NOT mocked here."""
    return client.post(
        "/api/resume/upload",
        data={"file": (io.BytesIO(data), filename)},
        content_type="multipart/form-data",
    )


def _upload_mocked(client, filename: str, data: bytes, mocked_mime: str):
    """Post a file upload with magic.from_buffer returning `mocked_mime`."""
    with patch("magic.from_buffer", return_value=mocked_mime):
        return _upload(client, filename, data, mocked_mime)


# ---------------------------------------------------------------------------
# Test 1 — wrong extension → 400
# ---------------------------------------------------------------------------

def test_upload_wrong_extension(client):
    """A .txt file must be rejected with 400 and 'Unsupported file type'."""
    resp = _upload_mocked(client, "resume.txt", b"plain text content", "text/plain")
    assert resp.status_code == 400
    body = resp.get_json()
    assert "Unsupported file type" in body.get("error", "")


# ---------------------------------------------------------------------------
# Test 2 — oversized file → 413
# ---------------------------------------------------------------------------

def test_upload_oversized(client):
    """A file just over 5 MB must be rejected with 413."""
    oversized = b"x" * (5 * 1024 * 1024 + 1)
    # We need the extension+MIME to pass, so mock magic to return PDF mime.
    with patch("magic.from_buffer", return_value=PDF_MIME):
        resp = _upload(client, "big.pdf", oversized, PDF_MIME)
    assert resp.status_code == 413


# ---------------------------------------------------------------------------
# Test 3 — MIME mismatch → 400
# ---------------------------------------------------------------------------

def test_upload_mime_mismatch(client):
    """
    A file with .pdf extension but DOCX MIME detected by magic must be
    rejected with 400 and an error containing 'does not match'.
    """
    # Pass DOCX bytes with a .pdf filename; mock magic to return DOCX MIME
    resp = _upload_mocked(client, "resume.pdf", _MINIMAL_DOCX, DOCX_MIME)
    assert resp.status_code == 400
    body = resp.get_json()
    assert "does not match" in body.get("error", "")


# ---------------------------------------------------------------------------
# Test 4 — path traversal → stored safely inside UPLOAD_DIR
# ---------------------------------------------------------------------------

def test_upload_path_traversal(client, upload_dir):
    """
    A traversal filename like '../../etc/passwd.pdf' must be sanitised so
    the stored file lands inside UPLOAD_DIR (werkzeug.secure_filename removes ../). 
    """
    # Mock magic so MIME validation passes
    with patch("magic.from_buffer", return_value=PDF_MIME):
        # Also mock text extraction so no actual fitz/pdfplumber is called
        with patch(
            "backend.app.services.resume_processor.ResumeProcessor.extract_text",
            return_value="sample text",
        ):
            resp = _upload(client, "../../etc/passwd.pdf", _MINIMAL_PDF, PDF_MIME)

    # Either the upload succeeds (file saved safely) or returns 400 for invalid path.
    # In both cases the stored_path, if any, must be within UPLOAD_DIR.
    if resp.status_code in (200, 201):
        body = resp.get_json()
        from backend.app.models import Resume as ResumeModel

        with client.application.app_context():
            r = _db.session.get(ResumeModel, body["resume_id"])
            assert r is not None
            real_upload = os.path.realpath(os.path.abspath(upload_dir))
            real_stored = os.path.realpath(os.path.abspath(r.stored_path))
            assert real_stored.startswith(real_upload), (
                f"Stored path {real_stored!r} is outside UPLOAD_DIR {real_upload!r}"
            )
    else:
        # 400 is also acceptable (invalid path detected)
        assert resp.status_code == 400


# ---------------------------------------------------------------------------
# Tests 5-7 — experience classification boundary values
# ---------------------------------------------------------------------------

def test_experience_classification_fresher_boundary():
    """months=12 → 'Fresher' (inclusive upper bound)."""
    from backend.app.services.profile_extractor import classify_experience_level

    assert classify_experience_level(12) == "Fresher"


def test_experience_classification_limited_boundary():
    """months=13 → 'Limited Experience' (just above Fresher boundary)."""
    from backend.app.services.profile_extractor import classify_experience_level

    assert classify_experience_level(13) == "Limited Experience"


def test_experience_classification_experienced_boundary():
    """months=37 → 'Experienced' (just above Limited Experience boundary)."""
    from backend.app.services.profile_extractor import classify_experience_level

    assert classify_experience_level(37) == "Experienced"


# ---------------------------------------------------------------------------
# Test 8 — email extraction from synthetic text
# ---------------------------------------------------------------------------

def test_email_extraction():
    """ProfileExtractor must pull 'test@example.com' from synthetic resume text."""
    from backend.app.services.profile_extractor import ProfileExtractor

    sample = """
    John Doe
    test@example.com
    +919876543210
    Skills
    Python, Flask, SQL
    """
    result = ProfileExtractor.extract(sample)
    assert result["email"] == "test@example.com"
