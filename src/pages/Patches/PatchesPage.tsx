import React, { useState } from 'react';
import Editor from '@monaco-editor/react';
import { FileDiff, Search, Check, X, RotateCcw, GitCompare } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { ProgressActionButton, type ActionProgressState } from '../../components/interactions/ProgressActionButton';
import { useToast } from '../../hooks/useToast';

export const PatchesPage: React.FC = () => {
  const { addToast } = useToast();
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('all');
  const [beforeCode, setBeforeCode] = useState('');
  const [afterCode, setAfterCode] = useState('');
  const [submitState, setSubmitState] = useState<ActionProgressState>('idle');

  const handlePatchAction = (actionName: string) => {
    addToast({
      title: `${actionName} — Backend Required`,
      description:
        'No repository or verification backend is connected. This action will execute once integrated.',
      variant: 'warning',
    });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Patch Inspector"
        description="Compare proposed code changes side-by-side and review patches before verification."
        badge="No Repository Connected"
        actions={
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => handlePatchAction('Compare Versions')}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#101722] px-3 py-2 text-xs font-medium text-white hover:border-[#364966]"
            >
              <GitCompare className="h-3.5 w-3.5 text-[#168BFF]" />
              Compare Versions
            </button>
            <ProgressActionButton
              state={submitState}
              idleLabel="Submit Patch"
              loadingLabel="Checking Backend..."
              errorLabel="Backend Required"
              onClick={() => {
                setSubmitState('loading');
                setTimeout(() => {
                  setSubmitState('error');
                  handlePatchAction('Submit Patch');
                }, 450);
              }}
            />
          </div>
        }
      />

      {/* Search & Filters */}
      <div className="flex flex-col gap-3 sm:flex-row sm:items-center">
        <div className="relative max-w-sm flex-1">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#91A0B5]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search patches..."
            className="w-full rounded-lg border border-[#263449] bg-[#101722] py-2 pl-9 pr-3 text-xs text-white placeholder-[#91A0B5]/70 focus:border-[#168BFF] focus:outline-none"
          />
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Patch status filter"
          className="rounded-lg border border-[#263449] bg-[#101722] px-3 py-2 text-xs text-white focus:border-[#168BFF] focus:outline-none"
        >
          <option value="all">All Patch Statuses</option>
          <option value="under_review">Under Review</option>
          <option value="approved">Approved</option>
          <option value="changes_requested">Changes Requested</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>

      {/* IDE Layout */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Left: Patch & File Navigation */}
        <div className="space-y-4 rounded-xl border border-[#263449] bg-[#101722] p-4 lg:col-span-3">
          <div className="flex items-center justify-between border-b border-[#263449] pb-2.5">
            <h2 className="text-xs font-semibold uppercase tracking-wider text-[#91A0B5]">
              Patches & Files
            </h2>
            <StatusBadge label="0 Patches" />
          </div>
          <EmptyState
            compact
            icon={FileDiff}
            title="No patches loaded."
            description="Proposed patches from connected repositories will appear here."
          />
        </div>

        {/* Center: Before & After Monaco Editors */}
        <div className="space-y-4 lg:col-span-9">
          <div className="grid gap-4 lg:grid-cols-2">
            <div className="overflow-hidden rounded-xl border border-[#DCE7E9] bg-white shadow-xs">
              <div className="border-b border-[#DCE7E9] bg-[#F5F9FA] px-4 py-2 text-xs font-medium text-[#64757A]">
                Before (Original)
              </div>
              <Editor
                height="320px"
                defaultLanguage="typescript"
                theme="light"
                value={beforeCode}
                onChange={(val) => setBeforeCode(val ?? '')}
                options={{
                  minimap: { enabled: false },
                  fontSize: 12,
                  scrollBeyondLastLine: false,
                }}
              />
            </div>

            <div className="overflow-hidden rounded-xl border border-[#DCE7E9] bg-white shadow-xs">
              <div className="border-b border-[#DCE7E9] bg-[#F5F9FA] px-4 py-2 text-xs font-medium text-[#64757A]">
                After (Proposed Patch)
              </div>
              <Editor
                height="320px"
                defaultLanguage="typescript"
                theme="light"
                value={afterCode}
                onChange={(val) => setAfterCode(val ?? '')}
                options={{
                  minimap: { enabled: false },
                  fontSize: 12,
                  scrollBeyondLastLine: false,
                }}
              />
            </div>
          </div>

          {/* Review Actions */}
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#263449] bg-[#101722] p-4">
            <span className="text-xs text-[#91A0B5]">
              Patch review actions require an active backend integration.
            </span>
            <div className="flex flex-wrap gap-2">
              <button
                type="button"
                onClick={() => handlePatchAction('Approve for Verification')}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3 py-1.5 text-xs font-medium text-white hover:bg-[#0866D9]"
              >
                <Check className="h-3.5 w-3.5" />
                Approve for Verification
              </button>
              <button
                type="button"
                onClick={() => handlePatchAction('Request Changes')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-1.5 text-xs font-medium text-white hover:border-[#364966]"
              >
                <RotateCcw className="h-3.5 w-3.5" />
                Request Changes
              </button>
              <button
                type="button"
                onClick={() => handlePatchAction('Reject Patch')}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-1.5 text-xs font-medium text-[#91A0B5] hover:text-white"
              >
                <X className="h-3.5 w-3.5" />
                Reject Patch
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
