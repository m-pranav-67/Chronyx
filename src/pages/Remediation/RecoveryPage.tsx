import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import {
  remediationApi,
  type RecoveryVerification,
  type RollbackRecord,
} from '../../services/remediationApi';

export const RecoveryPage: React.FC = () => {
  const [verifications, setVerifications] = useState<RecoveryVerification[]>([]);
  const [rollbacks, setRollbacks] = useState<RollbackRecord[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const [v, r] = await Promise.all([
        remediationApi.listRecoveries(50),
        remediationApi.listRollbacks(50),
      ]);
      setVerifications(v.items);
      setRollbacks(r.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load recovery data');
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Recovery & Rollback Center"
        description="Evidence-backed post-remediation recovery verification and rollback tracking."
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

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">
            Recovery Verifications ({verifications.length})
          </h2>
          {verifications.length === 0 ? (
            <p className="text-xs text-[#91A0B5]">No recovery verifications recorded.</p>
          ) : (
            verifications.map((v) => (
              <div
                key={v.verification_id}
                className="rounded-lg border border-[#263449] bg-[#151F2D] p-3 text-xs space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-[#168BFF]">{v.target_service_id}</span>
                  <StatusBadge
                    label={v.verification_status}
                    variant={v.verification_status === 'RECOVERED' ? 'azure' : 'warning'}
                  />
                </div>
                <p className="text-[#91A0B5]">{v.explanation}</p>
              </div>
            ))
          )}
        </section>

        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">
            Rollback Tracking ({rollbacks.length})
          </h2>
          {rollbacks.length === 0 ? (
            <p className="text-xs text-[#91A0B5]">No rollback recommendations recorded.</p>
          ) : (
            rollbacks.map((rbk) => (
              <div
                key={rbk.rollback_id}
                className="rounded-lg border border-[#263449] bg-[#151F2D] p-3 text-xs space-y-1"
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-white">{rbk.proposed_action}</span>
                  <StatusBadge label={rbk.rollback_status} variant="neutral" />
                </div>
                <p className="text-[#91A0B5]">{rbk.reason}</p>
              </div>
            ))
          )}
        </section>
      </div>
    </div>
  );
};
