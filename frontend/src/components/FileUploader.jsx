/**
 * FileUploader — drag-and-drop zone plus fallback file picker.
 *
 * Props:
 *   onSuccess(resume_id) — called with the resume_id after a successful upload
 *   onError(message)     — called with a user-facing error string on failure
 */
import React, { useRef, useState } from "react";
import api from "../services/api";

const ACCEPTED_TYPES = [
  "application/pdf",
  "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
];
const ACCEPTED_EXTENSIONS = [".pdf", ".docx"];

export default function FileUploader({ onSuccess, onError }) {
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const inputRef = useRef(null);

  function handleDragOver(e) {
    e.preventDefault();
    setIsDragging(true);
  }

  function handleDragLeave(e) {
    e.preventDefault();
    setIsDragging(false);
  }

  function handleDrop(e) {
    e.preventDefault();
    setIsDragging(false);
    const file = e.dataTransfer.files[0];
    if (file) uploadFile(file);
  }

  function handleFileChange(e) {
    const file = e.target.files[0];
    if (file) uploadFile(file);
    // Reset so the same file can be re-selected after an error
    e.target.value = "";
  }

  async function uploadFile(file) {
    setIsUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", file);
      const response = await api.post("/api/resume/upload", formData, {
        headers: { "Content-Type": "multipart/form-data" },
      });
      onSuccess(response.data.resume_id);
    } catch (err) {
      onError(err.userMessage || "Upload failed. Please try again.");
    } finally {
      setIsUploading(false);
    }
  }

  const dropZoneStyle = {
    border: `2px dashed ${isDragging ? "#4f46e5" : "#d1d5db"}`,
    borderRadius: "0.5rem",
    padding: "2.5rem",
    textAlign: "center",
    backgroundColor: isDragging ? "#eef2ff" : "#f9fafb",
    cursor: "pointer",
    transition: "border-color 0.2s, background-color 0.2s",
  };

  return (
    <div>
      <div
        style={dropZoneStyle}
        onDragOver={handleDragOver}
        onDragLeave={handleDragLeave}
        onDrop={handleDrop}
        onClick={() => !isUploading && inputRef.current?.click()}
        aria-label="Drop zone for resume upload"
      >
        {isUploading ? (
          <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: "0.75rem" }}>
            <div
              role="status"
              aria-label="Uploading"
              style={{
                width: "2rem",
                height: "2rem",
                border: "3px solid #e5e7eb",
                borderTopColor: "#4f46e5",
                borderRadius: "50%",
                animation: "spin 0.8s linear infinite",
              }}
            />
            <p style={{ color: "#6b7280", margin: 0 }}>Uploading your resume…</p>
          </div>
        ) : (
          <>
            <p style={{ fontSize: "1rem", fontWeight: 600, color: "#111827", margin: "0 0 0.5rem" }}>
              Drag &amp; drop your resume here
            </p>
            <p style={{ color: "#6b7280", fontSize: "0.875rem", margin: "0 0 1rem" }}>
              or click to browse
            </p>
            <p style={{ color: "#9ca3af", fontSize: "0.75rem", margin: 0 }}>
              Accepted formats: PDF, DOCX &nbsp;·&nbsp; Max size: 5 MB
            </p>
          </>
        )}
      </div>

      <input
        ref={inputRef}
        type="file"
        accept={ACCEPTED_EXTENSIONS.join(",")}
        style={{ display: "none" }}
        onChange={handleFileChange}
        disabled={isUploading}
        aria-hidden="true"
      />

      {/* Spinner keyframe — injected once */}
      <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
    </div>
  );
}
