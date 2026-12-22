import React, { useCallback, useEffect, useState } from 'react';
import { Activity, RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import {
  chronyxApi,
  type LogRecord,
  type TraceDetailResponse,
  type TraceRecord,
} from '../../services/apiClient';

export const TracesPage: React.FC = () => {
  const [traces, setTraces] = useState<TraceRecord[]>([]);
  const [selectedTrace, setSelectedTrace] = useState<TraceDetailResponse | null>(null);
  const [traceLogs, setTraceLogs] = useState<LogRecord[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const loadTraces = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const resp = await chronyxApi.getTraces({ limit: 50 });
      setTraces(resp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load traces');
    } finally {
      setIsLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadTraces();
  }, [loadTraces]);

  const handleSelectTrace = async (traceId: string) => {
    setError(null);
    try {
      const [detail, logsResp] = await Promise.all([
        chronyxApi.getTraceDetail(traceId),
        chronyxApi.getTraceLogs(traceId),
      ]);
      setSelectedTrace(detail);
      setTraceLogs(logsResp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load trace details');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Distributed Trace Explorer"
        description="Inspect persisted distributed traces, span hierarchies, and correlated logs."
        actions={
          <button
            type="button"
            onClick={() => void loadTraces()}
            disabled={isLoading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs font-medium text-white hover:border-[#168BFF]/50 disabled:opacity-50"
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
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <h2 className="mb-3 text-sm font-semibold text-white">Traces ({traces.length})</h2>
          {isLoading ? (
            <p className="text-xs text-[#91A0B5]">Loading traces...</p>
          ) : traces.length === 0 ? (
            <EmptyState
              icon={Activity}
              title="No traces recorded"
              description="Submit spans to POST /api/v1/telemetry/traces to inspect distributed traces."
            />
          ) : (
            <div className="space-y-2 max-h-[480px] overflow-y-auto">
              {traces.map((t) => (
                <button
                  key={t.trace_id}
                  type="button"
                  onClick={() => void handleSelectTrace(t.trace_id)}
                  className="flex w-full items-center justify-between rounded-lg border border-[#263449] bg-[#151F2D] px-3.5 py-2.5 text-left text-xs hover:border-[#168BFF]/50"
                >
                  <div>
                    <p className="font-mono font-medium text-white">{t.trace_id}</p>
                    <p className="text-[11px] text-[#91A0B5]">
                      Root: {t.root_service_id ?? 'Unknown'} | Spans: {t.span_count} | {t.duration_ms.toFixed(1)} ms
                    </p>
                  </div>
                  <StatusBadge
                    label={t.status}
                    variant={t.status === 'ERROR' ? 'warning' : 'neutral'}
                  />
                </button>
              ))}
            </div>
          )}
        </section>

        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-4">
          <h2 className="text-sm font-semibold text-white">Trace Detail & Correlated Logs</h2>
          {!selectedTrace ? (
            <p className="text-xs text-[#91A0B5]">Select a trace to inspect its spans and correlated logs.</p>
          ) : (
            <>
              <div className="rounded-lg border border-[#263449] bg-[#151F2D] p-3 text-xs text-[#91A0B5]">
                <p className="font-mono text-white">{selectedTrace.trace.trace_id}</p>
                <p>
                  Duration: {selectedTrace.trace.duration_ms.toFixed(1)} ms | Spans:{' '}
                  {selectedTrace.spans.length} | Failed: {selectedTrace.failed_span_count}
                </p>
              </div>
              <div className="space-y-1.5 max-h-56 overflow-y-auto">
                {selectedTrace.spans.map((sp) => (
                  <div
                    key={sp.span_id}
                    className="rounded-md border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-medium text-white">
                        {sp.service_id}: {sp.operation_name}
                      </span>
                      <span className="font-mono text-[11px] text-[#91A0B5]">
                        {sp.duration_ms.toFixed(1)} ms ({sp.status})
                      </span>
                    </div>
                    <p className="font-mono text-[10px] text-[#91A0B5]">
                      span={sp.span_id} parent={sp.parent_span_id ?? 'root'}
                    </p>
                  </div>
                ))}
              </div>
              <div>
                <h3 className="mb-2 text-xs font-semibold text-white">
                  Correlated Logs ({traceLogs.length})
                </h3>
                {traceLogs.length === 0 ? (
                  <p className="text-xs text-[#91A0B5]">No logs associated with this trace.</p>
                ) : (
                  <div className="space-y-1.5 max-h-40 overflow-y-auto">
                    {traceLogs.map((lg) => (
                      <div
                        key={lg.id}
                        className="rounded-md border border-[#263449] bg-[#0B111A] px-3 py-2 text-xs"
                      >
                        <span className="font-mono text-[10px] text-[#168BFF]">[{lg.severity}]</span>{' '}
                        <span className="text-white">{lg.message}</span>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </>
          )}
        </section>
      </div>
    </div>
  );
};
