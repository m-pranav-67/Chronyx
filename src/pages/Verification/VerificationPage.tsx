import React, { useState } from 'react';
import { ShieldCheck, Clock, CheckCircle2, AlertTriangle, HelpCircle, Sliders } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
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
      <div className="flex flex-wrap gap-2">
        {VERIFICATION_TABS.map((tab) => (
          <button
            key={tab}
            type="button"
            onClick={() => setActiveTab(tab)}
            className={`rounded-lg border px-3.5 py-1.5 text-xs font-medium transition-colors ${
              activeTab === tab
                ? 'border-[#168BFF] bg-[#168BFF]/15 text-[#168BFF]'
                : 'border-[#263449] bg-[#101722] text-[#91A0B5] hover:text-white'
            }`}
          >
            {tab}
          </button>
        ))}
      </div>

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
              className="rounded-xl border border-[#263449] bg-[#101722] p-4"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-[#91A0B5]">{bucket.label}</span>
                <Icon className="h-4 w-4 text-[#168BFF]" />
              </div>
              <p className="mt-3 font-mono text-2xl font-semibold text-white">—</p>
            </div>
          );
        })}
      </div>

      {/* Main Split: Results & Configuration */}
      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-8">
          <div className="rounded-xl border border-[#263449] bg-[#101722] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white">Verification History & Results</h2>
              <StatusBadge label={`Filter: ${activeTab}`} />
            </div>
            <EmptyState
              icon={ShieldCheck}
              title="Verification results will appear here after integration."
              description="Connect a verification runner to compare original failure behaviour against proposed patches."
            />
          </div>

          {/* Detail Structure */}
          <div className="rounded-xl border border-[#263449] bg-[#101722] p-5">
            <h2 className="mb-4 text-sm font-semibold text-white">Verification Comparison Structure</h2>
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
                  className="rounded-lg border border-dashed border-[#263449] bg-[#080B12] p-4"
                >
                  <p className="text-xs font-medium text-white">{section}</p>
                  <p className="mt-1 text-[11px] text-[#91A0B5]">Awaiting verification run</p>
                </div>
              ))}
            </div>
          </div>
        </div>

        {/* Verification Configuration */}
        <div className="rounded-xl border border-[#263449] bg-[#101722] p-5 lg:col-span-4 h-fit">
          <div className="mb-4 flex items-center gap-2 border-b border-[#263449] pb-3">
            <Sliders className="h-4 w-4 text-[#168BFF]" />
            <h2 className="text-sm font-semibold text-white">Verification Configuration</h2>
          </div>
          <div className="space-y-4">
            <label className="flex items-center justify-between text-xs text-white">
              <span>Strict Regression Gate</span>
              <input
                type="checkbox"
                checked={strictMode}
                onChange={(e) => setStrictMode(e.target.checked)}
                className="h-4 w-4 accent-[#168BFF]"
              />
            </label>
            <div>
              <label className="block text-xs font-medium text-white">
                Execution Timeout (seconds)
              </label>
              <input
                type="number"
                value={timeoutSeconds}
                onChange={(e) => setTimeoutSeconds(e.target.value)}
                className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs font-mono text-white focus:border-[#168BFF] focus:outline-none"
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
              className="w-full rounded-lg bg-[#168BFF] py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
            >
              Save Local Preferences
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};
