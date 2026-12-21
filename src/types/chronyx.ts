export type InvestigationStatus =
  | 'Open'
  | 'Investigating'
  | 'Evidence Collected'
  | 'Root Cause Identified'
  | 'Patch Under Review'
  | 'Verified'
  | 'Failed Verification'
  | 'Inconclusive';

export type VerificationStatus = 'Verified' | 'Failed' | 'Inconclusive' | 'Pending';

export type EvidenceCategory =
  | 'Runtime Logs'
  | 'Stack Traces'
  | 'Error Messages'
  | 'Execution Snapshots'
  | 'Test Results'
  | 'Dependency Information'
  | 'Code References'
  | 'System Events';

export type AgentRoleType =
  | 'Investigation Agent'
  | 'Trace Analysis Agent'
  | 'Evidence Agent'
  | 'Root Cause Agent'
  | 'Patch Review Agent'
  | 'Verification Agent';

export type ReportCategory =
  | 'Investigation Reports'
  | 'Verification Reports'
  | 'Evidence Summaries'
  | 'Project Reports'
  | 'Historical Reports';

export interface Project {
  id: string;
  name: string;
  repositoryUrl: string;
  language: string;
  framework: string;
  defaultBranch?: string;
  createdAt: string;
  status: 'unconfigured' | 'connected' | 'pending';
}

export interface Investigation {
  id: string;
  title: string;
  projectId: string;
  status: InvestigationStatus;
  severity?: 'critical' | 'high' | 'medium' | 'low';
  summary?: string;
  createdAt: string;
  updatedAt: string;
}

export interface ExecutionTrace {
  id: string;
  projectId: string;
  investigationId?: string;
  status: 'ok' | 'error' | 'timeout';
  durationMs?: number;
  timestamp: string;
  rootSpan?: string;
}

export interface EvidenceItem {
  id: string;
  name: string;
  category: EvidenceCategory;
  sizeBytes: number;
  mimeType: string;
  investigationId?: string;
  uploadedAt: string;
  source: 'local-selection' | 'backend';
}

export interface PatchRecord {
  id: string;
  title: string;
  projectId: string;
  investigationId?: string;
  status: 'draft' | 'under_review' | 'approved' | 'changes_requested' | 'rejected';
  beforeCode: string;
  afterCode: string;
  filePath?: string;
  createdAt: string;
}

export interface VerificationRecord {
  id: string;
  investigationId: string;
  patchId: string;
  status: VerificationStatus;
  originalFailureSummary?: string;
  proposedBehaviorSummary?: string;
  executedAt?: string;
}

export interface AgentConfig {
  id: string;
  role: AgentRoleType;
  description: string;
  connectionStatus: 'Not Connected' | 'Configured' | 'Error';
  endpointUrl?: string;
  modelIdentifier?: string;
  enabled: boolean;
}

export interface ReportRecord {
  id: string;
  title: string;
  category: ReportCategory;
  projectId?: string;
  investigationId?: string;
  generatedAt: string;
}
