/**
 * MatchAnalysisPage — Stage 4: Resume-to-role alignment breakdown.
 *
 * Fetches GET /api/match/{profile_id}/{role_id} on mount and renders:
 *   - AlignmentGauge (overall score)
 *   - Scoring weights breakdown
 *   - DisclaimerBanner
 *   - SkillTag lists: Exact Match / Related Match / Missing
 *   - Education classification badge
 *   - "View Learning Roadmap" link for missing skills
 */
import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";

import AlignmentGauge from "../components/AlignmentGauge";
import SkillTag from "../components/SkillTag";
import DisclaimerBanner from "../components/DisclaimerBanner";
import { useCandidate } from "../context/CandidateContext";
import api from "../services/api";

// ---------------------------------------------------------------------------
// Helpers
// ---------------------------------------------------------------------------

const EDU_BADGE_COLORS = {
  Meets: { backgroundColor: "#dcfce7", color: "#166534", border: "1px solid #86efac" },
  "Partially Meets": { backgroundColor: "#fef9c3", color: "#713f12", border: "1px solid #fde047" },
  "Does Not Meet": { backgroundColor: "#fee2e2", color: "#991b1b", border: "1px solid #fca5a5" },
};

function EducationBadge({ classification }) {
  const style = EDU_BADGE_COLORS[classification] ?? EDU_BADGE_COLORS["Does Not Meet"];
  return (
    <span
      style={{
        display: "inline-block",
        padding: "0.25rem 0.75rem",
        borderRadius: "9999px",
        fontSize: "0.875rem",
        fontWeight: 600,
        ...style,
      }}
    >
      {classification}
    </span>
  );
}

function SkillGroup({ title, skills, matchType }) {
  if (!skills || skills.length === 0) return null;
  return (
    <div style={{ marginBottom: "1rem" }}>
      <h3 style={{ fontSize: "0.9rem", fontWeight: 600, marginBottom: "0.4rem", color: "#374151" }}>
        {title} ({skills.length})
      </h3>
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.4rem" }}>
        {skills.map((s) => (
          <SkillTag key={s.skill_id} skillName={s.skill_name} matchType={matchType} />
        ))}
      </div>
    </div>
  );
}

function LoadingSkeleton() {
  const bar = (w, h = "1rem") => (
    <div
      style={{
        width: w,
        height: h,
        backgroundColor: "#e5e7eb",
        borderRadius: "0.25rem",
        marginBottom: "0.5rem",
        animation: "pulse 1.5s ease-in-out infinite",
      }}
    />
  );
  return (
    <div style={{ padding: "2rem" }}>
      {bar("12rem", "12rem")}
      {bar("20rem")}
      {bar("16rem")}
      {bar("24rem")}
    </div>
  );
}

// ---------------------------------------------------------------------------
// Page component
// ---------------------------------------------------------------------------

export default function MatchAnalysisPage() {
  const { profile_id, role_id } = useCandidate();
  const navigate = useNavigate();

  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!profile_id || !role_id) return;

    setLoading(true);
    setError(null);

    api
      .get(`/api/match/${profile_id}/${role_id}`)
      .then((res) => setData(res.data))
      .catch((err) => setError(err.userMessage || "Failed to load match analysis."))
      .finally(() => setLoading(false));
  }, [profile_id, role_id]);

  // Guard: no role selected yet
  if (!role_id) {
    return (
      <div style={{ padding: "2rem", textAlign: "center", color: "#6b7280" }}>
        <p>Please select a career path first.</p>
      </div>
    );
  }

  if (loading) return <LoadingSkeleton />;

  if (error) {
    return (
      <div style={{ padding: "2rem", color: "#dc2626" }}>
        <p>{error}</p>
      </div>
    );
  }

  if (!data) return null;

  // Split skill_details into three groups
  const exactMatch = (data.skill_details || []).filter((s) => s.match_type === "Exact Match");
  const relatedMatch = (data.skill_details || []).filter((s) => s.match_type === "Related Match");
  const missing = (data.skill_details || []).filter((s) => s.match_type === "Missing");

  return (
    <div style={{ maxWidth: "760px", margin: "0 auto", padding: "2rem 1rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.25rem" }}>
        Match Analysis
      </h1>
      {data.role_name && (
        <p style={{ color: "#6b7280", marginBottom: "1.5rem" }}>
          Target Role: <strong>{data.role_name}</strong>
        </p>
      )}

      {/* 1. Alignment gauge */}
      <div style={{ display: "flex", alignItems: "center", gap: "2rem", marginBottom: "1.5rem" }}>
        <AlignmentGauge score={data.overall_score} />
        <div>
          <p style={{ fontSize: "0.9rem", color: "#374151", lineHeight: 1.8 }}>
            <strong>Scoring weights:</strong>
          </p>
          <p style={{ fontSize: "0.875rem", color: "#6b7280" }}>
            Required Skills (60%) · Preferred Skills (20%) · Project Evidence (15%) · Education (5%)
          </p>
        </div>
      </div>

      {/* 2. Disclaimer */}
      <div style={{ marginBottom: "1.5rem" }}>
        <DisclaimerBanner message={data.disclaimer} />
      </div>

      {/* 3. Skill tag lists */}
      <div style={{ marginBottom: "1.5rem" }}>
        <SkillGroup title="Exact Match" skills={exactMatch} matchType="Exact Match" />
        <SkillGroup title="Related Match" skills={relatedMatch} matchType="Related Match" />
        <SkillGroup title="Missing" skills={missing} matchType="Missing" />
      </div>

      {/* 4. Project evidence */}
      <div style={{ marginBottom: "1.5rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 600, marginBottom: "0.5rem" }}>
          Project evidence
        </h2>
        {(data.project_evidence || []).length === 0 ? (
          <p style={{ color: "#6b7280", fontSize: "0.9rem", margin: 0 }}>
            No project descriptions matched the required skills for this role.
          </p>
        ) : (
          <ul style={{ margin: 0, paddingLeft: "1.1rem", color: "#374151" }}>
            {data.project_evidence.map((item) => (
              <li key={`${item.skill_name}-${item.project_title}`} style={{ marginBottom: "0.5rem" }}>
                <strong>{item.skill_name}</strong> appears in {item.project_title}
                {item.excerpt ? `: ${item.excerpt}` : ""}
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* 5. Education classification */}
      {data.education_classification && (
        <div style={{ marginBottom: "1.5rem" }}>
          <span style={{ fontSize: "0.9rem", color: "#374151", fontWeight: 600, marginRight: "0.5rem" }}>
            Education:
          </span>
          <EducationBadge classification={data.education_classification} />
        </div>
      )}

      {/* 6. Next steps */}
      <div style={{ display: "flex", flexWrap: "wrap", gap: "0.75rem" }}>
        <button
          onClick={() => navigate("/jobs")}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.6rem 1.2rem",
            backgroundColor: "#ffffff",
            color: "#1d4ed8",
            border: "1px solid #93c5fd",
            borderRadius: "0.5rem",
            fontSize: "0.9rem",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          Explore job openings
        </button>
      {missing.length > 0 && (
        <button
          onClick={() => navigate("/roadmap")}
          style={{
            display: "inline-flex",
            alignItems: "center",
            gap: "0.4rem",
            padding: "0.6rem 1.2rem",
            backgroundColor: "#2563eb",
            color: "#ffffff",
            border: "none",
            borderRadius: "0.5rem",
            fontSize: "0.9rem",
            fontWeight: 600,
            cursor: "pointer",
          }}
        >
          View Learning Roadmap for Missing Skills →
        </button>
      )}
      </div>
    </div>
  );
}
