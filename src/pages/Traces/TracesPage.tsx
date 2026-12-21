import React, { useState } from 'react';
import { Activity, Search, ChevronDown, ChevronRight, Layers, Terminal } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';

export const TracesPage: React.FC = () => {
  const [traceIdQuery, setTraceIdQuery] = useState('');
  const [projectFilter, setProjectFilter] = useState('all');
  const [timeRange, setTimeRange] = useState('24h');
  const [statusFilter, setStatusFilter] = useState('all');
  const [hierarchyExpanded, setHierarchyExpanded] = useState(true);
  const [stackExpanded, setStackExpanded] = useState(true);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Execution Trace Explorer"
        description="Inspect execution timelines, function-call hierarchies, and runtime stack traces."
        badge="No Trace Source Connected"
      />

      {/* Filter Bar */}
      <div className="grid gap-3 rounded-xl border border-[#263449] bg-[#101722] p-4 sm:grid-cols-2 lg:grid-cols-4">
        <div className="relative">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-[#91A0B5]" />
          <input
            type="text"
            value={traceIdQuery}
            onChange={(e) => setTraceIdQuery(e.target.value)}
            placeholder="Search by Trace ID..."
            className="w-full rounded-lg border border-[#263449] bg-[#080B12] py-2 pl-9 pr-3 text-xs font-mono text-white placeholder-[#91A0B5]/70 focus:border-[#168BFF] focus:outline-none"
          />
        </div>

        <select
          value={projectFilter}
          onChange={(e) => setProjectFilter(e.target.value)}
          aria-label="Project filter"
          className="rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white focus:border-[#168BFF] focus:outline-none"
        >
          <option value="all">All Projects (None Connected)</option>
        </select>

        <select
          value={timeRange}
          onChange={(e) => setTimeRange(e.target.value)}
          aria-label="Time range"
          className="rounded-lg border border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white focus:border-[#168BFF] focus:outline-none"
        >
          <option value="1h">Last 1 Hour</option>
          <option value="24h">Last 24 Hours</option>
          <option value="7d">Last 7 Days</option>
          <option value="30d">Last 30 Days</option>
        </select>

        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Execution status filter"
          className="rounded-lg border-[#263449] bg-[#080B12] px-3 py-2 text-xs text-white focus:border-[#168BFF] focus:outline-none"
        >
          <option value="all">All Execution Statuses</option>
          <option value="ok">OK</option>
          <option value="error">Error</option>
          <option value="timeout">Timeout</option>
        </select>
      </div>

      {/* Main Split Layout */}
      <div className="grid gap-6 lg:grid-cols-12">
        {/* Trace Listing Area */}
        <div className="rounded-xl border border-[#263449] bg-[#101722] p-5 lg:col-span-4">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Trace Listing</h2>
            <StatusBadge label="0 Traces" />
          </div>
          <EmptyState
            compact
            icon={Activity}
            title="No execution traces available."
            description="Traces will appear here once an instrumented project or telemetry collector is connected."
          />
        </div>

        {/* Execution Timeline & Details */}
        <div className="space-y-4 lg:col-span-8">
          {/* Timeline Canvas */}
          <div className="rounded-xl border border-[#263449] bg-[#101722] p-5">
            <h2 className="mb-3 text-sm font-semibold text-white">Execution Timeline Canvas</h2>
            <EmptyState
              compact
              icon={Activity}
              title="Timeline canvas is empty."
              description="Select a trace to visualize span durations, async boundaries, and failure points."
            />
          </div>

          {/* Function-Call Hierarchy */}
          <div className="rounded-xl border border-[#263449] bg-[#101722]">
            <button
              type="button"
              onClick={() => setHierarchyExpanded((v) => !v)}
              className="flex w-full items-center justify-between px-5 py-3.5 text-left"
            >
              <div className="flex items-center gap-2">
                <Layers className="h-4 w-4 text-[#168BFF]" />
                <span className="text-sm font-semibold text-white">Function-Call Hierarchy</span>
              </div>
              {hierarchyExpanded ? (
                <ChevronDown className="h-4 w-4 text-[#91A0B5]" />
              ) : (
                <ChevronRight className="h-4 w-4 text-[#91A0B5]" />
              )}
            </button>
            {hierarchyExpanded && (
              <div className="border-t border-[#263449] p-5">
                <p className="text-xs text-[#91A0B5]">
                  No call hierarchy loaded. Select an execution trace to inspect nested frames.
                </p>
              </div>
            )}
          </div>

          {/* Stack Trace Viewer */}
          <div className="rounded-xl border border-[#263449] bg-[#101722]">
            <button
              type="button"
              onClick={() => setStackExpanded((v) => !v)}
              className="flex w-full items-center justify-between px-5 py-3.5 text-left"
            >
              <div className="flex items-center gap-2">
                <Terminal className="h-4 w-4 text-[#168BFF]" />
                <span className="text-sm font-semibold text-white">Stack Trace & Related Evidence</span>
              </div>
              {stackExpanded ? (
                <ChevronDown className="h-4 w-4 text-[#91A0B5]" />
              ) : (
                <ChevronRight className="h-4 w-4 text-[#91A0B5]" />
              )}
            </button>
            {stackExpanded && (
              <div className="border-t border-[#263449] p-5">
                <p className="text-xs text-[#91A0B5]">
                  No stack trace or linked evidence available.
                </p>
              </div>
            )}
          </div>
        </div>
      </div>
    </div>
  );
};
