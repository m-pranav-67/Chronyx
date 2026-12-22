import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { RefreshCw, ShieldCheck } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { remediationApi, type RemediationRecommendation } from '../../services/remediationApi';

export const RecommendationsPage: React.FC = () => {
  const navigate = useNavigate();
  const [items, setItems] = useState<RemediationRecommendation[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const resp = await remediationApi.listRecommendations({
        status: statusFilter || undefined,
        limit: 50,
      });
      setItems(resp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load recommendations');
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Remediation Recommendations"
        description="Evidence-backed remediation proposals generated from RCA investigations."
        actions={
          <button
            type="button"
            onClick={() => void load()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs font-medium text-white"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        }
      />

      <div className="rounded-xl border border-[#263449] bg-[#101722] p-4">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
        >
          <option value="">All Statuses</option>
          <option value="PROPOSED">PROPOSED</option>
          <option value="SUPERSEDED">SUPERSEDED</option>
          <option value="DISMISSED">DISMISSED</option>
        </select>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        {items.length === 0 ? (
          <EmptyState
            icon={ShieldCheck}
            title="No recommendations found"
            description="Generate recommendations from an RCA investigation."
          />
        ) : (
          <div className="space-y-3">
            {items.map((r) => (
              <button
                key={r.recommendation_id}
                type="button"
                onClick={() => navigate(`/remediation/recommendations/${r.recommendation_id}`)}
                className="flex w-full items-center justify-between rounded-lg border border-[#263449] bg-[#151F2D] p-4 text-left hover:border-[#168BFF]/50"
              >
                <div>
                  <p className="text-sm font-semibold text-white">{r.title}</p>
                  <p className="text-xs text-[#91A0B5]">
                    Target: {r.target_service_id} | Action: {r.action_category} | Reversibility: {r.reversibility}
                  </p>
                </div>
                <StatusBadge label={r.status} variant="azure" />
              </button>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
