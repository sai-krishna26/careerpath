/**
 * RecommendationsPage — Stage 3: Career path recommendations.
 *
 * Fetches 3–5 career recommendations for the current candidate profile,
 * displays them as cards, and lets the candidate select a career path.
 */
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import api from "../services/api.js";
import { useCandidate } from "../context/CandidateContext.jsx";
import DisclaimerBanner from "../components/DisclaimerBanner.jsx";

// ---------------------------------------------------------------------------
// Loading skeleton card
// ---------------------------------------------------------------------------
function SkeletonCard() {
  return (
    <div
      style={{
        border: "1px solid #e5e7eb",
        borderRadius: "0.75rem",
        padding: "1.25rem",
        marginBottom: "1rem",
        backgroundColor: "#f9fafb",
        animation: "pulse 1.5s ease-in-out infinite",
      }}
    >
      <div
        style={{
          height: "1.25rem",
          backgroundColor: "#e5e7eb",
          borderRadius: "0.25rem",
          marginBottom: "0.75rem",
          width: "60%",
        }}
      />
      <div
        style={{
          height: "1rem",
          backgroundColor: "#e5e7eb",
          borderRadius: "0.25rem",
          marginBottom: "0.5rem",
          width: "30%",
        }}
      />
      <div
        style={{
          height: "0.875rem",
          backgroundColor: "#e5e7eb",
          borderRadius: "0.25rem",
          width: "80%",
        }}
      />
    </div>
  );
}

// ---------------------------------------------------------------------------
// Recommendation card
// ---------------------------------------------------------------------------
function RecommendationCard({ rec, onSelect, isSelecting, selectError }) {
  return (
    <div
      style={{
        border: "1px solid #d1d5db",
        borderRadius: "0.75rem",
        padding: "1.5rem",
        marginBottom: "1rem",
        backgroundColor: "#ffffff",
        boxShadow: "0 1px 3px rgba(0,0,0,0.07)",
      }}
    >
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "flex-start",
          flexWrap: "wrap",
          gap: "0.5rem",
        }}
      >
        <span
          style={{ fontWeight: "700", fontSize: "1.1rem", color: "#111827" }}
        >
          {rec.role_name}
        </span>
        <span
          style={{
            fontWeight: "600",
            fontSize: "1rem",
            color: rec.alignment_pct >= 50 ? "#15803d" : "#b45309",
            backgroundColor: rec.alignment_pct >= 50 ? "#dcfce7" : "#fef3c7",
            padding: "0.2rem 0.6rem",
            borderRadius: "9999px",
          }}
        >
          {rec.alignment_pct}% alignment
        </span>
      </div>
      <p
        style={{
          marginTop: "0.75rem",
          marginBottom: "1rem",
          color: "#4b5563",
          fontSize: "0.9rem",
          lineHeight: 1.5,
        }}
      >
        {rec.reason_text}
      </p>
      <button
        onClick={() => onSelect(rec.role_id)}
        disabled={isSelecting}
        style={{
          padding: "0.5rem 1.25rem",
          backgroundColor: isSelecting ? "#9ca3af" : "#2563eb",
          color: "#ffffff",
          border: "none",
          borderRadius: "0.5rem",
          cursor: isSelecting ? "not-allowed" : "pointer",
          fontWeight: "600",
          fontSize: "0.9rem",
          transition: "background-color 0.15s",
        }}
      >
        {isSelecting ? "Selecting…" : "Select this path →"}
      </button>
      {selectError && (
        <p
          style={{
            marginTop: "0.5rem",
            color: "#dc2626",
            fontSize: "0.85rem",
          }}
        >
          {selectError}
        </p>
      )}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page
// ---------------------------------------------------------------------------
export default function RecommendationsPage() {
  const { profile_id, setRoleId } = useCandidate();
  const navigate = useNavigate();

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [disclaimer, setDisclaimer] = useState("");
  const [recommendations, setRecommendations] = useState([]);
  const [selectingRoleId, setSelectingRoleId] = useState(null);
  const [selectErrors, setSelectErrors] = useState({});

  // Fetch recommendations on mount
  useEffect(() => {
    if (!profile_id) {
      setError("No profile found. Please upload your resume first.");
      setLoading(false);
      return;
    }

    api
      .get(`/api/career/recommendations/${profile_id}`)
      .then((res) => {
        const recs = (res.data.recommendations || []).slice().sort(
          (a, b) => b.alignment_pct - a.alignment_pct
        );
        setRecommendations(recs);
        setDisclaimer(res.data.disclaimer || "");
      })
      .catch((err) => {
        setError(err.userMessage || "Failed to load recommendations.");
      })
      .finally(() => {
        setLoading(false);
      });
  }, [profile_id]);

  const handleSelect = (role_id) => {
    setSelectingRoleId(role_id);
    setSelectErrors((prev) => ({ ...prev, [role_id]: null }));

    api
      .post("/api/career/select", { profile_id, role_id })
      .then(() => {
        setRoleId(role_id);
        navigate("/match");
      })
      .catch((err) => {
        setSelectErrors((prev) => ({
          ...prev,
          [role_id]: err.userMessage || "Selection failed. Please try again.",
        }));
      })
      .finally(() => {
        setSelectingRoleId(null);
      });
  };

  return (
    <div
      style={{
        maxWidth: "700px",
        margin: "2rem auto",
        padding: "0 1rem",
        fontFamily: "system-ui, sans-serif",
      }}
    >
      <h1 style={{ fontSize: "1.75rem", fontWeight: "700", color: "#111827" }}>
        Career Path Recommendations
      </h1>
      <p style={{ color: "#6b7280", marginBottom: "1.5rem" }}>
        Based on your skills and qualifications, here are your best-matched
        career paths.
      </p>

      {disclaimer && (
        <div style={{ marginBottom: "1.5rem" }}>
          <DisclaimerBanner message={disclaimer} />
        </div>
      )}

      {loading && (
        <>
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
        </>
      )}

      {!loading && error && (
        <div
          style={{
            padding: "1rem",
            backgroundColor: "#fee2e2",
            border: "1px solid #fca5a5",
            borderRadius: "0.5rem",
            color: "#991b1b",
          }}
        >
          {error}
        </div>
      )}

      {!loading && !error && recommendations.length === 0 && (
        <p style={{ color: "#6b7280" }}>No recommendations available.</p>
      )}

      {!loading &&
        !error &&
        recommendations.map((rec) => (
          <RecommendationCard
            key={rec.role_id}
            rec={rec}
            onSelect={handleSelect}
            isSelecting={selectingRoleId === rec.role_id}
            selectError={selectErrors[rec.role_id]}
          />
        ))}
    </div>
  );
}
