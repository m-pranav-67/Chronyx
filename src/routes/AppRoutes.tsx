import React from 'react';
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from '../components/layout/AppShell';
import { LandingPage } from '../pages/Landing/LandingPage';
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

export const AppRoutes: React.FC = () => {
  return (
    <BrowserRouter>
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
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  );
};
