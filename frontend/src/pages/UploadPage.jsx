/**
 * UploadPage — Stage 1: Resume file upload.
 *
 * On successful upload, calls POST /api/profile/extract, stores both IDs
 * in CandidateContext, and navigates to /profile.
 */
import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import FileUploader from "../components/FileUploader";
import { useCandidate } from "../context/CandidateContext";
import api from "../services/api";

export default function UploadPage() {
  const [errorMessage, setErrorMessage] = useState(null);
  const [isExtracting, setIsExtracting] = useState(false);
  const { setResumeId, setProfileId } = useCandidate();
  const navigate = useNavigate();

  async function handleUploadSuccess(resumeId) {
    setErrorMessage(null);
    setResumeId(resumeId);
    setIsExtracting(true);

    try {
      const response = await api.post("/api/profile/extract", { resume_id: resumeId });
      const profileId = response.data.profile_id;
      setProfileId(profileId);
      navigate("/profile");
    } catch (err) {
      setErrorMessage(err.userMessage || "Profile extraction failed. Please try again.");
    } finally {
      setIsExtracting(false);
    }
  }

  function handleUploadError(message) {
    setErrorMessage(message);
  }

  return (
    <div style={{ maxWidth: "600px", margin: "3rem auto", padding: "0 1.25rem" }}>
      {/* Hero */}
      <div style={{
        background: "linear-gradient(135deg, #1e1b4b 0%, #0f766e 100%)",
        borderRadius: "1rem",
        padding: "2rem 2rem 1.5rem",
        marginBottom: "2rem",
        color: "#ffffff",
      }}>
        <h1 style={{ fontSize: "1.75rem", fontWeight: 800, margin: "0 0 0.4rem" }}>
          CareerPath
        </h1>
        <p style={{ margin: 0, opacity: 0.85, fontSize: "0.95rem" }}>
          Upload your resume and get personalised career path recommendations,
          skill gap analysis, and a learning roadmap — all locally, all private.
        </p>
      </div>

      <h2 style={{ fontSize: "1.15rem", fontWeight: 700, color: "#1e1b4b", marginBottom: "0.4rem" }}>
        Upload Your Resume
      </h2>
      <p style={{ color: "#6b7280", marginBottom: "1.25rem", fontSize: "0.875rem" }}>
        PDF or DOCX only · Max 5 MB · Your file never leaves this machine.
      </p>

      {errorMessage && (
        <div
          role="alert"
          style={{
            backgroundColor: "#fef2f2",
            border: "1px solid #fca5a5",
            borderRadius: "0.375rem",
            padding: "0.75rem 1rem",
            marginBottom: "1rem",
            color: "#b91c1c",
            fontSize: "0.875rem",
          }}
        >
          {errorMessage}
        </div>
      )}

      {isExtracting ? (
        <div
          style={{
            textAlign: "center",
            padding: "2rem",
            border: "1px solid #e5e7eb",
            borderRadius: "0.5rem",
            backgroundColor: "#f9fafb",
          }}
        >
          <div
            role="status"
            aria-label="Extracting profile"
            style={{
              width: "2rem",
              height: "2rem",
              border: "3px solid #e5e7eb",
              borderTopColor: "#4f46e5",
              borderRadius: "50%",
              animation: "spin 0.8s linear infinite",
              margin: "0 auto 0.75rem",
            }}
          />
          <p style={{ color: "#6b7280", margin: 0 }}>Analysing your resume…</p>
          <style>{`@keyframes spin { to { transform: rotate(360deg); } }`}</style>
        </div>
      ) : (
        <FileUploader onSuccess={handleUploadSuccess} onError={handleUploadError} />
      )}
    </div>
  );
}
