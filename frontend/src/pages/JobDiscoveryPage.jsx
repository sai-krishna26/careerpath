/**
 * JobDiscoveryPage — Stage 5: job openings for the target role.
 *
 * Filters: role, city, work mode, experience level, qualification.
 * A yellow banner lists sources that could not be reached. The page never
 * fills that gap with invented listings.
 */
import React, { useEffect, useState } from "react";

import JobCard from "../components/JobCard.jsx";
import { useCandidate } from "../context/CandidateContext.jsx";
import api from "../services/api.js";

const EMPTY_FILTERS = {
  role_id: "",
  city: "",
  work_mode: "",
  exp_level: "",
  qual_level: "",
};

function selectStyle() {
  return {
    padding: "0.45rem 0.6rem",
    borderRadius: "0.4rem",
    border: "1px solid #d1d5db",
    backgroundColor: "#ffffff",
    fontSize: "0.875rem",
  };
}

export default function JobDiscoveryPage() {
  const { role_id } = useCandidate();
  const [filters, setFilters] = useState({
    ...EMPTY_FILTERS,
    role_id: role_id ? String(role_id) : "",
  });
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (role_id) {
      setFilters((current) => ({ ...current, role_id: String(role_id) }));
    }
  }, [role_id]);

  useEffect(() => {
    const params = {};
    if (filters.role_id) params.role_id = filters.role_id;
    if (filters.city) params.city = filters.city;
    if (filters.work_mode) params.work_mode = filters.work_mode;
    if (filters.exp_level) params.exp_level = filters.exp_level;
    if (filters.qual_level) params.qual_level = filters.qual_level;

    setLoading(true);
    setError(null);
    api
      .get("/api/jobs", { params })
      .then((res) => setData(res.data))
      .catch((err) => setError(err.userMessage || "Failed to load job listings."))
      .finally(() => setLoading(false));
  }, [filters]);

  function updateFilter(name, value) {
    setFilters((current) => ({ ...current, [name]: value }));
  }

  const unavailable = (data?.source_status || []).filter((source) => !source.available);
  const options = data?.filters || { cities: [], work_modes: [], exp_levels: [], roles: [] };
  const listings = data?.listings || [];

  return (
    <div style={{ maxWidth: "860px", margin: "0 auto", padding: "2rem 1rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.35rem" }}>Job Discovery</h1>
      <p style={{ color: "#6b7280", marginTop: 0 }}>
        Openings for your target role in Indian cities and remote work. Each card links back to its source so you can check it yourself.
      </p>

      {unavailable.length > 0 && (
        <div
          role="status"
          style={{
            backgroundColor: "#fef9c3",
            border: "1px solid #fde047",
            color: "#713f12",
            borderRadius: "0.5rem",
            padding: "0.6rem 1rem",
            marginBottom: "1rem",
            fontSize: "0.8rem",
            display: "flex",
            alignItems: "center",
            gap: "0.5rem",
          }}
        >
          <span>⚠️</span>
          <span>
            Listings shown are from our local database. Live fetching from job boards
            ({unavailable.map(s => s.source_name).join(", ")}) is not active —
            see{" "}
            <a href="https://www.naukri.com" target="_blank" rel="noopener noreferrer"
               style={{ color: "#92400e" }}>sources directly</a>{" "}
            for the latest openings.
          </span>
        </div>
      )}

      <form
        style={{
          display: "grid",
          gridTemplateColumns: "repeat(auto-fit, minmax(150px, 1fr))",
          gap: "0.75rem",
          marginBottom: "1.25rem",
        }}
        onSubmit={(event) => event.preventDefault()}
      >
        <label>
          <span style={{ display: "block", fontSize: "0.75rem", color: "#6b7280", marginBottom: "0.25rem" }}>Role</span>
          <select
            aria-label="Role"
            value={filters.role_id}
            onChange={(event) => updateFilter("role_id", event.target.value)}
            style={{ ...selectStyle(), width: "100%" }}
          >
            <option value="">All roles</option>
            {options.roles.map((role) => (
              <option key={role.role_id} value={role.role_id}>
                {role.role_name}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span style={{ display: "block", fontSize: "0.75rem", color: "#6b7280", marginBottom: "0.25rem" }}>City</span>
          <select
            aria-label="City"
            value={filters.city}
            onChange={(event) => updateFilter("city", event.target.value)}
            style={{ ...selectStyle(), width: "100%" }}
          >
            <option value="">All cities</option>
            {options.cities.map((city) => (
              <option key={city} value={city}>
                {city}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span style={{ display: "block", fontSize: "0.75rem", color: "#6b7280", marginBottom: "0.25rem" }}>Work mode</span>
          <select
            aria-label="Work mode"
            value={filters.work_mode}
            onChange={(event) => updateFilter("work_mode", event.target.value)}
            style={{ ...selectStyle(), width: "100%" }}
          >
            <option value="">Any mode</option>
            {options.work_modes.map((mode) => (
              <option key={mode} value={mode}>
                {mode}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span style={{ display: "block", fontSize: "0.75rem", color: "#6b7280", marginBottom: "0.25rem" }}>Experience</span>
          <select
            aria-label="Experience level"
            value={filters.exp_level}
            onChange={(event) => updateFilter("exp_level", event.target.value)}
            style={{ ...selectStyle(), width: "100%" }}
          >
            <option value="">Any experience</option>
            {options.exp_levels.map((level) => (
              <option key={level} value={level}>
                {level}
              </option>
            ))}
          </select>
        </label>
        <label>
          <span style={{ display: "block", fontSize: "0.75rem", color: "#6b7280", marginBottom: "0.25rem" }}>Qualification</span>
          <input
            aria-label="Qualification level"
            value={filters.qual_level}
            onChange={(event) => updateFilter("qual_level", event.target.value)}
            placeholder="e.g. B.Tech"
            style={{ ...selectStyle(), width: "100%", boxSizing: "border-box" }}
          />
        </label>
      </form>

      {loading && <p style={{ color: "#6b7280" }}>Loading listings…</p>}
      {error && <p style={{ color: "#dc2626" }}>{error}</p>}

      {!loading && !error && listings.length === 0 && (
        <p style={{ color: "#374151" }}>
          No job listings match these filters. CareerPath does not display fabricated openings when a source cannot be reached.
        </p>
      )}

      {listings.map((job) => (
        <JobCard key={job.job_id} job={job} />
      ))}
    </div>
  );
}
