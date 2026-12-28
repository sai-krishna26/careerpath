/**
 * Top-level navigation bar — indigo/teal brand theme.
 */
import React from "react";
import { NavLink } from "react-router-dom";

const NAV_LINKS = [
  { to: "/upload", label: "Upload Resume" },
  { to: "/profile", label: "Profile Review" },
  { to: "/recommendations", label: "Career Paths" },
  { to: "/match", label: "Match Analysis" },
  { to: "/jobs", label: "Job Discovery" },
  { to: "/evidence", label: "Evidence" },
  { to: "/pulse", label: "Market Pulse" },
  { to: "/roadmap", label: "Roadmap" },
  { to: "/guidance", label: "Guidance" },
];

export default function Navigation() {
  return (
    <header style={{
      background: "linear-gradient(90deg, #1e1b4b 0%, #0f766e 100%)",
      boxShadow: "0 2px 8px rgba(0,0,0,0.25)",
    }}>
      {/* Brand bar */}
      <div style={{
        maxWidth: "1100px",
        margin: "0 auto",
        padding: "0.6rem 1.25rem",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        flexWrap: "wrap",
        gap: "0.5rem",
      }}>
        <span style={{
          fontWeight: 800,
          fontSize: "1.2rem",
          color: "#ffffff",
          letterSpacing: "0.03em",
          userSelect: "none",
        }}>
          CareerPath
        </span>

        <nav aria-label="CareerPath navigation">
          <ul style={{
            display: "flex",
            listStyle: "none",
            gap: "0.15rem",
            padding: 0,
            margin: 0,
            flexWrap: "wrap",
          }}>
            {NAV_LINKS.map(({ to, label }) => (
              <li key={to}>
                <NavLink
                  to={to}
                  style={({ isActive }) => ({
                    display: "inline-block",
                    padding: "0.3rem 0.7rem",
                    borderRadius: "0.4rem",
                    fontWeight: isActive ? "700" : "400",
                    fontSize: "0.8rem",
                    color: isActive ? "#ffffff" : "rgba(255,255,255,0.78)",
                    textDecoration: "none",
                    backgroundColor: isActive
                      ? "rgba(255,255,255,0.18)"
                      : "transparent",
                    transition: "background-color 0.15s, color 0.15s",
                    whiteSpace: "nowrap",
                  })}
                >
                  {label}
                </NavLink>
              </li>
            ))}
          </ul>
        </nav>
      </div>
    </header>
  );
}
