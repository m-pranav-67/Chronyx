import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { RefreshCw, ShieldCheck } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { remediationApi } from '../../services/remediationApi';

export const RemediationCenterPage: React.FC = () => {
  const navigate = useNavigate();
  const [counts, setCounts] = useState({
    recommendations: 0,
    pendingApprovals: 0,
    executions: 0,
    recoveries: 0,
    rollbacks: 0,
  });
  const [error, setError] = useState<string | null>(null);

  const loadSummary = useCallback(async () => {
    setError(null);
    try {
      const [recs, aprs, execs, recovs, rbks] = await Promise.all([
        remediationApi.listRecommendations({ limit: 50 }),
        remediationApi.listApprovals({ status: 'PENDING', limit: 50 }),
        remediationApi.listExecutions({ limit: 50 }),
        remediationApi.listRecoveries(50),
        remediationApi.listRollbacks(50),
      ]);
      setCounts({
        recommendations: recs.returned_count,
        pendingApprovals: aprs.returned_count,
        executions: execs.returned_count,
        recoveries: recovs.returned_count,
        rollbacks: rbks.returned_count,
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load remediation summary');
    }
  }, []);

  useEffect(() => {
    void loadSummary();
  }, [loadSummary]);

  const cards = [
    { label: 'Recommendations', value: counts.recommendations, path: '/remediation/recommendations' },
    { label: 'Pending Approvals', value: counts.pendingApprovals, path: '/remediation/approvals' },
    { label: 'Executions', value: counts.executions, path: '/remediation/executions' },
    { label: 'Recovery Verifications', value: counts.recoveries, path: '/remediation/recovery' },
    { label: 'Rollbacks', value: counts.rollbacks, path: '/remediation/recovery' },
  ];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Remediation Center"
        description="Controlled, human-approved remediation lifecycle from recommendation through recovery verification."
        actions={
          <button
            type="button"
            onClick={() => void loadSummary()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs font-medium text-white hover:border-[#168BFF]/50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        }
      />

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
        {cards.map((c) => (
          <button
            key={c.label}
            type="button"
            onClick={() => navigate(c.path)}
            className="rounded-xl border border-[#263449] bg-[#101722] p-4 text-left hover:border-[#168BFF]/50"
          >
            <div className="flex items-center justify-between">
              <span className="text-xs font-medium text-[#91A0B5]">{c.label}</span>
              <ShieldCheck className="h-4 w-4 text-[#168BFF]" />
            </div>
            <p className="mt-3 font-mono text-2xl font-semibold text-white">{c.value}</p>
          </button>
        ))}
      </div>
    </div>
  );
};
