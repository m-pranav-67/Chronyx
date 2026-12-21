import React, { useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import {
  ArrowLeft,
  Activity,
  Archive,
  FileDiff,
  ShieldCheck,
  SearchCode,
  AlertOctagon,
  GitCommit,
} from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';

type InvestigationTab =
  | 'Overview'
  | 'Failure Details'
  | 'Execution Trace'
  | 'Evidence'
  | 'Root Cause'
  | 'Patch Review'
  | 'Verification';

const TABS: InvestigationTab[] = [
  'Overview',
  'Failure Details',
  'Execution Trace',
  'Evidence',
  'Root Cause',
  'Patch Review',
  'Verification',
];

export const InvestigationDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [activeTab, setActiveTab] = useState<InvestigationTab>('Overview');

  return (
    <div className="space-y-6">
      <div className="flex items-center gap-2">
        <button
          type="button"
          onClick={() => navigate('/investigations')}
          className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#101722] px-3 py-1.5 text-xs font-medium text-[#91A0B5] hover:text-white transition-colors"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to Investigations
        </button>
      </div>

      <PageHeader
        title={`Investigation Workspace`}
        description={`Workspace ID: ${id ?? 'unassigned'}`}
        badge="Local Workspace"
        actions={<StatusBadge label="Open" variant="azure" />}
      />

      {/* Tabs */}
      <div className="flex flex-wrap gap-1.5 border-b border-[#263449] pb-3" role="tablist">
        {TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            role="tab"
            aria-selected={activeTab === tab}
            onClick={() => setActiveTab(tab)}
            className={`rounded-lg px-3.5 py-2 text-xs font-medium transition-colors ${
              activeTab === tab
                ? 'bg-[#168BFF] text-white'
                : 'bg-[#101722] text-[#91A0B5] hover:bg-[#151F2D] hover:text-white'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

      {/* Tab Content */}
      <div className="rounded-xl border border-[#263449] bg-[#101722] p-6">
        {activeTab === 'Overview' && (
          <EmptyState
            icon={SearchCode}
            title="Investigation overview is unpopulated."
            description="Connect a backend investigation service to populate incident metadata, timeline summaries, and linked artefacts."
          />
        )}
        {activeTab === 'Failure Details' && (
          <EmptyState
            icon={AlertOctagon}
            title="No failure details recorded."
            description="Failure signatures, error payloads, and reproduction steps will appear here once captured."
          />
        )}
        {activeTab === 'Execution Trace' && (
          <EmptyState
            icon={Activity}
            title="No execution traces available."
            description="Execution spans and call hierarchies for this investigation will render here."
            actionLabel="Open Trace Explorer"
            onAction={() => navigate('/traces')}
          />
        )}
        {activeTab === 'Evidence' && (
          <EmptyState
            icon={Archive}
            title="Evidence will appear here once added."
            description="Attach runtime logs, stack traces, or test outputs from the Evidence Vault."
            actionLabel="Go to Evidence Vault"
            onAction={() => navigate('/evidence')}
          />
        )}
        {activeTab === 'Root Cause' && (
          <EmptyState
            icon={GitCommit}
            title="Root cause analysis pending."
            description="Isolated defect locations and contributing factors will be documented here after analysis."
          />
        )}
        {activeTab === 'Patch Review' && (
          <EmptyState
            icon={FileDiff}
            title="No patches linked to this investigation."
            description="Inspect proposed code changes in the Patch Inspector before verification."
            actionLabel="Open Patch Inspector"
            onAction={() => navigate('/patches')}
          />
        )}
        {activeTab === 'Verification' && (
          <EmptyState
            icon={ShieldCheck}
            title="Verification results will appear here after integration."
            description="Run verification checks to confirm whether proposed fixes resolve the original failure."
            actionLabel="Open Verification Centre"
            onAction={() => navigate('/verification')}
          />
        )}
      </div>
    </div>
  );
};
