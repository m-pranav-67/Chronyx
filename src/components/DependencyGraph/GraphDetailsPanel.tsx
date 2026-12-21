import React from 'react';
import type { ServiceGraphDetailsResponse } from './types';

interface GraphDetailsPanelProps {
  details: ServiceGraphDetailsResponse | null;
  isLoading: boolean;
  error: string | null;
}

export const GraphDetailsPanel: React.FC<GraphDetailsPanelProps> = ({
  details,
  isLoading,
  error,
}) => {
  if (isLoading) {
    return (
      <div className="rounded-lg border border-[#263449] bg-[#151F2D] p-3 text-xs text-[#91A0B5]">
        Loading service dependency details...
      </div>
    );
  }

  if (error) {
    return (
      <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-xs text-red-200">
        {error}
      </div>
    );
  }

  if (!details) {
    return (
      <div className="rounded-lg border border-[#263449] bg-[#151F2D] p-3 text-xs text-[#91A0B5]">
        Click any service node in the graph to inspect its direct and transitive relationships.
      </div>
    );
  }

  return (
    <div className="rounded-lg border border-[#263449] bg-[#151F2D] p-4 text-xs text-[#91A0B5] space-y-2">
      <div className="flex items-center justify-between">
        <div>
          <span className="font-semibold text-white">{details.name}</span>
          <span className="ml-2 font-mono text-[11px] text-[#91A0B5]">({details.service_id})</span>
        </div>
        <span className="rounded bg-[#101722] px-2 py-0.5 font-mono text-[10px] uppercase text-white">
          {details.status}
        </span>
      </div>
      <div className="grid gap-2 sm:grid-cols-2">
        <div>
          <p className="font-medium text-emerald-300">Direct Dependencies</p>
          <p className="font-mono">{details.direct_dependencies.join(', ') || 'None'}</p>
        </div>
        <div>
          <p className="font-medium text-emerald-400/80">Transitive Dependencies</p>
          <p className="font-mono">{details.transitive_dependencies.join(', ') || 'None'}</p>
        </div>
        <div>
          <p className="font-medium text-amber-300">Direct Dependents (Upstream)</p>
          <p className="font-mono">{details.dependent_services.join(', ') || 'None'}</p>
        </div>
        <div>
          <p className="font-medium text-amber-400/80">Transitive Dependents</p>
          <p className="font-mono">{details.transitive_dependents.join(', ') || 'None'}</p>
        </div>
      </div>
    </div>
  );
};
