import React, { useState } from 'react';
import { FileText, Search, Download } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { useToast } from '../../hooks/useToast';
import type { ReportCategory } from '../../types/chronyx';

const REPORT_CATEGORIES: Array<'All' | ReportCategory> = [
  'All',
  'Investigation Reports',
  'Verification Reports',
  'Evidence Summaries',
  'Project Reports',
  'Historical Reports',
];

export const ReportsPage: React.FC = () => {
  const { addToast } = useToast();
  const [category, setCategory] = useState<'All' | ReportCategory>('All');
  const [search, setSearch] = useState('');

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports Centre"
        description="Generate, preview, and export structured investigation and verification reports."
        actions={
          <button
            type="button"
            onClick={() =>
              addToast({
                title: 'Export Unavailable',
                description: 'Connect a backend reporting service to generate and export reports.',
                variant: 'warning',
              })
            }
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#101722] px-3.5 py-2 text-xs font-medium text-[#91A0B5] hover:text-white transition-colors"
          >
            <Download className="h-3.5 w-3.5" />
            Export Report
          </button>
        }
      />

      {/* Search & Categories */}
      <div className="space-y-3">
        <div className="relative max-w-md">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#91A0B5]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search reports..."
            className="w-full rounded-lg border border-[#263449] bg-[#101722] py-2 pl-9 pr-3 text-xs text-white placeholder-[#91A0B5]/70 focus:border-[#168BFF] focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap gap-2">
          {REPORT_CATEGORIES.map((cat) => (
            <button
              key={cat}
              type="button"
              onClick={() => setCategory(cat)}
              className={`rounded-lg border px-3 py-1.5 text-xs font-medium transition-colors ${
                category === cat
                  ? 'border-[#168BFF] bg-[#168BFF]/15 text-[#168BFF]'
                  : 'border-[#263449] bg-[#101722] text-[#91A0B5] hover:text-white'
              }`}
            >
              {cat}
            </button>
          ))}
        </div>
      </div>

      {/* Empty State */}
      <EmptyState
        icon={FileText}
        title="No reports generated yet."
        description="Investigation reports, verification summaries, and evidence audits will appear here once backend reporting is connected."
      />
    </div>
  );
};
