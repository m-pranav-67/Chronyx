import React, { useCallback, useEffect, useState } from 'react';
import { ShieldCheck, RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import {
  chronyxApi,
  type RuntimeDependencyRecord,
  type RuntimeHealthEvaluation,
} from '../../services/apiClient';

export const EvidencePage: React.FC = () => {
  const [healthList, setHealthList] = useState<RuntimeHealthEvaluation[]>([]);
  const [deps, setDeps] = useState<RuntimeDependencyRecord[]>([]);
  const [selectedHealth, setSelectedHealth] = useState<RuntimeHealthEvaluation | null>(null);
  const [isEvaluating, setIsEvaluating] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const loadData = useCallback(async () => {
    setError(null);
    try {
      const [h, d] = await Promise.all([
        chronyxApi.getRuntimeHealth(),
        chronyxApi.getRuntimeDependencies(),
      ]);
      setHealthList(h);
      setDeps(d);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load runtime evidence');
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleEvaluate = async () => {
    setIsEvaluating(true);
    setError(null);
    try {
      const updated = await chronyxApi.evaluateRuntimeHealth();
      setHealthList(updated);
      if (selectedHealth) {
        const match = updated.find((u) => u.service_id === selectedHealth.service_id);
        setSelectedHealth(match ?? null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Health evaluation failed');
    } finally {
      setIsEvaluating(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operational Evidence & Runtime Health"
        description="Evidence-backed runtime health evaluations and observed vs. declared dependencies."
        actions={
          <button
            type="button"
            onClick={() => void handleEvaluate()}
            disabled={isEvaluating}
            className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] disabled:opacity-50"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${isEvaluating ? 'animate-spin' : ''}`} />
            {isEvaluating ? 'Evaluating...' : 'Evaluate Health'}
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
          <h2 className="text-sm font-semibold text-white">Runtime Health ({healthList.length})</h2>
          {healthList.length === 0 ? (
            <EmptyState
              icon={ShieldCheck}
              title="No services evaluated"
              description="Load a service inventory and click Evaluate Health."
            />
          ) : (
            <div className="space-y-2">
              {healthList.map((h) => (
                <button
                  key={h.service_id}
                  type="button"
                  onClick={() => setSelectedHealth(h)}
                  className="flex w-full items-center justify-between rounded-lg border border-[#263449] bg-[#151F2D] px-3.5 py-2.5 text-left text-xs hover:border-[#168BFF]/50"
                >
                  <div>
                    <p className="font-mono font-medium text-white">{h.service_id}</p>
                    <p className="text-[11px] text-[#91A0B5]">{h.reason}</p>
                  </div>
                  <StatusBadge
                    label={h.status}
                    variant={
                      h.status === 'HEALTHY'
                        ? 'azure'
                        : h.status === 'DEGRADED' || h.status === 'UNAVAILABLE'
                          ? 'warning'
                          : 'neutral'
                    }
                  />
                </button>
              ))}
            </div>
          )}

          {selectedHealth && (
            <div className="rounded-lg border border-[#263449] bg-[#0B111A] p-3 text-xs space-y-1.5">
              <p className="font-semibold text-white">
                Evidence for {selectedHealth.service_id} ({selectedHealth.evidence_count} items)
              </p>
              {selectedHealth.evidence.length === 0 ? (
                <p className="text-[#91A0B5]">No telemetry evidence recorded.</p>
              ) : (
                selectedHealth.evidence.map((ev, idx) => (
                  <div key={idx} className="border-t border-[#263449] pt-1.5 text-[#91A0B5]">
                    <span className="font-mono text-white">{ev.source}</span>: {ev.observed_value}{' '}
                    (threshold: {ev.threshold ?? 'N/A'}) — {ev.explanation}
                  </div>
                ))
              )}
            </div>
          )}
        </section>

        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
          <h2 className="text-sm font-semibold text-white">
            Runtime Dependencies ({deps.length})
          </h2>
          {deps.length === 0 ? (
            <p className="text-xs text-[#91A0B5]">
              No declared or observed dependencies recorded yet.
            </p>
          ) : (
            <div className="space-y-2 max-h-[460px] overflow-y-auto">
              {deps.map((d, idx) => (
                <div
                  key={`${d.source_service_id}-${d.target_service_id}-${idx}`}
                  className="rounded-lg border border-[#263449] bg-[#151F2D] px-3.5 py-2.5 text-xs"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono text-white">
                      {d.source_service_id} → {d.target_service_id}
                    </span>
                    <StatusBadge
                      label={d.classification}
                      variant={
                        d.classification === 'OBSERVED'
                          ? 'azure'
                          : d.classification === 'UNVERIFIED'
                            ? 'warning'
                            : 'neutral'
                      }
                    />
                  </div>
                  <p className="mt-1 text-[11px] text-[#91A0B5]">
                    {d.evidence_summary} (observations: {d.observation_count})
                  </p>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
};
