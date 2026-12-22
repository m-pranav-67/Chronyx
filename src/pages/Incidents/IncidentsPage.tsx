import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { AlertOctagon, Play, RefreshCw } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { chronyxApi, type Incident } from '../../services/apiClient';

export const IncidentsPage: React.FC = () => {
  const navigate = useNavigate();
  const [incidents, setIncidents] = useState<Incident[]>([]);
  const [statusFilter, setStatusFilter] = useState<string>('');
  const [severityFilter, setSeverityFilter] = useState<string>('');
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [isDetecting, setIsDetecting] = useState<boolean>(false);
  const [startingId, setStartingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadIncidents = useCallback(async () => {
    setIsLoading(true);
    setError(null);
    try {
      const resp = await chronyxApi.listIncidents({
        status: statusFilter || undefined,
        severity: severityFilter || undefined,
        limit: 50,
      });
      setIncidents(resp.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load incidents');
    } finally {
      setIsLoading(false);
    }
  }, [statusFilter, severityFilter]);

  useEffect(() => {
    void loadIncidents();
  }, [loadIncidents]);

  const handleDetect = async () => {
    setIsDetecting(true);
    setError(null);
    try {
      await chronyxApi.detectIncidents();
      await loadIncidents();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Incident detection failed');
    } finally {
      setIsDetecting(false);
    }
  };

  const handleInvestigate = async (incidentId: string) => {
    setStartingId(incidentId);
    setError(null);
    try {
      const res = await chronyxApi.startInvestigation(incidentId);
      navigate(`/investigations/${res.investigation_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to start investigation');
    } finally {
      setStartingId(null);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Incident Center"
        description="Detect, track, and launch agentic RCA investigations for service incidents."
        actions={
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void loadIncidents()}
              disabled={isLoading}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs font-medium text-white hover:border-[#168BFF]/50"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Refresh
            </button>
            <button
              type="button"
              onClick={() => void handleDetect()}
              disabled={isDetecting}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] disabled:opacity-50"
            >
              {isDetecting ? 'Detecting...' : 'Detect Incidents'}
            </button>
          </div>
        }
      />

      <div className="grid gap-3 rounded-xl border border-[#263449] bg-[#101722] p-4 sm:grid-cols-2">
        <div>
          <label className="mb-1 block text-[11px] font-medium text-[#91A0B5]">Status</label>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="w-full rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
          >
            <option value="">All Statuses</option>
            <option value="OPEN">OPEN</option>
            <option value="INVESTIGATING">INVESTIGATING</option>
            <option value="ROOT_CAUSE_IDENTIFIED">ROOT_CAUSE_IDENTIFIED</option>
            <option value="RESOLVED">RESOLVED</option>
            <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
          </select>
        </div>
        <div>
          <label className="mb-1 block text-[11px] font-medium text-[#91A0B5]">Severity</label>
          <select
            value={severityFilter}
            onChange={(e) => setSeverityFilter(e.target.value)}
            className="w-full rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
          >
            <option value="">All Severities</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        {isLoading ? (
          <p className="text-xs text-[#91A0B5]">Loading incidents...</p>
        ) : incidents.length === 0 ? (
          <EmptyState
            icon={AlertOctagon}
            title="No incidents recorded"
            description="Run Detect Incidents after ingesting telemetry, or create an incident via POST /api/v1/incidents."
          />
        ) : (
          <div className="space-y-3">
            {incidents.map((inc) => (
              <div
                key={inc.incident_id}
                className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[#263449] bg-[#151F2D] p-4"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="font-mono text-xs text-[#168BFF]">{inc.incident_id}</span>
                    <StatusBadge
                      label={inc.severity}
                      variant={inc.severity === 'CRITICAL' || inc.severity === 'HIGH' ? 'warning' : 'neutral'}
                    />
                    <StatusBadge label={inc.status} variant="azure" />
                  </div>
                  <p className="text-sm font-semibold text-white">{inc.title}</p>
                  <p className="text-xs text-[#91A0B5]">
                    Affected: {inc.affected_services.join(', ')} | Detected:{' '}
                    {new Date(inc.detected_at).toLocaleString()}
                  </p>
                </div>
                <button
                  type="button"
                  disabled={startingId === inc.incident_id}
                  onClick={() => void handleInvestigate(inc.incident_id)}
                  className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] disabled:opacity-50"
                >
                  <Play className="h-3.5 w-3.5" />
                  {startingId === inc.incident_id ? 'Starting...' : 'Investigate'}
                </button>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
};
