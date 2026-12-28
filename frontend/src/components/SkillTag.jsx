/**
 * SkillTag — pill/badge displaying a skill name with match-type colour coding.
 *
 * Props:
 *   skillName {string}  — the name of the skill
 *   matchType {string}  — "Exact Match" | "Related Match" | "Missing"
 */
import React from "react";

const STYLES = {
  "Exact Match": {
    backgroundColor: "#dcfce7",
    color: "#166534",
    border: "1px solid #86efac",
  },
  "Related Match": {
    backgroundColor: "#dbeafe",
    color: "#1e40af",
    border: "1px solid #93c5fd",
  },
  Missing: {
    backgroundColor: "#fee2e2",
    color: "#991b1b",
    border: "1px solid #fca5a5",
  },
};

export default function SkillTag({ skillName, matchType }) {
  const style = STYLES[matchType] ?? STYLES["Missing"];

  return (
    <span
      data-testid="skill-tag"
      style={{
        display: "inline-block",
        padding: "0.2rem 0.65rem",
        borderRadius: "9999px",
        fontSize: "0.8rem",
        fontWeight: 500,
        lineHeight: 1.5,
        whiteSpace: "nowrap",
        ...style,
      }}
    >
      {skillName}
    </span>
  );
}
