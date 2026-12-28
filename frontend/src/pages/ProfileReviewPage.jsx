/**
 * ProfileReviewPage — Stage 2: Review and correct extracted profile fields.
 *
 * - Loads profile on mount via GET /api/profile/{profile_id}
 * - Shows a loading skeleton while fetching
 * - Each field is click-to-edit; on blur/Enter calls PUT /api/profile/{profile_id}
 * - Blank fields show an "Add manually" prompt
 */
import React, { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useCandidate } from "../context/CandidateContext";
import api from "../services/api";

// ------------------------------------------------------------------ //
// Inline editable field                                                //
// ------------------------------------------------------------------ //
function EditableField({ label, value, fieldName, profileId, onSaved }) {
  const [editing, setEditing] = useState(false);
  const [draft, setDraft] = useState(value || "");
  const [saving, setSaving] = useState(false);
  const inputRef = useRef(null);

  useEffect(() => {
    if (editing) inputRef.current?.focus();
  }, [editing]);

  async function save() {
    if (draft === (value || "")) {
      setEditing(false);
      return;
    }
    setSaving(true);
    try {
      const response = await api.put(`/api/profile/${profileId}`, { [fieldName]: draft });
      onSaved(response.data);
    } catch {
      // Revert to last saved value on error
      setDraft(value || "");
    } finally {
      setSaving(false);
      setEditing(false);
    }
  }

  function handleKeyDown(e) {
    if (e.key === "Enter") save();
    if (e.key === "Escape") {
      setDraft(value || "");
      setEditing(false);
    }
  }

  const displayValue = value || "";

  return (
    <div style={{ marginBottom: "1rem" }}>
      <div style={{ fontSize: "0.75rem", fontWeight: 600, color: "#6b7280", textTransform: "uppercase", letterSpacing: "0.05em", marginBottom: "0.25rem" }}>
        {label}
      </div>
      {editing ? (
        <input
          ref={inputRef}
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onBlur={save}
          onKeyDown={handleKeyDown}
          disabled={saving}
          style={{
            width: "100%",
            padding: "0.375rem 0.5rem",
            border: "1px solid #6366f1",
            borderRadius: "0.25rem",
            fontSize: "0.9rem",
            outline: "none",
            boxSizing: "border-box",
          }}
        />
      ) : (
        <div
          onClick={() => setEditing(true)}
          role="button"
          tabIndex={0}
          onKeyDown={(e) => e.key === "Enter" && setEditing(true)}
          aria-label={`Edit ${label}`}
          style={{
            padding: "0.375rem 0",
            fontSize: "0.9rem",
            color: displayValue ? "#111827" : "#9ca3af",
            cursor: "pointer",
            borderBottom: "1px dashed #d1d5db",
            minHeight: "1.75rem",
          }}
        >
          {displayValue || (
            <span style={{ color: "#6366f1", fontStyle: "italic" }}>Add manually…</span>
          )}
        </div>
      )}
    </div>
  );
}

// ------------------------------------------------------------------ //
// Skeleton loader                                                      //
// ------------------------------------------------------------------ //
function Skeleton({ width = "100%", height = "1rem", style = {} }) {
  return (
    <div
      style={{
        width,
        height,
        backgroundColor: "#e5e7eb",
        borderRadius: "0.25rem",
        marginBottom: "0.5rem",
        animation: "pulse 1.5s ease-in-out infinite",
        ...style,
      }}
    />
  );
}

// ------------------------------------------------------------------ //
// Main page                                                            //
// ------------------------------------------------------------------ //
export default function ProfileReviewPage() {
  const { profile_id } = useCandidate();
  const navigate = useNavigate();
  const [profile, setProfile] = useState(null);
  const [loading, setLoading] = useState(true);
  const [fetchError, setFetchError] = useState(null);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    if (!profile_id) {
      setFetchError("No profile found. Please upload your resume first.");
      setLoading(false);
      return;
    }

    api.get(`/api/profile/${profile_id}`)
      .then((res) => setProfile(res.data))
      .catch((err) => setFetchError(err.userMessage || "Failed to load profile."))
      .finally(() => setLoading(false));
  }, [profile_id]);

  if (loading) {
    return (
      <div style={{ maxWidth: "700px", margin: "3rem auto", padding: "0 1rem" }}>
        <Skeleton width="40%" height="1.75rem" style={{ marginBottom: "1.5rem" }} />
        {[...Array(6)].map((_, i) => (
          <div key={i} style={{ marginBottom: "1rem" }}>
            <Skeleton width="25%" height="0.75rem" />
            <Skeleton width="60%" height="1rem" />
          </div>
        ))}
        <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.4} }`}</style>
      </div>
    );
  }

  if (fetchError) {
    return (
      <div style={{ maxWidth: "700px", margin: "3rem auto", padding: "0 1rem" }}>
        <div
          role="alert"
          style={{
            backgroundColor: "#fef2f2",
            border: "1px solid #fca5a5",
            borderRadius: "0.375rem",
            padding: "0.75rem 1rem",
            color: "#b91c1c",
          }}
        >
          {fetchError}
        </div>
      </div>
    );
  }

  const qual = profile.qualifications?.[0] || {};

  return (
    <div style={{ maxWidth: "700px", margin: "3rem auto", padding: "0 1rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, color: "#111827", marginBottom: "0.5rem" }}>
        Profile Review
      </h1>
      <p style={{ color: "#6b7280", marginBottom: "1.5rem", fontSize: "0.875rem" }}>
        Click any field to edit it. Changes are saved automatically.
      </p>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 600, color: "#374151", marginBottom: "1rem" }}>
          Personal Information
        </h2>
        <EditableField label="Full Name" value={profile.full_name} fieldName="full_name" profileId={profile.profile_id} onSaved={setProfile} />
        <EditableField label="Email" value={profile.email} fieldName="email" profileId={profile.profile_id} onSaved={setProfile} />
        <EditableField label="Phone" value={profile.phone} fieldName="phone" profileId={profile.profile_id} onSaved={setProfile} />
        <EditableField label="Location" value={profile.location} fieldName="location" profileId={profile.profile_id} onSaved={setProfile} />
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 600, color: "#374151", marginBottom: "1rem" }}>
          Experience
        </h2>
        <EditableField label="Experience Level" value={profile.experience_level} fieldName="experience_level" profileId={profile.profile_id} onSaved={setProfile} />
        <EditableField label="Total Experience (months)" value={profile.total_exp_months != null ? String(profile.total_exp_months) : ""} fieldName="total_exp_months" profileId={profile.profile_id} onSaved={setProfile} />
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 600, color: "#374151", marginBottom: "1rem" }}>
          Education
        </h2>
        {profile.qualifications?.length > 0 ? (
          <div style={{ padding: "0.75rem", border: "1px solid #e5e7eb", borderRadius: "0.375rem" }}>
            <div style={{ fontWeight: 600, color: "#111827" }}>
              {qual.degree || <span style={{ color: "#9ca3af" }}>Degree not extracted</span>}
            </div>
            {qual.field_of_study && (
              <div style={{ color: "#6b7280", fontSize: "0.875rem" }}>{qual.field_of_study}</div>
            )}
            {qual.institution && (
              <div style={{ color: "#6b7280", fontSize: "0.875rem" }}>{qual.institution}</div>
            )}
            {qual.graduation_year && (
              <div style={{ color: "#6b7280", fontSize: "0.875rem" }}>Class of {qual.graduation_year}</div>
            )}
          </div>
        ) : (
          <p style={{ color: "#9ca3af", fontStyle: "italic" }}>No qualification extracted.</p>
        )}
      </section>

      <section style={{ marginBottom: "2rem" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 600, color: "#374151", marginBottom: "1rem" }}>
          Skills
        </h2>
        {profile.skills?.length > 0 ? (
          <div style={{ display: "flex", flexWrap: "wrap", gap: "0.5rem" }}>
            {profile.skills.map((s) => (
              <span
                key={s.skill_id}
                style={{
                  backgroundColor: "#ede9fe",
                  color: "#5b21b6",
                  borderRadius: "9999px",
                  padding: "0.25rem 0.75rem",
                  fontSize: "0.8125rem",
                  fontWeight: 500,
                }}
              >
                {s.skill_name}
              </span>
            ))}
          </div>
        ) : (
          <p style={{ color: "#9ca3af", fontStyle: "italic" }}>No skills extracted.</p>
        )}
      </section>

      {/* Delete My Data */}
      <section style={{ marginTop: "2rem", paddingTop: "1.5rem", borderTop: "1px solid #e5e7eb" }}>
        <h2 style={{ fontSize: "1rem", fontWeight: 600, color: "#991b1b", marginBottom: "0.5rem" }}>
          Privacy
        </h2>
        <p style={{ color: "#6b7280", fontSize: "0.875rem", marginBottom: "0.75rem" }}>
          Permanently delete all your data from CareerPath, including your resume, profile, and analysis results.
        </p>
        <button
          onClick={async () => {
            const confirmed = window.confirm(
              "Are you sure you want to permanently delete all your data? This cannot be undone."
            );
            if (!confirmed) return;
            setDeleting(true);
            try {
              await api.delete(`/api/data/${profile_id}`, {
                data: { confirmation_token: "DELETE_MY_DATA" },
              });
              navigate("/upload");
            } catch (err) {
              alert(err.userMessage || "Deletion failed. Your data has been retained.");
            } finally {
              setDeleting(false);
            }
          }}
          disabled={deleting}
          style={{
            padding: "0.5rem 1.25rem",
            backgroundColor: deleting ? "#fca5a5" : "#dc2626",
            color: "#ffffff",
            border: "none",
            borderRadius: "0.375rem",
            fontWeight: 600,
            fontSize: "0.875rem",
            cursor: deleting ? "not-allowed" : "pointer",
          }}
        >
          {deleting ? "Deleting…" : "Delete My Data"}
        </button>
      </section>
    </div>
  );
}
