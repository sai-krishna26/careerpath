/**
 * RoadmapTask — displays one roadmap task with week number, description,
 * resource link, and a completion checkbox.
 *
 * Props:
 *   task     {object}   — task data: task_id, week_number, task_description,
 *                         resource_title, resource_url, is_completed, completed_at
 *   onComplete {function} — callback(task_id) when checkbox is toggled
 */
import React from "react";

export default function RoadmapTask({ task, onComplete }) {
  const isCompleted = task.is_completed;

  return (
    <div
      data-testid="roadmap-task"
      style={{
        display: "flex",
        gap: "0.75rem",
        alignItems: "flex-start",
        padding: "0.9rem 1rem",
        border: "1px solid #e5e7eb",
        borderRadius: "0.5rem",
        marginBottom: "0.6rem",
        backgroundColor: isCompleted ? "#f0fdf4" : "#ffffff",
        opacity: isCompleted ? 0.8 : 1,
      }}
    >
      {/* Completion checkbox */}
      <input
        type="checkbox"
        checked={isCompleted}
        onChange={() => !isCompleted && onComplete(task.task_id)}
        aria-label={`Mark task as complete: ${task.task_description}`}
        style={{ marginTop: "0.2rem", cursor: "pointer", flexShrink: 0 }}
      />

      <div style={{ flex: 1 }}>
        {/* Week badge */}
        <span
          style={{
            display: "inline-block",
            padding: "0.1rem 0.5rem",
            borderRadius: "9999px",
            fontSize: "0.7rem",
            fontWeight: 600,
            backgroundColor: "#ede9fe",
            color: "#5b21b6",
            marginBottom: "0.4rem",
          }}
        >
          Week {task.week_number}
        </span>

        {/* Task description */}
        <p
          style={{
            margin: "0 0 0.4rem",
            fontSize: "0.875rem",
            color: "#111827",
            lineHeight: 1.5,
            textDecoration: isCompleted ? "line-through" : "none",
          }}
        >
          {task.task_description}
        </p>

        {/* Resource link */}
        {task.resource_url && (
          <a
            href={task.resource_url}
            target="_blank"
            rel="noreferrer"
            style={{
              fontSize: "0.8rem",
              color: "#6366f1",
              textDecoration: "underline",
            }}
          >
            {task.resource_title || "Open resource"}
          </a>
        )}

        {/* Completion timestamp */}
        {isCompleted && task.completed_at && (
          <p style={{ margin: "0.4rem 0 0", fontSize: "0.75rem", color: "#15803d" }}>
            Completed on {new Date(task.completed_at).toLocaleDateString()}
          </p>
        )}
      </div>
    </div>
  );
}
