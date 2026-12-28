/**
 * EvidenceCard — displays one job description evidence entry for a skill.
 *
 * Props:
 *   evidence {object} — evidence entry with all 8 fields:
 *     evidence_id, company_name, job_title, city, exp_requirement,
 *     exact_skill_text, importance, source_url, collected_at
 */
import React, { useState } from "react";

export default function EvidenceCard({ evidence }) {
  const [expanded, setExpanded] = useState(false);

  return (
    <article
      data-testid="evidence-card"
      style={{
        border: "1px solid #e5e7eb",
        borderRadius: "0.75rem",
        padding: "1.25rem",
        marginBottom: "1rem",
        backgroundColor: "#ffffff",
        boxShadow: "0 1px 3px rgba(0,0,0,0.07)",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", flexWrap: "wrap", gap: "0.5rem" }}>
        <h3 style={{ margin: 0, fontSize: "1rem", fontWeight: 600 }}>
          {evidence.job_title || "Job Title Unknown"}
        </h3>
        {evidence.importance && (
          <span
            style={{
              display: "inline-block",
              padding: "0.15rem 0.6rem",
              borderRadius: "9999px",
              fontSize: "0.75rem",
              fontWeight: 600,
              backgroundColor: evidence.importance === "required" ? "#fee2e2" : "#dbeafe",
              color: evidence.importance === "required" ? "#991b1b" : "#1e40af",
              border: evidence.importance === "required" ? "1px solid #fca5a5" : "1px solid #93c5fd",
            }}
          >
            {evidence.importance}
          </span>
        )}
      </div>

      <p style={{ margin: "0.3rem 0 0.75rem", fontWeight: 500, color: "#374151" }}>
        {evidence.company_name || "Company Unknown"}
      </p>

      <dl
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(140px, 1fr))",
          gap: "0.4rem 1rem",
          margin: 0,
          fontSize: "0.875rem",
          color: "#374151",
        }}
      >
        {evidence.city && (
          <div>
            <dt style={{ color: "#6b7280" }}>City</dt>
            <dd style={{ margin: 0 }}>{evidence.city}</dd>
          </div>
        )}
        {evidence.exp_requirement && (
          <div>
            <dt style={{ color: "#6b7280" }}>Experience</dt>
            <dd style={{ margin: 0 }}>{evidence.exp_requirement}</dd>
          </div>
        )}
        {evidence.collected_at && (
          <div>
            <dt style={{ color: "#6b7280" }}>Collected</dt>
            <dd style={{ margin: 0 }}>{evidence.collected_at}</dd>
          </div>
        )}
      </dl>

      {evidence.exact_skill_text && (
        <blockquote
          style={{
            margin: "0.75rem 0 0",
            padding: "0.6rem 0.9rem",
            backgroundColor: "#f9fafb",
            borderLeft: "3px solid #6366f1",
            borderRadius: "0 0.375rem 0.375rem 0",
            fontSize: "0.875rem",
            color: "#374151",
            fontStyle: "italic",
          }}
        >
          "{evidence.exact_skill_text}"
        </blockquote>
      )}

      {evidence.source_url && (
        <p style={{ margin: "0.75rem 0 0", fontSize: "0.875rem" }}>
          <a href={evidence.source_url} target="_blank" rel="noreferrer">
            View original job posting
          </a>
        </p>
      )}

      {/* Collapsible "How do we know?" section */}
      <div style={{ marginTop: "0.75rem" }}>
        <button
          onClick={() => setExpanded((prev) => !prev)}
          style={{
            background: "none",
            border: "none",
            color: "#6366f1",
            cursor: "pointer",
            fontSize: "0.8rem",
            padding: 0,
            textDecoration: "underline",
          }}
          aria-expanded={expanded}
        >
          {expanded ? "Hide" : "How do we know?"}
        </button>
        {expanded && (
          <p
            style={{
              marginTop: "0.5rem",
              padding: "0.6rem 0.9rem",
              backgroundColor: "#f0f9ff",
              borderRadius: "0.375rem",
              fontSize: "0.8125rem",
              color: "#0c4a6e",
              lineHeight: 1.6,
            }}
          >
            This evidence was collected from real job descriptions published on approved job platforms.
            Each entry shows the exact text from the job description.
          </p>
        )}
      </div>
    </article>
  );
}
