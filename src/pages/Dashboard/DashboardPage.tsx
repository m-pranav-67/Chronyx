import React from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FolderGit2,
  SearchCode,
  AlertOctagon,
  FileDiff,
  ShieldCheck,
  Clock,
  Plus,
  Archive,
  Activity,
  FileText,
  ArrowRight,
  BarChart3,
} from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();

  const metrics = [
    { label: 'Total Projects', value: '—', icon: FolderGit2 },
    { label: 'Active Investigations', value: '—', icon: SearchCode },
    { label: 'Failures Detected', value: '—', icon: AlertOctagon },
    { label: 'Patches Under Review', value: '—', icon: FileDiff },
    { label: 'Verified Fixes', value: '—', icon: ShieldCheck },
    { label: 'Pending Verifications', value: '—', icon: Clock },
  ];

  const pipelineStages = [
    'Failure Detection',
    'Evidence Collection',
    'Root Cause Analysis',
    'Patch Inspection',
    'Verification',
  ];

  const quickActions = [
    { label: 'Create Project', icon: Plus, path: '/projects' },
    { label: 'Start Investigation', icon: SearchCode, path: '/investigations' },
    { label: 'Add Evidence', icon: Archive, path: '/evidence' },
    { label: 'Inspect Patch', icon: FileDiff, path: '/patches' },
    { label: 'Explore Traces', icon: Activity, path: '/traces' },
    { label: 'View Reports', icon: FileText, path: '/reports' },
  ];

  // Empty dataset for Recharts container until real backend data is connected
  const emptyChartData: Array<{ name: string; value: number }> = [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operational Dashboard"
        description="Overview of connected repositories, failure investigations, and verification status."
        badge="No Backend Connected"
        actions={
          <button
            type="button"
            onClick={() => navigate('/investigations')}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
          >
            <Plus className="h-3.5 w-3.5" />
            New Investigation
          </button>
        }
      />

      {/* Six Metric Card Structures */}
      <section aria-label="Key Metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {metrics.map((metric) => {
          const Icon = metric.icon;
          return (
            <div
              key={metric.label}
              className="rounded-xl border border-[#263449] bg-[#101722] p-4"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-[#91A0B5]">{metric.label}</span>
                <Icon className="h-4 w-4 text-[#168BFF]" />
              </div>
              <p className="mt-3 font-mono text-2xl font-semibold text-white">{metric.value}</p>
              <p className="mt-1 text-[11px] text-[#91A0B5]">Awaiting data</p>
            </div>
          );
        })}
      </section>

      {/* Investigation Pipeline */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Investigation Pipeline</h2>
            <p className="text-xs text-[#91A0B5]">
              Structural workflow from failure detection through patch verification.
            </p>
          </div>
          <StatusBadge label="Idle" variant="neutral" />
        </div>
        <div className="grid gap-3 sm:grid-cols-5">
          {pipelineStages.map((stage, idx) => (
            <div
              key={stage}
              className="relative flex items-center justify-between rounded-lg border border-[#263449] bg-[#151F2D] px-3.5 py-3"
            >
              <div>
                <span className="font-mono text-[10px] text-[#168BFF]">STAGE 0{idx + 1}</span>
                <p className="mt-0.5 text-xs font-medium text-white">{stage}</p>
              </div>
              {idx < pipelineStages.length - 1 && (
                <ArrowRight className="hidden h-3.5 w-3.5 text-[#91A0B5] sm:block" />
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Quick Actions */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        <h2 className="mb-3 text-sm font-semibold text-white">Quick Actions</h2>
        <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          {quickActions.map((action) => {
            const Icon = action.icon;
            return (
              <button
                key={action.label}
                type="button"
                onClick={() => navigate(action.path)}
                className="flex items-center gap-2.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3.5 py-2.5 text-left text-xs font-medium text-white hover:border-[#168BFF]/50 hover:bg-[#168BFF]/10 transition-colors"
              >
                <Icon className="h-4 w-4 shrink-0 text-[#168BFF]" />
                <span>{action.label}</span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Overview Panels Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Project Overview */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Project Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/projects')}
              className="text-xs text-[#168BFF] hover:underline"
            >
              Manage Projects
            </button>
          </div>
          <EmptyState
            compact
            icon={FolderGit2}
            title="No projects connected yet."
            description="Add a repository configuration to begin tracking failures and patches."
            actionLabel="Add Project"
            onAction={() => navigate('/projects')}
          />
        </section>

        {/* Investigation Overview */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Investigation Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/investigations')}
              className="text-xs text-[#168BFF] hover:underline"
            >
              View All
            </button>
          </div>
          <EmptyState
            compact
            icon={SearchCode}
            title="Your investigations will appear here."
            description="Start an investigation to collect evidence, analyse traces, and isolate root causes."
            actionLabel="Start Investigation"
            onAction={() => navigate('/investigations')}
          />
        </section>

        {/* Verification Overview */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Verification Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/verification')}
              className="text-xs text-[#168BFF] hover:underline"
            >
              Verification Centre
            </button>
          </div>
          <EmptyState
            compact
            icon={ShieldCheck}
            title="Verification results will appear here after integration."
            description="Once a backend verification runner is connected, patch verification outcomes will be recorded here."
          />
        </section>

        {/* Activity Section */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Recent Activity</h2>
            <StatusBadge label="Not Connected" />
          </div>
          <EmptyState
            compact
            icon={Activity}
            title="No system activity recorded."
            description="Execution events, evidence uploads, and verification runs will appear here."
          />
        </section>
      </div>

      {/* Analytics Section with Recharts Empty State */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Failure & Verification Trends</h2>
            <p className="text-xs text-[#91A0B5]">
              Time-series analytics will render here once investigation telemetry is available.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('/analytics')}
            className="text-xs text-[#168BFF] hover:underline"
          >
            Open Analytics
          </button>
        </div>
        {emptyChartData.length === 0 ? (
          <EmptyState
            compact
            icon={BarChart3}
            title="No analytics data available."
            description="Connect a data source to populate failure distribution and verification trend charts."
          />
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={emptyChartData}>
                <XAxis dataKey="name" stroke="#91A0B5" fontSize={11} />
                <YAxis stroke="#91A0B5" fontSize={11} />
                <Tooltip />
                <Area type="monotone" dataKey="value" stroke="#168BFF" fill="#168BFF" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
};
