import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import {
  remediationApi,
  type RemediationRecommendation,
  type RiskAssessment,
} from '../../services/remediationApi';

export const RecommendationDetailPage: React.FC = () => {
  const { recommendationId } = useParams<{ recommendationId: string }>();
  const navigate = useNavigate();
  const [rec, setRec] = useState<RemediationRecommendation | null>(null);
  const [risk, setRisk] = useState<RiskAssessment | null>(null);
  const [requestedBy, setRequestedBy] = useState<string>('sre-operator');
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    if (!recommendationId) return;
    setError(null);
    try {
      const r = await remediationApi.getRecommendation(recommendationId);
      setRec(r);
      try {
        const rk = await remediationApi.getRisk(recommendationId);
        setRisk(rk);
      } catch {
        setRisk(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load recommendation');
    }
  }, [recommendationId]);

  useEffect(() => {
    void load();
  }, [load]);

  const handleAssessRisk = async () => {
    if (!recommendationId) return;
    setError(null);
    try {
      const rk = await remediationApi.assessRisk(recommendationId);
      setRisk(rk);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Risk assessment failed');
    }
  };

  const handleRequestApproval = async () => {
    if (!recommendationId || !requestedBy.trim()) return;
    setError(null);
    try {
      await remediationApi.createApproval(recommendationId, requestedBy.trim());
      navigate('/remediation/approvals');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Approval request failed');
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={rec?.title ?? `Recommendation ${recommendationId ?? ''}`}
        description="Review supporting evidence, risk assessment, and request human approval."
        badge={rec?.status}
      />

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      {rec && (
        <div className="grid gap-6 lg:grid-cols-2">
          <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3 text-xs">
            <h2 className="text-sm font-semibold text-white">Recommendation Overview</h2>
            <p className="text-[#91A0B5]">{rec.description}</p>
            <p className="text-white">Target: <span className="font-mono">{rec.target_service_id}</span></p>
            <p className="text-white">Action: <span className="font-mono">{rec.action_category}</span></p>
            <p className="text-white">Expected outcome: {rec.expected_outcome}</p>
            <p className="text-[#91A0B5]">Evidence IDs: {rec.supporting_evidence_ids.join(', ')}</p>
          </section>

          <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-3 text-xs">
            <div className="flex items-center justify-between">
              <h2 className="text-sm font-semibold text-white">Risk & Impact Assessment</h2>
              {risk && <StatusBadge label={risk.risk_level} variant="warning" />}
            </div>
            {!risk ? (
              <div className="space-y-3">
                <p className="text-[#91A0B5]">No risk assessment recorded yet.</p>
                <button
                  type="button"
                  onClick={() => void handleAssessRisk()}
                  className="rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white"
                >
                  Assess Risk
                </button>
              </div>
            ) : (
              <div className="space-y-2">
                <p className="text-white">Score: <span className="font-mono">{risk.risk_score}/100</span></p>
                <p className="text-[#91A0B5]">Affected: {risk.affected_services.join(', ')}</p>
                <p className="text-[#91A0B5]">{risk.explanation}</p>
                <div className="flex items-center gap-2 pt-2">
                  <input
                    value={requestedBy}
                    onChange={(e) => setRequestedBy(e.target.value)}
                    placeholder="Requested by"
                    className="rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-1.5 text-xs text-white"
                  />
                  <button
                    type="button"
                    onClick={() => void handleRequestApproval()}
                    className="rounded-lg bg-[#168BFF] px-3.5 py-1.5 text-xs font-medium text-white"
                  >
                    Request Approval
                  </button>
                </div>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
};
