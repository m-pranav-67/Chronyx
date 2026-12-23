import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from '../components/layout/AppShell';
import { CurtainTransition } from '../components/motion/CurtainTransition';
import { LandingPage } from '../pages/Landing/LandingPage';
import { SignInPage } from '../pages/Auth/SignInPage';
import { SignUpPage } from '../pages/Auth/SignUpPage';
import { DashboardPage } from '../pages/Dashboard/DashboardPage';
import { ProjectsPage } from '../pages/Projects/ProjectsPage';
import { IncidentsPage } from '../pages/Incidents/IncidentsPage';
import { InvestigationsPage } from '../pages/Investigations/InvestigationsPage';
import { InvestigationDetailPage } from '../pages/Investigations/InvestigationDetailPage';
import { TracesPage } from '../pages/Traces/TracesPage';
import { EvidencePage } from '../pages/Evidence/EvidencePage';
import { PatchesPage } from '../pages/Patches/PatchesPage';
import { VerificationPage } from '../pages/Verification/VerificationPage';
import { AgentsPage } from '../pages/Agents/AgentsPage';
import { AnalyticsPage } from '../pages/Analytics/AnalyticsPage';
import { ReportsPage } from '../pages/Reports/ReportsPage';
import { SettingsPage } from '../pages/Settings/SettingsPage';
import { RemediationCenterPage } from '../pages/Remediation/RemediationCenterPage';
import { RecommendationsPage } from '../pages/Remediation/RecommendationsPage';
import { RecommendationDetailPage } from '../pages/Remediation/RecommendationDetailPage';
import { ApprovalsPage } from '../pages/Remediation/ApprovalsPage';
import { ExecutionsPage } from '../pages/Remediation/ExecutionsPage';
import { RecoveryPage } from '../pages/Remediation/RecoveryPage';

export const AppRoutes: React.FC = () => {
  return (
    <BrowserRouter>
<<<<<<< HEAD
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route element={<AppShell />}>
          <Route path="/dashboard" element={<DashboardPage />} />
          <Route path="/projects" element={<ProjectsPage />} />
          <Route path="/incidents" element={<IncidentsPage />} />
          <Route path="/investigations" element={<InvestigationsPage />} />
          <Route path="/investigations/:id" element={<InvestigationDetailPage />} />
          <Route path="/traces" element={<TracesPage />} />
          <Route path="/evidence" element={<EvidencePage />} />
          <Route path="/patches" element={<PatchesPage />} />
          <Route path="/verification" element={<VerificationPage />} />
          <Route path="/agents" element={<AgentsPage />} />
          <Route path="/analytics" element={<AnalyticsPage />} />
          <Route path="/reports" element={<ReportsPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="/remediation" element={<RemediationCenterPage />} />
          <Route path="/remediation/recommendations" element={<RecommendationsPage />} />
          <Route path="/remediation/recommendations/:recommendationId" element={<RecommendationDetailPage />} />
          <Route path="/remediation/approvals" element={<ApprovalsPage />} />
          <Route path="/remediation/executions" element={<ExecutionsPage />} />
          <Route path="/remediation/recovery" element={<RecoveryPage />} />
          <Route path="/remediation/rollbacks" element={<RecoveryPage />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
=======
      <CurtainTransition>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/signin" element={<SignInPage />} />
          <Route path="/signup" element={<SignUpPage />} />
          <Route element={<AppShell />}>
            <Route path="/dashboard" element={<DashboardPage />} />
            <Route path="/projects" element={<ProjectsPage />} />
            <Route path="/investigations" element={<InvestigationsPage />} />
            <Route path="/investigations/:id" element={<InvestigationDetailPage />} />
            <Route path="/traces" element={<TracesPage />} />
            <Route path="/evidence" element={<EvidencePage />} />
            <Route path="/patches" element={<PatchesPage />} />
            <Route path="/verification" element={<VerificationPage />} />
            <Route path="/agents" element={<AgentsPage />} />
            <Route path="/analytics" element={<AnalyticsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
          </Route>
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </CurtainTransition>
>>>>>>> a05cbff (r)
    </BrowserRouter>
  );
};
