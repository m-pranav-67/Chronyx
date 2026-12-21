import React, { useState } from 'react';
import { Clock, CheckCircle2, AlertTriangle, HelpCircle, Sliders } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { GlideTabs } from '../../components/interactions/GlideTabs';
import { ToggleSquash } from '../../components/interactions/ToggleSquash';
import { LiquidProgress } from '../../components/interactions/LiquidProgress';
import { useToast } from '../../hooks/useToast';
import type { VerificationStatus } from '../../types/chronyx';

const VERIFICATION_TABS: Array<'All' | VerificationStatus> = [
  'All',
  'Pending',
  'Verified',
  'Failed',
  'Inconclusive',
];

export const VerificationPage: React.FC = () => {
  const { addToast } = useToast();
  const [activeTab, setActiveTab] = useState<'All' | VerificationStatus>('All');
  const [strictMode, setStrictMode] = useState(true);
  const [timeoutSeconds, setTimeoutSeconds] = useState('300');

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification Centre"
        description="Verify whether proposed software fixes genuinely resolve original failure behaviour."
        badge="Runner Not Connected"
      />

      {/* Status Filter Tabs */}
      <GlideTabs
        items={VERIFICATION_TABS}
        value={activeTab}
        onChange={setActiveTab}
        layoutId="verification-status-pill"
        ariaLabel="Verification status filter"
      />

      {/* Overview Buckets */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        {[
          { label: 'Pending Verification', icon: Clock },
          { label: 'Verified', icon: CheckCircle2 },
          { label: 'Failed Verification', icon: AlertTriangle },
          { label: 'Inconclusive', icon: HelpCircle },
        ].map((bucket) => {
          const Icon = bucket.icon;
          return (
            <div
              key={bucket.label}
              className="rounded-xl border border-[#DCE7E9] bg-white p-4 shadow-xs"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-[#64757A]">{bucket.label}</span>
                <Icon className="h-4 w-4 text-[#3C5BE7]" />
              </div>
              <p className="mt-3 font-mono text-2xl font-semibold text-[#121D20]">—</p>
            </div>
          );
        })}
      </div>

      {/* Main Split: Results & Configuration */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-8">
          <div className="rounded-xl border border-[#DCE7E9] bg-white p-5 shadow-xs">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-[#121D20]">Verification History & Results</h2>
              <StatusBadge label={`Filter: ${activeTab}`} />
            </div>
            <EmptyState
              glyph="verification"
              title="Verification results will appear here after integration."
              description="Connect a verification runner to compare original failure behaviour against proposed patches."
            />
          </div>

          {/* Detail Structure */}
          <div className="rounded-xl border border-[#DCE7E9] bg-white p-5 shadow-xs">
            <h2 className="mb-4 text-sm font-semibold text-[#121D20]">Verification Comparison Structure</h2>
            <div className="grid gap-4 sm:grid-cols-2">
              {[
                'Original Failure Behaviour',
                'Proposed Corrected Behaviour',
                'Test Comparison',
                'Execution Results',
                'Evidence References',
                'Verification Summary',
              ].map((section) => (
                <div
                  key={section}
                  className="rounded-lg border border-dashed border-[#DCE7E9] bg-[#F5F9FA] p-4"
                >
                  <p className="text-xs font-medium text-[#121D20]">{section}</p>
                  <p className="mt-1 text-[11px] text-[#64757A]">Awaiting verification run</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Verification Configuration */}
        <div className="rounded-xl border border-[#DCE7E9] bg-white p-5 lg:col-span-4 h-fit shadow-xs">
          <div className="mb-4 flex items-center gap-2 border-b border-[#DCE7E9] pb-3">
            <Sliders className="h-4 w-4 text-[#3C5BE7]" />
            <h2 className="text-sm font-semibold text-[#121D20]">Verification Configuration</h2>
          </div>
          <div className="space-y-4">
            <LiquidProgress value={null} label="Verification Confidence" />
            <div className="flex items-center justify-between text-xs text-[#121D20]">
              <span>Strict Regression Gate</span>
              <ToggleSquash
                checked={strictMode}
                onChange={setStrictMode}
                label="Strict Regression Gate"
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-[#121D20]">
                Execution Timeout (seconds)
              </label>
              <input
                type="number"
                value={timeoutSeconds}
                onChange={(e) => setTimeoutSeconds(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-2 text-xs font-mono text-[#121D20] focus:border-[#24D2E9] focus:outline-none"
              />
            </div>
            <button
              type="button"
              onClick={() =>
                addToast({
                  title: 'Configuration updated locally',
                  description: 'Connect a verification backend to persist runner settings.',
                  variant: 'info',
                })
              }
              className="w-full rounded-lg bg-[#24D2E9] py-2 text-xs font-semibold text-[#121D20] hover:bg-[#1EC0D6] transition-colors"
            >
              Save Local Preferences
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
