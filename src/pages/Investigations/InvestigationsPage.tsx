import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { SearchCode, RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { chronyxApi, type InvestigationRecord } from '../../services/apiClient';

export const InvestigationsPage: React.FC = () => {
  const navigate = useNavigate();
  const [investigations, setInvestigations] = useState<InvestigationRecord[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const loadInvestigations = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const resp = await chronyxApi.listInvestigations({
        status: statusFilter || undefined,
        limit: 50,
      });
      setInvestigations(resp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load investigations');
    } finally {
      setIsLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void loadInvestigations();
  }, [loadInvestigations]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="RCA Investigations"
        description="Browse orchestrated root-cause investigations and inspect evidence-backed findings."
        actions={
          <button
            type="button"
            onClick={() => void loadInvestigations()}
            disabled={isLoading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs font-medium text-white hover:border-[#168BFF]/50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        }
      />

      <div className="rounded-xl border border-[#263449] bg-[#101722] p-4">
        <label className="mb-1 block text-[11px] font-medium text-[#91A0B5]">Status Filter</label>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="w-full max-w-xs rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
        >
          <option value="">All Statuses</option>
          <option value="COMPLETED">COMPLETED</option>
          <option value="PARTIALLY_COMPLETED">PARTIALLY_COMPLETED</option>
          <option value="RUNNING">RUNNING</option>
          <option value="FAILED">FAILED</option>
        </select>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        {isLoading ? (
          <p className="text-xs text-[#91A0B5]">Loading investigations...</p>
        ) : investigations.length === 0 ? (
          <EmptyState
            icon={SearchCode}
            title="No investigations found"
            description="Launch an investigation from the Incident Center."
          />
        ) : (
          <div className="space-y-3">
            {investigations.map((inv) => {
              const primary = inv.rca_result?.primary_root_cause;
              return (
                <button
                  key={inv.investigation_id}
                  type="button"
                  onClick={() => navigate(`/investigations/${inv.investigation_id}`)}
                  className="flex w-full flex-wrap items-center justify-between gap-3 rounded-lg border border-[#263449] bg-[#151F2D] p-4 text-left hover:border-[#168BFF]/50"
                >
                  <div className="space-y-1">
                    <div className="flex items-center gap-2">
                      <span className="font-mono text-xs text-[#168BFF]">{inv.investigation_id}</span>
                      <span className="font-mono text-[11px] text-[#91A0B5]">
                        (Incident: {inv.incident_id})
                      </span>
                    </div>
                    <p className="text-xs text-white">
                      Primary Root Cause:{' '}
                      {primary
                        ? `${primary.service_id} (${primary.score}/100, ${primary.confidence})`
                        : inv.rca_result?.overall_confidence ?? 'Pending'}
                    </p>
                  </div>
                  <StatusBadge
                    label={inv.status}
                    variant={
                      inv.status === 'COMPLETED'
                        ? 'azure'
                        : inv.status === 'FAILED'
                          ? 'warning'
                          : 'neutral'
                    }
                  />
                </button>
              );
            })}
          </div>
        )}
      </section>
    </div>
  );
};
