"""
Resume blueprint — handles file upload, text extraction, and retrieval.
Implements: POST /api/resume/upload, GET /api/resume/<resume_id>, DELETE /api/resume/<resume_id>
"""
import os
import uuid

import magic
from flask import Blueprint, current_app, jsonify, request
from werkzeug.utils import secure_filename

from backend.app import db
from backend.app.models import Resume
from backend.app.utils.validators import (
    ALLOWED_MIME_TYPES,
    allowed_extension,
    is_path_within_upload_dir,
)

resume_bp = Blueprint("resume", __name__, url_prefix="/api/resume")


@resume_bp.get("/<int:resume_id>")
def get_resume(resume_id: int):
    """Return resume metadata (all fields except raw_text)."""
    resume = db.session.get(Resume, resume_id)
    if resume is None:
        return jsonify({"error": "Resume not found."}), 404

    return jsonify({
        "resume_id": resume.resume_id,
        "original_name": resume.original_name,
        "stored_path": resume.stored_path,
        "mime_type": resume.mime_type,
        "file_size_bytes": resume.file_size_bytes,
        "uploaded_at": resume.uploaded_at.isoformat() if resume.uploaded_at else None,
        "deleted_at": resume.deleted_at.isoformat() if resume.deleted_at else None,
    }), 200


@resume_bp.post("/upload")
def upload_resume():
    """
    Validate, save, extract text from, and store an uploaded resume.

    Validation order:
      1. Extension check (.pdf / .docx only)
      2. File size check (≤ 5 MB)
      3. MIME type check (must match extension)
      4. Path traversal protection
    """
    if "file" not in request.files:
        return jsonify({"error": "No file provided."}), 400

    file = request.files["file"]
    filename = file.filename or ""

    # 1. Extension check
    if not allowed_extension(filename):
        return jsonify({"error": "Unsupported file type. Upload PDF or DOCX only."}), 400

    # 2. Size check — read first chunk only to avoid loading huge files into memory
    max_size = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024)
    content_length = request.content_length
    if content_length is not None and content_length > max_size:
        return jsonify({"error": "File exceeds the 5 MB limit."}), 413

    file_bytes = file.read()
    if len(file_bytes) > max_size:
        return jsonify({"error": "File exceeds the 5 MB limit."}), 413

    # 3. MIME type check via python-magic (content-based, independent of filename)
    ext = filename.rsplit(".", 1)[1].lower()
    expected_mime = ALLOWED_MIME_TYPES[ext]
    detected_mime = magic.from_buffer(file_bytes, mime=True)

    if detected_mime != expected_mime:
        return jsonify({"error": "File content does not match declared type."}), 400

    # 4. Path traversal protection
    upload_dir = current_app.config["UPLOAD_DIR"]
    safe_name = secure_filename(filename)
    if not safe_name:
        return jsonify({"error": "Invalid file path."}), 400

    candidate_path = os.path.join(upload_dir, safe_name)
    if not is_path_within_upload_dir(candidate_path, upload_dir):
        return jsonify({"error": "Invalid file path."}), 400

    # 5. Save file
    os.makedirs(upload_dir, exist_ok=True)
    with open(candidate_path, "wb") as f:
        f.write(file_bytes)

    # 6. DB insert
    resume = Resume(
        original_name=filename,
        stored_path=candidate_path,
        mime_type=detected_mime,
        file_size_bytes=len(file_bytes),
    )
    db.session.add(resume)
    db.session.flush()  # get resume_id before commit

    # Extract text and store in raw_text
    try:
        from backend.app.services.resume_processor import ResumeProcessor
        raw_text = ResumeProcessor.extract_text(candidate_path, detected_mime)
        resume.raw_text = raw_text
    except Exception as exc:
        current_app.logger.warning("Text extraction failed for resume %s: %s", candidate_path, exc)
        resume.raw_text = None

    db.session.commit()

    return jsonify({
        "resume_id": resume.resume_id,
        "session_token": str(uuid.uuid4()),
    }), 201


@resume_bp.delete("/<int:resume_id>")
def delete_resume(resume_id: int):
    # TODO: Phase 10 — implement file + record deletion
    return {"message": "stub"}, 200
