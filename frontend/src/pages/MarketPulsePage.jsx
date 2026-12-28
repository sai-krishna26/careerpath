/**
 * MarketPulsePage — Stage 7: Current job market activity and layoff announcements.
 *
 * On mount: GET /api/pulse/{role_id} from useCandidate().
 * Shows posting counts, active openings, and a layoff table.
 */
import React, { useEffect, useState } from "react";

import { useCandidate } from "../context/CandidateContext.jsx";
import api from "../services/api.js";

const CONFIDENCE_STYLES = {
  High: { backgroundColor: "#fee2e2", color: "#991b1b", border: "1px solid #fca5a5" },
  Medium: { backgroundColor: "#fef9c3", color: "#713f12", border: "1px solid #fde047" },
  Low: { backgroundColor: "#f3f4f6", color: "#374151", border: "1px solid #d1d5db" },
};

function ConfidenceBadge({ confidence }) {
  const style = CONFIDENCE_STYLES[confidence] ?? CONFIDENCE_STYLES.Low;
  return (
    <span
      style={{
        display: "inline-block",
        padding: "0.15rem 0.6rem",
        borderRadius: "9999px",
        fontSize: "0.75rem",
        fontWeight: 600,
        ...style,
      }}
    >
      {confidence}
    </span>
  );
}

export default function MarketPulsePage() {
  const { role_id } = useCandidate();
  const [pulse, setPulse] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!role_id) return;

    setLoading(true);
    setError(null);
    api
      .get(`/api/pulse/${role_id}`)
      .then((res) => setPulse(res.data))
      .catch((err) => setError(err.userMessage || "Failed to load market pulse."))
      .finally(() => setLoading(false));
  }, [role_id]);

  if (!role_id) {
    return (
      <div style={{ maxWidth: "860px", margin: "2rem auto", padding: "0 1rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Market Pulse</h1>
        <p style={{ color: "#6b7280" }}>Please select a career path first.</p>
      </div>
    );
  }

  return (
    <div style={{ maxWidth: "860px", margin: "0 auto", padding: "2rem 1rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.35rem" }}>
        Market Pulse
      </h1>
      <p style={{ color: "#6b7280", marginTop: 0, marginBottom: "1.5rem" }}>
        Current hiring activity and recent layoff announcements for your target role.
      </p>

      {loading && <p style={{ color: "#6b7280" }}>Loading market data…</p>}
      {error && <p style={{ color: "#dc2626" }}>{error}</p>}

      {pulse && (
        <>
          <section
            style={{
              display: "grid",
              gridTemplateColumns: "repeat(auto-fit, minmax(200px, 1fr))",
              gap: "1rem",
              marginBottom: "2rem",
            }}
          >
            <div
              style={{
                border: "1px solid #e5e7eb",
                borderRadius: "0.75rem",
                padding: "1.25rem",
                backgroundColor: "#f0f9ff",
                textAlign: "center",
              }}
            >
              <div style={{ fontSize: "2rem", fontWeight: 700, color: "#0369a1" }}>
                {pulse.new_postings_24h}
              </div>
              <div style={{ color: "#374151", marginTop: "0.25rem", fontSize: "0.875rem" }}>
                New postings in the last 24 hours
              </div>
            </div>
            <div
              style={{
                border: "1px solid #e5e7eb",
                borderRadius: "0.75rem",
                padding: "1.25rem",
                backgroundColor: "#f0fdf4",
                textAlign: "center",
              }}
            >
              <div style={{ fontSize: "2rem", fontWeight: 700, color: "#15803d" }}>
                {pulse.active_openings}
              </div>
              <div style={{ color: "#374151", marginTop: "0.25rem", fontSize: "0.875rem" }}>
                Active openings (non-stale)
              </div>
            </div>
          </section>

          {pulse.last_refresh && (
            <p style={{ color: "#6b7280", fontSize: "0.8rem", marginBottom: "1.5rem" }}>
              Data last refreshed: {pulse.last_refresh}
            </p>
          )}

          <section>
            <h2 style={{ fontSize: "1.1rem", fontWeight: 600, marginBottom: "0.75rem" }}>
              Recent Layoff Announcements (Past 90 Days)
            </h2>

            {pulse.layoff_notice && (
              <p style={{ color: "#6b7280" }}>{pulse.layoff_notice}</p>
            )}

            {pulse.layoffs && pulse.layoffs.length > 0 && (
              <div style={{ overflowX: "auto" }}>
                <table
                  style={{
                    width: "100%",
                    borderCollapse: "collapse",
                    fontSize: "0.875rem",
                  }}
                >
                  <thead>
                    <tr style={{ backgroundColor: "#f9fafb", textAlign: "left" }}>
                      <th style={{ padding: "0.6rem 0.75rem", borderBottom: "1px solid #e5e7eb", fontWeight: 600 }}>Company</th>
                      <th style={{ padding: "0.6rem 0.75rem", borderBottom: "1px solid #e5e7eb", fontWeight: 600 }}>Date</th>
                      <th style={{ padding: "0.6rem 0.75rem", borderBottom: "1px solid #e5e7eb", fontWeight: 600 }}>Roles Affected</th>
                      <th style={{ padding: "0.6rem 0.75rem", borderBottom: "1px solid #e5e7eb", fontWeight: 600 }}>Scope</th>
                      <th style={{ padding: "0.6rem 0.75rem", borderBottom: "1px solid #e5e7eb", fontWeight: 600 }}>Source</th>
                      <th style={{ padding: "0.6rem 0.75rem", borderBottom: "1px solid #e5e7eb", fontWeight: 600 }}>Confidence</th>
                    </tr>
                  </thead>
                  <tbody>
                    {pulse.layoffs.map((layoff) => (
                      <tr key={layoff.layoff_id} style={{ borderBottom: "1px solid #e5e7eb" }}>
                        <td style={{ padding: "0.6rem 0.75rem" }}>{layoff.company_name}</td>
                        <td style={{ padding: "0.6rem 0.75rem" }}>{layoff.announced_date}</td>
                        <td style={{ padding: "0.6rem 0.75rem" }}>
                          {layoff.roles_affected != null ? layoff.roles_affected.toLocaleString() : "—"}
                        </td>
                        <td style={{ padding: "0.6rem 0.75rem" }}>{layoff.scope_desc || "—"}</td>
                        <td style={{ padding: "0.6rem 0.75rem" }}>
                          {layoff.source_url ? (
                            <a href={layoff.source_url} target="_blank" rel="noreferrer">
                              Source
                            </a>
                          ) : (
                            "—"
                          )}
                        </td>
                        <td style={{ padding: "0.6rem 0.75rem" }}>
                          <ConfidenceBadge confidence={layoff.confidence} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </div>
  );
}
