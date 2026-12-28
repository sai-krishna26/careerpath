/**
 * GuidancePage — Stage 9: Job application and recruiter outreach templates.
 *
 * On mount: GET /api/guidance/templates/{profile_id}
 * Renders TemplateEditor for each of the 4 templates.
 * On save: PUT /api/guidance/template/{guidance_id} with new text.
 */
import React, { useEffect, useState } from "react";

import TemplateEditor from "../components/TemplateEditor.jsx";
import { useCandidate } from "../context/CandidateContext.jsx";
import api from "../services/api.js";

export default function GuidancePage() {
  const { profile_id } = useCandidate();
  const [templates, setTemplates] = useState([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!profile_id) return;

    setLoading(true);
    setError(null);
    api
      .get(`/api/guidance/templates/${profile_id}`)
      .then((res) => setTemplates(res.data))
      .catch((err) => setError(err.userMessage || "Failed to load templates."))
      .finally(() => setLoading(false));
  }, [profile_id]);

  function handleSave(guidanceId, newText) {
    api
      .put(`/api/guidance/template/${guidanceId}`, { template_text: newText })
      .then((res) => {
        setTemplates((prev) =>
          prev.map((t) =>
            t.guidance_id === guidanceId
              ? { ...t, template_text: res.data.template_text, last_edited_at: res.data.last_edited_at }
              : t
          )
        );
      })
      .catch(() => {
        // Silently fail on save error — the user can try again
      });
  }

  if (!profile_id) {
    return (
      <div style={{ maxWidth: "860px", margin: "2rem auto", padding: "0 1rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Application Guidance</h1>
        <p style={{ color: "#6b7280" }}>Please upload your resume first.</p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: "860px", margin: "0 auto", padding: "2rem 1rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.35rem" }}>
        Application Guidance
      </h1>
      <p style={{ color: "#6b7280", marginTop: 0, marginBottom: "1.5rem" }}>
        Ready-to-send templates for LinkedIn outreach, recruiter messages, job applications, and follow-ups.
        Click inside any template to edit, then click outside to save.
      </p>

      {loading && <p style={{ color: "#6b7280" }}>Loading templates…</p>}
      {error && <p style={{ color: "#dc2626" }}>{error}</p>}

      {!loading && !error && templates.length > 0 && (
        <section style={{ marginBottom: "2.5rem" }}>
          <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "1rem" }}>
            Your Templates
          </h2>
          {templates.map((template) => (
            <TemplateEditor
              key={template.guidance_id}
              template={template}
              onSave={handleSave}
            />
          ))}
        </section>
      )}

      {/* Written guidance section — static */}
      <section
        style={{
          backgroundColor: "#f9fafb",
          border: "1px solid #e5e7eb",
          borderRadius: "0.75rem",
          padding: "1.25rem 1.5rem",
        }}
      >
        <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "1rem" }}>
          How to Approach Your Job Search
        </h2>

        <ol style={{ margin: 0, paddingLeft: "1.25rem", lineHeight: 1.8, color: "#374151", fontSize: "0.875rem" }}>
          <li>
            <strong>Identify target companies.</strong> Search for companies on LinkedIn, Naukri, or Wellfound that have recently hired for your target role. Filter by location and company size.
          </li>
          <li>
            <strong>Find the right recruiter.</strong> On LinkedIn, search for HR, Talent Acquisition, or Recruiter at your target company. Look for recent activity — people who post job openings are more likely to respond.
          </li>
          <li>
            <strong>Request a referral.</strong> Send the LinkedIn Referral template to employees (not recruiters) who work in similar roles. Keep it brief. Mention one specific thing about their work that makes you reach out to them.
          </li>
          <li>
            <strong>Apply directly.</strong> Use the Job Application template as a base for your cover letter. Customise the first paragraph with a specific detail about the role or company.
          </li>
          <li>
            <strong>Follow up once.</strong> If you don't hear back after 7–10 days, send the Follow-Up template exactly once. Don't send multiple follow-ups.
          </li>
        </ol>
      </section>
    </div>
  );
}
