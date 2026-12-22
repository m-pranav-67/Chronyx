import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import { remediationApi, type ApprovalRequest } from '../../services/remediationApi';

export const ApprovalsPage: React.FC = () => {
  const [approvals, setApprovals] = useState<ApprovalRequest[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [decisionBy, setDecisionBy] = useState<string>('lead-operator');
  const [rejectReason, setRejectReason] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const resp = await remediationApi.listApprovals({
        status: statusFilter || undefined,
        limit: 50,
      });
      setApprovals(resp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load approvals');
    }
  }, [statusFilter]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleApprove = async (approvalId: string) => {
    if (!decisionBy.trim()) return;
    setError(null);
    try {
      await remediationApi.approve(approvalId, decisionBy.trim());
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Approval failed');
    }
  };

  const handleReject = async (approvalId: string) => {
    if (!decisionBy.trim() || !rejectReason.trim()) {
      setError('Decision maker and rejection reason are required.');
      return;
    }
    setError(null);
    try {
      await remediationApi.reject(approvalId, decisionBy.trim(), rejectReason.trim());
      setRejectReason('');
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Rejection failed');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Approval Queue"
        description="Human-in-the-loop authorization for risk-assessed remediation recommendations."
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

      <div className="grid gap-3 rounded-xl border border-[#263449] bg-[#101722] p-4 sm:grid-cols-3">
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
        >
          <option value="">All Statuses</option>
          <option value="PENDING">PENDING</option>
          <option value="APPROVED">APPROVED</option>
          <option value="REJECTED">REJECTED</option>
          <option value="CANCELLED">CANCELLED</option>
          <option value="EXPIRED">EXPIRED</option>
        </select>
        <input
          value={decisionBy}
          onChange={(e) => setDecisionBy(e.target.value)}
          placeholder="Decision maker identity"
          className="rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
        />
        <input
          value={rejectReason}
          onChange={(e) => setRejectReason(e.target.value)}
          placeholder="Rejection reason (required to reject)"
          className="rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
        />
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
        {approvals.length === 0 ? (
          <p className="text-xs text-[#91A0B5]">No approval requests found.</p>
        ) : (
          approvals.map((a) => (
            <div
              key={a.approval_id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#263449] bg-[#151F2D] p-4 text-xs"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[#168BFF]">{a.approval_id}</span>
                  <StatusBadge label={a.status} variant={a.status === 'APPROVED' ? 'azure' : 'neutral'} />
                </div>
                <p className="text-white">
                  {a.action_category} on <span className="font-mono">{a.target_service_id}</span>
                </p>
                <p className="text-[#91A0B5]">
                  Requested by {a.requested_by} | Expires: {new Date(a.expires_at).toLocaleString()}
                </p>
              </div>
              {a.status === 'PENDING' && (
                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    onClick={() => void handleApprove(a.approval_id)}
                    className="rounded-lg bg-[#168BFF] px-3 py-1.5 font-medium text-white"
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    onClick={() => void handleReject(a.approval_id)}
                    className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-1.5 font-medium text-red-200"
                  >
                    Reject
                  </button>
                </div>
              )}
            </div>
          ))
        )}
      </section>
    </div>
  );
};
