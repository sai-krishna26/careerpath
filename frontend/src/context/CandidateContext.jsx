/**
 * CandidateContext — global session state for the CareerPath user journey.
 *
 * Provides three identifiers that link the sequential pipeline stages:
 *   - resume_id   : ID of the uploaded resume record
 *   - profile_id  : ID of the extracted candidate profile
 *   - role_id     : ID of the selected target career role
 */
import React, { createContext, useContext, useState } from "react";

const CandidateContext = createContext(null);

/**
 * Wrap the application tree with this provider to make candidate IDs
 * available throughout the component hierarchy.
 */
export function CandidateProvider({ children }) {
  const [resumeId, setResumeId] = useState(null);
  const [profileId, setProfileId] = useState(null);
  const [roleId, setRoleId] = useState(null);

  const value = {
    resume_id: resumeId,
    profile_id: profileId,
    role_id: roleId,
    setResumeId,
    setProfileId,
    setRoleId,
  };

  return (
    <CandidateContext.Provider value={value}>
      {children}
    </CandidateContext.Provider>
  );
}

/**
 * Hook that returns the current candidate context.
 * Must be used inside a <CandidateProvider>.
 */
export function useCandidate() {
  const ctx = useContext(CandidateContext);
  if (!ctx) {
    throw new Error("useCandidate must be used inside a <CandidateProvider>");
  }
  return ctx;
}

export default CandidateContext;
