import React, { useCallback, useEffect, useState } from 'react';
import { useParams } from 'react-router-dom';
import { RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import {
  chronyxApi,
  type EvidenceCollection,
  type InvestigationRecord,
  type RCAGraphResponse,
  type RCATimelineEvent,
} from '../../services/apiClient';

export const InvestigationDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const [record, setRecord] = useState<InvestigationRecord | null>(null);
  const [evidence, setEvidence] = useState<EvidenceCollection | null>(null);
  const [graph, setGraph] = useState<RCAGraphResponse | null>(null);
  const [timeline, setTimeline] = useState<RCATimelineEvent[]>([]);
  const [typeFilter, setTypeFilter] = useState<string>('');
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    if (!id) return;
    setError(null);
    try {
      const [inv, ev, gr, tl] = await Promise.all([
        chronyxApi.getInvestigation(id),
        chronyxApi.getInvestigationEvidence(id),
        chronyxApi.getInvestigationGraph(id),
        chronyxApi.getInvestigationTimeline(id),
      ]);
      setRecord(inv);
      setEvidence(ev);
      setGraph(gr);
      setTimeline(tl);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load investigation');
    }
  }, [id]);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  // Bounded polling while RUNNING or PENDING
  useEffect(() => {
    if (!record || (record.status !== 'RUNNING' && record.status !== 'PENDING')) return;
    const timer = window.setInterval(() => void loadAll(), 3000);
    return () => window.clearInterval(timer);
  }, [record, loadAll]);

  const filteredEvidence = (evidence?.items ?? []).filter(
    (item) => !typeFilter || item.evidence_type === typeFilter
  );

  return (
    <div className="space-y-6">
      <PageHeader
        title={`Investigation ${id ?? ''}`}
        description="Evidence-backed root cause analysis, candidate ranking, and propagation timeline."
        badge={record?.status ?? 'Loading'}
        actions={
          <button
            type="button"
            onClick={() => void loadAll()}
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

      {record && (
        <>
          {/* Summary */}
          <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="text-sm font-semibold text-white">Investigation Summary</h2>
              <StatusBadge
                label={record.rca_result?.overall_confidence ?? 'INCONCLUSIVE'}
                variant={record.rca_result?.overall_confidence === 'HIGH' ? 'azure' : 'neutral'}
              />
            </div>
            <p className="text-xs text-[#91A0B5]">
              Incident: <span className="font-mono text-white">{record.incident_id}</span> | Stage:{' '}
              <span className="font-mono text-white">{record.current_stage ?? 'N/A'}</span>
            </p>
            {record.rca_result?.primary_root_cause ? (
              <div className="rounded-lg border border-[#168BFF]/40 bg-[#168BFF]/10 p-3 text-xs text-white">
                Primary Root Cause:{' '}
                <span className="font-mono font-semibold">
                  {record.rca_result.primary_root_cause.service_id}
                </span>{' '}
                — Score {record.rca_result.primary_root_cause.score}/100 (
                {record.rca_result.primary_root_cause.confidence})
              </div>
            ) : (
              <p className="text-xs text-[#91A0B5]">
                No primary root cause established (insufficient evidence).
              </p>
            )}
          </section>

          {/* Ranked Candidates */}
          <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
            <h2 className="text-sm font-semibold text-white">
              Root Cause Candidates ({record.rca_result?.ranked_candidates.length ?? 0})
            </h2>
            <div className="space-y-2">
              {(record.rca_result?.ranked_candidates ?? []).map((c) => (
                <div
                  key={c.candidate_id}
                  className="rounded-lg border border-[#263449] bg-[#151F2D] p-3 text-xs space-y-1"
                >
                  <div className="flex items-center justify-between">
                    <span className="font-mono font-semibold text-white">{c.service_id}</span>
                    <span className="font-mono text-[#168BFF]">
                      {c.score}/100 · {c.classification} · {c.confidence}
                    </span>
                  </div>
                  <p className="text-[#91A0B5]">{c.explanation}</p>
                </div>
              ))}
            </div>
          </section>

          {/* Propagation Paths */}
          {graph && graph.propagation_paths.length > 0 && (
            <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-2">
              <h2 className="text-sm font-semibold text-white">Probable Propagation Paths</h2>
              {graph.propagation_paths.map((p, idx) => (
                <div
                  key={idx}
                  className="rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 font-mono text-xs text-white"
                >
                  {p.ordered_path.join(' → ')} ({p.relationship_type})
                </div>
              ))}
            </section>
          )}

          {/* Evidence Explorer & Timeline */}
          <div className="grid gap-6 lg:grid-cols-2">
            <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
              <div className="flex items-center justify-between">
                <h2 className="text-sm font-semibold text-white">
                  Evidence ({filteredEvidence.length})
                </h2>
                <select
                  value={typeFilter}
                  onChange={(e) => setTypeFilter(e.target.value)}
                  className="rounded-md border border-[#263449] bg-[#151F2D] px-2 py-1 text-xs text-white"
                >
                  <option value="">All Types</option>
                  {Object.keys(evidence?.counts_by_type ?? {}).map((t) => (
                    <option key={t} value={t}>
                      {t}
                    </option>
                  ))}
                </select>
              </div>
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {filteredEvidence.map((ev) => (
                  <div
                    key={ev.evidence_id}
                    className="rounded-md border border-[#263449] bg-[#151F2D] p-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between text-[11px] text-[#91A0B5]">
                      <span className="font-mono text-[#168BFF]">{ev.evidence_type}</span>
                      <span>{ev.service_id}</span>
                    </div>
                    <p className="mt-1 text-white">{ev.description}</p>
                  </div>
                ))}
              </div>
            </section>

            <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3">
              <h2 className="text-sm font-semibold text-white">
                Investigation Timeline ({timeline.length})
              </h2>
              <div className="space-y-2 max-h-80 overflow-y-auto">
                {timeline.map((evt, idx) => (
                  <div
                    key={idx}
                    className="rounded-md border border-[#263449] bg-[#151F2D] p-2.5 text-xs"
                  >
                    <div className="flex items-center justify-between text-[11px] text-[#91A0B5]">
                      <span className="font-mono text-white">{evt.event_type}</span>
                      <span>{new Date(evt.timestamp).toLocaleTimeString()}</span>
                    </div>
                    <p className="mt-1 text-[#91A0B5]">{evt.description}</p>
                  </div>
                ))}
              </div>
            </section>
          </div>
        </>
      )}
    </div>
  );
};
