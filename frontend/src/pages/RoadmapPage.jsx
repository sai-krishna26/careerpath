/**
 * RoadmapPage — Stage 8: Personalized skill development roadmap.
 *
 * On mount: GET /api/roadmap/{profile_id}/{role_id}
 * Groups tasks by week_number and renders a RoadmapTask per task.
 * Marks tasks complete via PUT /api/roadmap/task/{task_id}/complete.
 */
import React, { useEffect, useState } from "react";

import RoadmapTask from "../components/RoadmapTask.jsx";
import { useCandidate } from "../context/CandidateContext.jsx";
import api from "../services/api.js";

export default function RoadmapPage() {
  const { profile_id, role_id } = useCandidate();
  const [roadmap, setRoadmap] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!profile_id || !role_id) return;

    setLoading(true);
    setError(null);
    api
      .get(`/api/roadmap/${profile_id}/${role_id}`)
      .then((res) => setRoadmap(res.data))
      .catch((err) => setError(err.userMessage || "Failed to load roadmap."))
      .finally(() => setLoading(false));
  }, [profile_id, role_id]);

  function handleComplete(taskId) {
    api
      .put(`/api/roadmap/task/${taskId}/complete`)
      .then((res) => {
        const updatedTask = res.data;
        setRoadmap((prev) => {
          if (!prev) return prev;
          const updatedTasks = prev.tasks.map((t) =>
            t.task_id === taskId ? { ...t, ...updatedTask } : t
          );
          // Rebuild weekly_plan
          const weekly_plan = {};
          for (const task of updatedTasks) {
            const wk = String(task.week_number);
            if (!weekly_plan[wk]) weekly_plan[wk] = [];
            weekly_plan[wk].push(task);
          }
          return { ...prev, tasks: updatedTasks, weekly_plan };
        });
      })
      .catch(() => {
        // Silently fail — user can retry
      });
  }

  if (!profile_id || !role_id) {
    return (
      <div style={{ maxWidth: "860px", margin: "2rem auto", padding: "0 1rem" }}>
        <h1 style={{ fontSize: "1.5rem", fontWeight: 700 }}>Learning Roadmap</h1>
        <p style={{ color: "#6b7280" }}>Please select a career path first.</p>
      </div>
    );
  }

  const tasks = roadmap?.tasks || [];
  const totalTasks = tasks.length;
  const completedTasks = tasks.filter((t) => t.is_completed).length;
  const weekNumbers = Object.keys(roadmap?.weekly_plan || {}).sort(
    (a, b) => Number(a) - Number(b)
  );

  return (
    <div style={{ maxWidth: "860px", margin: "0 auto", padding: "2rem 1rem" }}>
      <h1 style={{ fontSize: "1.5rem", fontWeight: 700, marginBottom: "0.35rem" }}>
        Learning Roadmap
      </h1>
      <p style={{ color: "#6b7280", marginTop: 0, marginBottom: "1.5rem" }}>
        Your step-by-step plan to close skill gaps and become job-ready.
      </p>

      {loading && <p style={{ color: "#6b7280" }}>Building your roadmap…</p>}
      {error && <p style={{ color: "#dc2626" }}>{error}</p>}

      {roadmap && roadmap.notice && (
        <div
          style={{
            backgroundColor: "#f0fdf4",
            border: "1px solid #86efac",
            borderRadius: "0.5rem",
            padding: "0.75rem 1rem",
            color: "#166534",
            marginBottom: "1.25rem",
          }}
        >
          {roadmap.notice}
        </div>
      )}

      {!loading && !error && roadmap && totalTasks > 0 && (
        <>
          {/* Progress bar */}
          <div
            style={{
              backgroundColor: "#f3f4f6",
              borderRadius: "0.5rem",
              padding: "0.75rem 1rem",
              marginBottom: "1.5rem",
            }}
          >
            <div style={{ display: "flex", justifyContent: "space-between", marginBottom: "0.4rem" }}>
              <span style={{ fontWeight: 600, fontSize: "0.875rem" }}>Overall Progress</span>
              <span style={{ fontSize: "0.875rem", color: "#6b7280" }}>
                {completedTasks} of {totalTasks} tasks completed
              </span>
            </div>
            <div
              style={{
                height: "0.5rem",
                backgroundColor: "#e5e7eb",
                borderRadius: "9999px",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  height: "100%",
                  width: `${totalTasks > 0 ? (completedTasks / totalTasks) * 100 : 0}%`,
                  backgroundColor: "#6366f1",
                  borderRadius: "9999px",
                  transition: "width 0.3s ease",
                }}
              />
            </div>
          </div>

          {/* Weekly plan */}
          {weekNumbers.map((wk) => (
            <section key={wk} style={{ marginBottom: "1.75rem" }}>
              <h2
                style={{
                  fontSize: "1rem",
                  fontWeight: 700,
                  color: "#374151",
                  marginBottom: "0.6rem",
                  paddingBottom: "0.3rem",
                  borderBottom: "2px solid #e5e7eb",
                }}
              >
                Week {wk}
              </h2>
              {(roadmap.weekly_plan[wk] || []).map((task) => (
                <RoadmapTask
                  key={task.task_id}
                  task={task}
                  onComplete={handleComplete}
                />
              ))}
            </section>
          ))}
        </>
      )}

      {!loading && !error && roadmap && totalTasks === 0 && !roadmap.notice && (
        <p style={{ color: "#374151" }}>No tasks to display for this roadmap.</p>
      )}
    </div>
  );
}
