import React, { useCallback, useEffect, useState } from 'react';
import { Play, RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import { remediationApi, type ExecutionRequest } from '../../services/remediationApi';

export const ExecutionsPage: React.FC = () => {
  const [executions, setExecutions] = useState<ExecutionRequest[]>([]);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setError(null);
    try {
      const resp = await remediationApi.listExecutions({ limit: 50 });
      setExecutions(resp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load executions');
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  const handleRun = async (executionId: string) => {
    setError(null);
    try {
      await remediationApi.runExecution(executionId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Execution failed');
    }
  };

  const handleVerify = async (executionId: string) => {
    setError(null);
    try {
      await remediationApi.verifyRecovery(executionId);
      await load();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Verification failed');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Execution Center"
        description="Controlled and simulated remediation executions with preflight validation."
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

      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
        {executions.length === 0 ? (
          <p className="text-xs text-[#91A0B5]">No executions queued yet.</p>
        ) : (
          executions.map((ex) => (
            <div
              key={ex.execution_id}
              className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#263449] bg-[#151F2D] p-4 text-xs"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span className="font-mono text-[#168BFF]">{ex.execution_id}</span>
                  <StatusBadge label={ex.execution_mode} variant="neutral" />
                  <StatusBadge label={ex.status} variant={ex.status === 'SUCCEEDED' || ex.status === 'SIMULATED' ? 'azure' : 'warning'} />
                </div>
                <p className="text-white">
                  {ex.action_category} on <span className="font-mono">{ex.target_service_id}</span>
                </p>
              </div>
              <div className="flex items-center gap-2">
                {ex.status === 'QUEUED' && (
                  <button
                    type="button"
                    onClick={() => void handleRun(ex.execution_id)}
                    className="inline-flex items-center gap-1 rounded-lg bg-[#168BFF] px-3 py-1.5 font-medium text-white"
                  >
                    <Play className="h-3 w-3" />
                    Run
                  </button>
                )}
                {(ex.status === 'SUCCEEDED' || ex.status === 'SIMULATED') && (
                  <button
                    type="button"
                    onClick={() => void handleVerify(ex.execution_id)}
                    className="rounded-lg border border-[#263449] bg-[#101722] px-3 py-1.5 font-medium text-white"
                  >
                    Verify Recovery
                  </button>
                )}
              </div>
            </div>
          ))
        )}
      </section>
    </div>
  );
};
