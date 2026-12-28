import React from "react";
import { Routes, Route } from "react-router-dom";
import Navigation from "./components/Navigation.jsx";
import UploadPage from "./pages/UploadPage.jsx";
import ProfileReviewPage from "./pages/ProfileReviewPage.jsx";
import RecommendationsPage from "./pages/RecommendationsPage.jsx";
import MatchAnalysisPage from "./pages/MatchAnalysisPage.jsx";
import JobDiscoveryPage from "./pages/JobDiscoveryPage.jsx";
import EvidencePage from "./pages/EvidencePage.jsx";
import MarketPulsePage from "./pages/MarketPulsePage.jsx";
import RoadmapPage from "./pages/RoadmapPage.jsx";
import GuidancePage from "./pages/GuidancePage.jsx";

export default function App() {
  return (
    <>
      <Navigation />
      <main>
        <Routes>
          <Route path="/" element={<UploadPage />} />
          <Route path="/upload" element={<UploadPage />} />
          <Route path="/profile" element={<ProfileReviewPage />} />
          <Route path="/recommendations" element={<RecommendationsPage />} />
          <Route path="/match" element={<MatchAnalysisPage />} />
          <Route path="/jobs" element={<JobDiscoveryPage />} />
          <Route path="/evidence" element={<EvidencePage />} />
          <Route path="/pulse" element={<MarketPulsePage />} />
          <Route path="/roadmap" element={<RoadmapPage />} />
          <Route path="/guidance" element={<GuidancePage />} />
        </Routes>
      </main>
    </>
  );
}
