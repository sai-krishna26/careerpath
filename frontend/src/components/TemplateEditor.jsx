/**
 * TemplateEditor — editable textarea for a job application template.
 *
 * Props:
 *   template  {object}   — { guidance_id, template_type, template_text, last_edited_at }
 *   onSave    {function} — callback(guidance_id, newText) called on blur
 */
import React, { useState } from "react";

const TEMPLATE_LABELS = {
  linkedin_referral: "LinkedIn Referral Message",
  recruiter_cold: "Recruiter Cold Outreach",
  job_application: "Job Application Cover Letter",
  follow_up: "Follow-Up Message",
};

export default function TemplateEditor({ template, onSave }) {
  const [text, setText] = useState(template.template_text || "");
  const [copied, setCopied] = useState(false);

  function handleBlur() {
    if (text !== template.template_text) {
      onSave(template.guidance_id, text);
    }
  }

  function handleCopy() {
    navigator.clipboard.writeText(text);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  const label = TEMPLATE_LABELS[template.template_type] || template.template_type;

  return (
    <div
      data-testid="template-editor"
      style={{
        marginBottom: "1.5rem",
        border: "1px solid #e5e7eb",
        borderRadius: "0.75rem",
        overflow: "hidden",
      }}
    >
      {/* Header */}
      <div
        style={{
          display: "flex",
          justifyContent: "space-between",
          alignItems: "center",
          padding: "0.75rem 1rem",
          backgroundColor: "#f9fafb",
          borderBottom: "1px solid #e5e7eb",
        }}
      >
        <h3 style={{ margin: 0, fontSize: "0.9rem", fontWeight: 600, color: "#374151" }}>
          {label}
        </h3>
        <div style={{ display: "flex", gap: "0.5rem", alignItems: "center" }}>
          {template.last_edited_at && (
            <span style={{ fontSize: "0.75rem", color: "#6b7280" }}>
              Edited {new Date(template.last_edited_at).toLocaleDateString()}
            </span>
          )}
          <button
            onClick={handleCopy}
            style={{
              padding: "0.3rem 0.75rem",
              borderRadius: "0.375rem",
              border: "1px solid #d1d5db",
              backgroundColor: copied ? "#dcfce7" : "#ffffff",
              color: copied ? "#166534" : "#374151",
              cursor: "pointer",
              fontSize: "0.8rem",
              fontWeight: 500,
            }}
          >
            {copied ? "Copied!" : "Copy to clipboard"}
          </button>
        </div>
      </div>

      {/* Editable textarea */}
      <textarea
        value={text}
        onChange={(e) => setText(e.target.value)}
        onBlur={handleBlur}
        rows={10}
        aria-label={label}
        style={{
          display: "block",
          width: "100%",
          padding: "0.9rem 1rem",
          border: "none",
          outline: "none",
          resize: "vertical",
          fontSize: "0.875rem",
          lineHeight: 1.6,
          fontFamily: "inherit",
          color: "#111827",
          boxSizing: "border-box",
        }}
      />
    </div>
  );
}
