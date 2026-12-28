/**
 * DisclaimerBanner — a styled yellow info banner.
 *
 * Props:
 *   message {string} — the disclaimer text to display
 */
import React from "react";

export default function DisclaimerBanner({ message }) {
  return (
    <div
      data-testid="disclaimer-banner"
      style={{
        display: "flex",
        alignItems: "flex-start",
        gap: "0.5rem",
        backgroundColor: "#fef9c3",
        border: "1px solid #fde047",
        borderRadius: "0.5rem",
        padding: "0.75rem 1rem",
        color: "#713f12",
        fontSize: "0.875rem",
        lineHeight: 1.5,
      }}
    >
      {/* Info icon (SVG) */}
      <svg
        xmlns="http://www.w3.org/2000/svg"
        viewBox="0 0 20 20"
        fill="currentColor"
        aria-hidden="true"
        style={{ width: "1.25rem", height: "1.25rem", flexShrink: 0, marginTop: "0.1rem" }}
      >
        <path
          fillRule="evenodd"
          d="M18 10A8 8 0 1 1 2 10a8 8 0 0 1 16 0Zm-7-4a1 1 0 1 1-2 0 1 1 0 0 1 2 0ZM9 9a.75.75 0 0 0 0 1.5h.253a.25.25 0 0 1 .244.304l-.459 2.066A1.75 1.75 0 0 0 10.747 15H11a.75.75 0 0 0 0-1.5h-.253a.25.25 0 0 1-.244-.304l.459-2.066A1.75 1.75 0 0 0 9.253 9H9Z"
          clipRule="evenodd"
        />
      </svg>
      <span>{message}</span>
    </div>
  );
}
