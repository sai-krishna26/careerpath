/**
 * JobCard — one job listing with the fields a candidate needs to verify it.
 *
 * Props:
 *   job {object} — listing from GET /api/jobs
 */
import React from "react";

const LABEL_STYLES = {
  Verified: { backgroundColor: "#dcfce7", color: "#166534", border: "1px solid #86efac" },
  Unverified: { backgroundColor: "#fef9c3", color: "#713f12", border: "1px solid #fde047" },
  Stale: { backgroundColor: "#f3f4f6", color: "#374151", border: "1px solid #d1d5db" },
};

export default function JobCard({ job }) {
  const labelStyle = LABEL_STYLES[job.verification_label] ?? LABEL_STYLES.Unverified;
  const experience =
    job.exp_required_max != null
      ? `${job.exp_required_min}–${job.exp_required_max} years`
      : `${job.exp_required_min} years`;

  return (
    <article
      data-testid="job-card"
      style={{
        border: "1px solid #d1d5db",
        borderRadius: "0.75rem",
        padding: "1.25rem",
        marginBottom: "1rem",
        backgroundColor: "#ffffff",
        boxShadow: "0 1px 3px rgba(0,0,0,0.07)",
      }}
    >
      <div style={{ display: "flex", justifyContent: "space-between", gap: "0.75rem", flexWrap: "wrap" }}>
        <h2 style={{ fontSize: "1.05rem", margin: 0 }}>{job.job_title}</h2>
        <span
          data-testid="verification-label"
          style={{
            display: "inline-block",
            padding: "0.15rem 0.6rem",
            borderRadius: "9999px",
            fontSize: "0.75rem",
            fontWeight: 600,
            ...labelStyle,
          }}
        >
          {job.verification_label}
        </span>
      </div>
      <p style={{ margin: "0.4rem 0 0.75rem", color: "#111827", fontWeight: 600 }}>{job.company_name}</p>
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
        <div>
          <dt style={{ color: "#6b7280" }}>Location</dt>
          <dd style={{ margin: 0 }}>{job.city}</dd>
        </div>
        <div>
          <dt style={{ color: "#6b7280" }}>Work mode</dt>
          <dd style={{ margin: 0 }}>{job.work_mode}</dd>
        </div>
        <div>
          <dt style={{ color: "#6b7280" }}>Experience</dt>
          <dd style={{ margin: 0 }}>{experience}</dd>
        </div>
        <div>
          <dt style={{ color: "#6b7280" }}>Qualification</dt>
          <dd style={{ margin: 0 }}>{job.qual_requirement}</dd>
        </div>
        <div>
          <dt style={{ color: "#6b7280" }}>Source</dt>
          <dd style={{ margin: 0 }}>{job.source_name}</dd>
        </div>
      </dl>
      {job.source_url && (
        <p style={{ margin: "0.9rem 0 0" }}>
          <a href={job.source_url} target="_blank" rel="noreferrer">
            Open listing on {job.source_name}
          </a>
        </p>
      )}
    </article>
  );
}
