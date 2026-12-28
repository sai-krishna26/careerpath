/**
 * EvidencePage — Stage 6: Job description evidence cards per missing skill.
 *
 * Gets missing skills from location state or re-fetches match analysis.
 * Fetches evidence per skill from GET /api/evidence/skill/{skill_id}.
 */
import React, { useEffect, useState } from "react";
import { useLocation } from "react-router-dom";

import EvidenceCard from "../components/EvidenceCard.jsx";
import { useCandidate } from "../context/CandidateContext.jsx";
import api from "../services/api.js";

export default function EvidencePage() {
  const { profile_id, role_id } = useCandidate();
  const location = useLocation();

  // Missing skills can come from navigation state (passed from MatchAnalysisPage)
  // or we re-fetch from the match analysis endpoint
  const [missingSkills, setMissingSkills] = useState(
    location.state?.missing_skills || null
  );
  const [evidenceBySkill, setEvidenceBySkill] = useState({});
  const [loadingSkills, setLoadingSkills] = useState({});
  const [fetchingSkillList, setFetchingSkillList] = useState(false);
  const [pageError, setPageError] = useState(null);

  // If we don't have missing skills from state, fetch match analysis
  useEffect(() => {
    if (missingSkills !== null) return;
    if (!profile_id || !role_id) return;

    setFetchingSkillList(true);
    api
      .get(`/api/match/${profile_id}/${role_id}`)
      .then((res) => {
        const ms = res.data.missing_skills || [];
        setMissingSkills(ms);
      })
      .catch((err) => {
        setPageError(err.userMessage || "Failed to load skill analysis.");
        setMissingSkills([]);
      })
      .finally(() => setFetchingSkillList(false));
  }, [profile_id, role_id, missingSkills]);

  // Fetch evidence for each missing skill
  useEffect(() => {
    if (!missingSkills || missingSkills.length === 0) return;

    for (const skill of missingSkills) {
      const sid = skill.skill_id;
      if (sid in evidenceBySkill || loadingSkills[sid]) continue;

      setLoadingSkills((prev) => ({ ...prev, [sid]: true }));
      api
        .get(`/api/evidence/skill/${sid}`)
        .then((res) => {
          setEvidenceBySkill((prev) => ({ ...prev, [sid]: res.data }));
        })
        .catch(() => {
          setEvidenceBySkill((prev) => ({
            ...prev,
            [sid]: { evidence: [], notice: "Failed to load evidence for this skill." },
          }));
        })
        .finally(() => {
          setLoadingSkills((prev) => ({ ...prev, [sid]: false }));
        });
    }
  }, [missingSkills]);

  if (!profile_id || !role_id) {
    return (
      <div style={{ maxWidth: "860px", margin: "2rem auto", padding: "0 1rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Skill Evidence</h1>
        <p style={{ color: "#6b7280" }}>Please select a career path first.</p>
      </div>
    );
  }

  if (fetchingSkillList) {
    return (
      <div style={{ maxWidth: "860px", margin: "2rem auto", padding: "0 1rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Skill Evidence</h1>
        <p style={{ color: "#6b7280" }}>Loading skill analysis…</p>
      </div>
    );
  }

  if (pageError) {
    return (
      <div style={{ maxWidth: "860px", margin: "2rem auto", padding: "0 1rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Skill Evidence</h1>
        <p style={{ color: "#dc2626" }}>{pageError}</p>
      </div>
    );
  }

  const skills = missingSkills || [];

  return (
    <div style={{ maxWidth: "860px", margin: "0 auto", padding: "2rem 1rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.35rem" }}>
        Skill Evidence
      </h1>
      <p style={{ color: "#6b7280", marginTop: 0, marginBottom: "1.5rem" }}>
        Real job description evidence explaining why each missing skill is valued by employers.
      </p>

      {skills.length === 0 && (
        <p style={{ color: "#374151" }}>
          No missing skills found — you may already meet the requirements for this role.
        </p>
      )}

      {skills.map((skill) => {
        const sid = skill.skill_id;
        const isLoading = loadingSkills[sid];
        const data = evidenceBySkill[sid];

        return (
          <section key={sid} style={{ marginBottom: "2rem" }}>
            <h2
              style={{
                fontSize: "1.1rem",
                fontWeight: 600,
                color: "#111827",
                borderBottom: "2px solid #e5e7eb",
                paddingBottom: "0.4rem",
                marginBottom: "0.75rem",
              }}
            >
              {skill.skill_name}
              <span
                style={{
                  marginLeft: "0.5rem",
                  fontSize: "0.75rem",
                  color: skill.importance === "required" ? "#991b1b" : "#1e40af",
                  fontWeight: 500,
                }}
              >
                ({skill.importance})
              </span>
            </h2>

            {isLoading && (
              <p style={{ color: "#6b7280", fontSize: "0.875rem" }}>
                Loading evidence…
              </p>
            )}

            {!isLoading && data && data.evidence.length === 0 && (
              <p style={{ color: "#6b7280", fontSize: "0.875rem" }}>
                {data.notice || "No job description evidence currently available for this skill."}
              </p>
            )}

            {!isLoading &&
              data &&
              data.evidence.map((ev) => (
                <EvidenceCard key={ev.evidence_id} evidence={ev} />
              ))}
          </section>
        );
      })}
    </div>
  );
}
