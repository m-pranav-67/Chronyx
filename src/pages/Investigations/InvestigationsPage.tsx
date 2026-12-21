import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { SearchCode, Plus, Search, ArrowUpRight } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { Modal } from '../../components/common/Modal';
import { StatusBadge } from '../../components/common/StatusBadge';
import { useToast } from '../../hooks/useToast';
import type { Investigation, InvestigationStatus } from '../../types/chronyx';

const INVESTIGATION_STATUSES: Array<'All' | InvestigationStatus> = [
  'All',
  'Open',
  'Investigating',
  'Evidence Collected',
  'Root Cause Identified',
  'Patch Under Review',
  'Verified',
  'Failed Verification',
  'Inconclusive',
];

export const InvestigationsPage: React.FC = () => {
  const navigate = useNavigate();
  const { addToast } = useToast();
  const [investigations, setInvestigations] = useState<Investigation[]>([]);
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState<'All' | InvestigationStatus>('All');
  const [modalOpen, setModalOpen] = useState(false);

  const [title, setTitle] = useState('');
  const [summary, setSummary] = useState('');
  const [titleError, setTitleError] = useState('');

  const filtered = investigations.filter((inv) => {
    const matchesSearch = inv.title.toLowerCase().includes(search.toLowerCase());
    const matchesStatus = statusFilter === 'All' || inv.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim()) {
      setTitleError('Investigation title is required.');
      return;
    }
    const id = `inv-${Date.now()}`;
    const created: Investigation = {
      id,
      title: title.trim(),
      projectId: 'unassigned',
      status: 'Open',
      summary: summary.trim() || undefined,
      createdAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
    };
    setInvestigations((prev) => [created, ...prev]);
    setModalOpen(false);
    setTitle('');
    setSummary('');
    setTitleError('');
    addToast({
      title: 'Investigation workspace created locally',
      description: 'Connect a backend service to persist and run automated analysis.',
      variant: 'info',
    });
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Investigations"
        description="Manage software failure investigations, track root cause progress, and access individual workspaces."
        actions={
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
          >
            <Plus className="h-3.5 w-3.5" />
            New Investigation
          </button>
        }
      />

      {/* Search */}
      <div className="relative max-w-md">
        <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#91A0B5]" />
        <input
          type="text"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search investigations..."
          className="w-full rounded-lg border border-[#263449] bg-[#101722] py-2 pl-9 pr-3 text-xs text-white placeholder-[#91A0B5]/70 focus:border-[#168BFF] focus:outline-none"
        />
      </div>

      {/* Status Navigation */}
      <div className="flex flex-wrap gap-2" role="tablist" aria-label="Investigation status filter">
        {INVESTIGATION_STATUSES.map((status) => (
          <button
            key={status}
            type="button"
            onClick={() => setStatusFilter(status)}
            className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
              statusFilter === status
                ? 'border-[#168BFF] bg-[#168BFF]/15 text-[#168BFF]'
                : 'border-[#263449] bg-[#101722] text-[#91A0B5] hover:text-white'
            }`}
          >
            {status}
          </button>
        ))}
      </div>

      {/* Listing or Empty State */}
      {filtered.length === 0 ? (
        <EmptyState
          icon={SearchCode}
          title="Your investigations will appear here."
          description="Create a new investigation workspace to organize failure details, execution traces, evidence, and patch verification."
          actionLabel="New Investigation"
          onAction={() => setModalOpen(true)}
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((inv) => (
            <div
              key={inv.id}
              className="flex flex-col justify-between gap-4 rounded-xl border border-[#263449] bg-[#101722] p-4 sm:flex-row sm:items-center"
            >
              <div>
                <div className="flex items-center gap-2.5">
                  <h3 className="text-sm font-semibold text-white">{inv.title}</h3>
                  <StatusBadge label={inv.status} variant="azure" />
                </div>
                {inv.summary && <p className="mt-1 text-xs text-[#91A0B5]">{inv.summary}</p>}
              </div>
              <button
                type="button"
                onClick={() => navigate(`/investigations/${inv.id}`)}
                className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-1.5 text-xs font-medium text-white hover:border-[#168BFF] transition-colors"
              >
                Open Workspace
                <ArrowUpRight className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* New Investigation Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title="New Investigation"
        description="Initialize a structured investigation workspace."
      >
        <form onSubmit={handleCreate} className="space-y-4">
          <div>
            <label className="block text-xs font-medium text-white">Investigation Title</label>
            <input
              type="text"
              value={title}
              onChange={(e) => setTitle(e.target.value)}
              placeholder="Describe the failure to investigate"
              className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white placeholder-[#91A0B5]/60 focus:border-[#168BFF] focus:outline-none"
            />
            {titleError && <p className="mt-1 text-[11px] text-amber-400">{titleError}</p>}
          </div>
          <div>
            <label className="block text-xs font-medium text-white">Initial Summary (Optional)</label>
            <textarea
              rows={3}
              value={summary}
              onChange={(e) => setSummary(e.target.value)}
              placeholder="Observed symptoms or context..."
              className="mt-1.5 w-full rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white placeholder-[#91A0B5]/60 focus:border-[#168BFF] focus:outline-none"
            />
          </div>
          <div className="flex justify-end gap-2.5 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-lg border border-[#263449] bg-[#151F2D] px-4 py-2 text-xs font-medium text-[#91A0B5] hover:text-white"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-lg bg-[#168BFF] px-4 py-2 text-xs font-medium text-white hover:bg-[#0866D9]"
            >
              Create Workspace
            </button>
          </div>
        </form>
      </Modal>
    </div>
  );
};
