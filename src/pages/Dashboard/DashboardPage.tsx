import React from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowRight } from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { MagneticButton } from '../../components/interactions/MagneticButton';
import { VelocityCard } from '../../components/interactions/VelocityCard';
import { GlyphIcon } from '../../components/icons/GlyphIcon';
import type { GlyphName } from '../../components/icons/IconRegistry';
import { useAnimeScope } from '../../animations/useAnime';
import { animatePageSections } from '../../animations/pageTransitions';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const rootRef = useAnimeScope<HTMLDivElement>((el) => {
    animatePageSections(el);
  }, []);

  const metrics: Array<{ label: string; value: string; glyph: GlyphName }> = [
    { label: 'Total Projects', value: '—', glyph: 'repository' },
    { label: 'Active Investigations', value: '—', glyph: 'investigation' },
    { label: 'Failures Detected', value: '—', glyph: 'error' },
    { label: 'Patches Under Review', value: '—', glyph: 'patch' },
    { label: 'Verified Fixes', value: '—', glyph: 'verification' },
    { label: 'Pending Verifications', value: '—', glyph: 'warning' },
  ];

  const pipelineStages = [
    'Failure Detection',
    'Evidence Collection',
    'Root Cause Analysis',
    'Patch Inspection',
    'Verification',
  ];

  const quickActions: Array<{ label: string; glyph: GlyphName; path: string }> = [
    { label: 'Create Project', glyph: 'plus', path: '/projects' },
    { label: 'Start Investigation', glyph: 'investigation', path: '/investigations' },
    { label: 'Add Evidence', glyph: 'evidence', path: '/evidence' },
    { label: 'Inspect Patch', glyph: 'patch', path: '/patches' },
    { label: 'Explore Traces', glyph: 'trace', path: '/traces' },
    { label: 'View Reports', glyph: 'report', path: '/reports' },
  ];

  const emptyChartData: Array<{ name: string; value: number }> = [];

  return (
    <div ref={rootRef} className="space-y-6">
      <PageHeader
        title="Operational Dashboard"
        description="Overview of connected repositories, failure investigations, and verification status."
        badge="No Backend Connected"
        actions={
          <MagneticButton
            type="button"
            onClick={() => navigate('/investigations')}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#DC143C] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#B91C1C] transition-colors shadow-lg"
          >
            <GlyphIcon name="plus" size={14} />
            New Investigation
          </MagneticButton>
        }
      />

      {/* Six Metric Card Structures */}
      <section data-aurora-section aria-label="Key Metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {metrics.map((metric) => (
          <VelocityCard
            key={metric.label}
            className="floating-3d-card rounded-xl p-4"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-[#CBD5E1]">{metric.label}</span>
              <GlyphIcon name={metric.glyph} size={22} />
            </div>
            <p className="mt-3 font-mono text-2xl font-semibold text-white">{metric.value}</p>
            <p className="mt-1 text-[11px] text-[#94A3B8]">Awaiting data</p>
          </VelocityCard>
        ))}
      </section>

      {/* Investigation Pipeline */}
      <section data-aurora-section className="floating-3d-card rounded-xl p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Investigation Pipeline</h2>
            <p className="text-xs text-[#CBD5E1]">
              Structural workflow from failure detection through patch verification.
            </p>
          </div>
          <StatusBadge label="Idle" variant="neutral" />
        </div>
        <div className="grid gap-3 sm:grid-cols-5">
          {pipelineStages.map((stage, idx) => (
            <div
              key={stage}
              className="relative flex items-center justify-between rounded-lg border border-white/10 bg-[#0B132B]/70 px-3.5 py-3"
            >
              <div>
                <span className="font-mono text-[10px] font-semibold text-[#DC143C]">STAGE 0{idx + 1}</span>
                <p className="mt-0.5 text-xs font-medium text-white">{stage}</p>
              </div>
              {idx < pipelineStages.length - 1 && (
                <ArrowRight className="hidden h-3.5 w-3.5 text-[#CBD5E1] sm:block" />
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Quick Actions */}
      <section data-aurora-section className="floating-3d-card rounded-xl p-5">
        <h2 className="mb-3 text-sm font-semibold text-white">Quick Actions</h2>
        <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          {quickActions.map((action) => (
            <button
              key={action.label}
              type="button"
              onClick={() => navigate(action.path)}
              className="flex items-center gap-2.5 rounded-lg border border-white/10 bg-[#0B132B]/70 px-3.5 py-2.5 text-left text-xs font-medium text-white hover:border-[#DC143C] hover:bg-[#162038] transition-colors"
            >
              <GlyphIcon name={action.glyph} size={18} />
              <span>{action.label}</span>
            </button>
          ))}
        </div>
      </section>

      {/* Overview Panels Grid */}
      <div data-aurora-section className="grid gap-6 lg:grid-cols-2">
        <section className="floating-3d-card rounded-xl p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Project Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/projects')}
              className="text-xs font-medium text-[#3B82F6] hover:underline"
            >
              Manage Projects
            </button>
          </div>
          <EmptyState
            compact
            glyph="repository"
            title="No projects connected yet."
            description="Add a repository configuration to begin tracking failures and patches."
            actionLabel="Add Project"
            onAction={() => navigate('/projects')}
          />
        </section>

        <section className="floating-3d-card rounded-xl p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Investigation Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/investigations')}
              className="text-xs font-medium text-[#3B82F6] hover:underline"
            >
              View All
            </button>
          </div>
          <EmptyState
            compact
            glyph="investigation"
            title="Your investigations will appear here."
            description="Start an investigation to collect evidence, analyse traces, and isolate root causes."
            actionLabel="Start Investigation"
            onAction={() => navigate('/investigations')}
          />
        </section>

        <section className="floating-3d-card rounded-xl p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Verification Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/verification')}
              className="text-xs font-medium text-[#3B82F6] hover:underline"
            >
              Verification Centre
            </button>
          </div>
          <EmptyState
            compact
            glyph="verification"
            title="Verification results will appear here after integration."
            description="Once a backend verification runner is connected, patch verification outcomes will be recorded here."
          />
        </section>

        <section className="floating-3d-card rounded-xl p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Recent Activity</h2>
            <StatusBadge label="Not Connected" />
          </div>
          <EmptyState
            compact
            glyph="trace"
            title="No system activity recorded."
            description="Execution events, evidence uploads, and verification runs will appear here."
          />
        </section>
      </div>

      {/* Analytics Section */}
      <section data-aurora-section className="floating-3d-card rounded-xl p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Failure & Verification Trends</h2>
            <p className="text-xs text-[#CBD5E1]">
              Time-series analytics will render here once investigation telemetry is available.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('/analytics')}
            className="text-xs font-medium text-[#3B82F6] hover:underline"
          >
            Open Analytics
          </button>
        </div>
        {emptyChartData.length === 0 ? (
          <EmptyState
            compact
            glyph="analytics"
            title="No analytics data available."
            description="Connect a data source to populate failure distribution and verification trend charts."
          />
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={emptyChartData}>
                <XAxis dataKey="name" stroke="#64757A" fontSize={11} />
                <YAxis stroke="#64757A" fontSize={11} />
                <Tooltip />
                <Area type="monotone" dataKey="value" stroke="#24D2E9" fill="#24D2E9" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
};
