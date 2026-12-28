/**
 * AlignmentGauge — Recharts radial gauge displaying an overall match score (0–100).
 *
 * Props:
 *   score {number} — overall alignment score, 0–100
 *
 * Colour coding:
 *   ≥ 70  → green  (#16a34a)
 *   40–69 → amber  (#d97706)
 *   < 40  → red    (#dc2626)
 */
import React from "react";
import {
  RadialBarChart,
  RadialBar,
  PolarAngleAxis,
} from "recharts";

function getColor(score) {
  if (score >= 70) return "#16a34a"; // green
  if (score >= 40) return "#d97706"; // amber
  return "#dc2626";                  // red
}

export default function AlignmentGauge({ score }) {
  const clampedScore = Math.min(100, Math.max(0, score ?? 0));
  const color = getColor(clampedScore);

  const data = [{ value: clampedScore, fill: color }];

  return (
    <div
      data-testid="alignment-gauge"
      style={{ position: "relative", display: "inline-block" }}
    >
      <RadialBarChart
        width={200}
        height={200}
        cx={100}
        cy={100}
        innerRadius={60}
        outerRadius={90}
        barSize={20}
        data={data}
        startAngle={180}
        endAngle={-180}
      >
        <PolarAngleAxis
          type="number"
          domain={[0, 100]}
          angleAxisId={0}
          tick={false}
        />
        <RadialBar
          background={{ fill: "#e5e7eb" }}
          dataKey="value"
          angleAxisId={0}
          cornerRadius={10}
        />
      </RadialBarChart>

      {/* Score label centred inside the gauge */}
      <div
        style={{
          position: "absolute",
          top: "50%",
          left: "50%",
          transform: "translate(-50%, -50%)",
          textAlign: "center",
          pointerEvents: "none",
        }}
      >
        <span
          style={{
            fontSize: "1.75rem",
            fontWeight: 700,
            color,
            lineHeight: 1,
          }}
        >
          {clampedScore}
        </span>
        <span
          style={{
            display: "block",
            fontSize: "0.75rem",
            color: "#6b7280",
            marginTop: "2px",
          }}
        >
          / 100
        </span>
      </div>
    </div>
  );
}
