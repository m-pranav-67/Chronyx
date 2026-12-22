import React, { useCallback, useEffect, useState } from 'react';
import { RefreshCw, BarChart3 } from 'lucide-react';
import {
  ResponsiveContainer,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from 'recharts';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import {
  chronyxApi,
  type DiscoveredService,
  type MetricAggregationResponse,
  type MetricSample,
} from '../../services/apiClient';

const METRIC_OPTIONS = [
  'cpu.utilization',
  'memory.utilization',
  'http.request.count',
  'http.request.latency',
  'http.error.count',
  'http.throughput',
  'active.connections',
];

const AGGREGATIONS = ['avg', 'min', 'max', 'sum', 'count', 'latest', 'rate'] as const;

export const AnalyticsPage: React.FC = () => {
  const [services, setServices] = useState<DiscoveredService[]>([]);
  const [selectedService, setSelectedService] = useState<string>('');
  const [metricName, setMetricName] = useState<string>('cpu.utilization');
  const [aggregation, setAggregation] = useState<string>('avg');
  const [intervalSec, setIntervalSec] = useState<number>(60);
  const [aggData, setAggData] = useState<MetricAggregationResponse | null>(null);
  const [samples, setSamples] = useState<MetricSample[]>([]);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);

  const loadServices = useCallback(async () => {
    try {
      const list = await chronyxApi.getServices();
      setServices(list);
      if (list.length > 0 && !selectedService) {
        setSelectedService(list[0].id);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load services');
    }
  }, [selectedService]);

  useEffect(() => {
    void loadServices();
  }, [loadServices]);

  const loadMetrics = useCallback(async () => {
    if (!selectedService) return;
    setIsLoading(true);
    setError(null);
    try {
      const [agg, raw] = await Promise.all([
        chronyxApi.getMetricAggregation({
          service_id: selectedService,
          metric_name: metricName,
          aggregation,
          interval: intervalSec,
        }),
        chronyxApi.getMetrics({
          service_id: selectedService,
          metric_name: metricName,
          limit: 50,
        }),
      ]);
      setAggData(agg);
      setSamples(raw.items);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load metrics');
      setAggData(null);
      setSamples([]);
    } finally {
      setIsLoading(false);
    }
  }, [selectedService, metricName, aggregation, intervalSec]);

  useEffect(() => {
    void loadMetrics();
  }, [loadMetrics]);

  const chartData = (aggData?.buckets ?? []).map((b) => ({
    time: new Date(b.bucket_start).toLocaleTimeString(),
    value: b.value,
    count: b.sample_count,
  }));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Metrics & Analytics"
        description="Real-time aggregated telemetry metrics from instrumented Chronyx services."
        actions={
          <button
            type="button"
            onClick={() => void loadMetrics()}
            disabled={!selectedService || isLoading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs font-medium text-white hover:border-[#168BFF]/50 disabled:opacity-50"
          >
            <RefreshCw className="h-3.5 w-3.5" />
            Refresh
          </button>
        }
      />

      {/* Filter Bar */}
      <div className="grid gap-3 rounded-xl border border-[#263449] bg-[#101722] p-4 sm:grid-cols-4">
        <div>
          <label className="mb-1 block text-[11px] font-medium text-[#91A0B5]">Service</label>
          <select
            value={selectedService}
            onChange={(e) => setSelectedService(e.target.value)}
            className="w-full rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
          >
            {services.length === 0 && <option value="">No services discovered</option>}
            {services.map((s) => (
              <option key={s.id} value={s.id}>
                {s.name} ({s.id})
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-[11px] font-medium text-[#91A0B5]">Metric</label>
          <select
            value={metricName}
            onChange={(e) => setMetricName(e.target.value)}
            className="w-full rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
          >
            {METRIC_OPTIONS.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-[11px] font-medium text-[#91A0B5]">Aggregation</label>
          <select
            value={aggregation}
            onChange={(e) => setAggregation(e.target.value)}
            className="w-full rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
          >
            {AGGREGATIONS.map((a) => (
              <option key={a} value={a}>
                {a}
              </option>
            ))}
          </select>
        </div>
        <div>
          <label className="mb-1 block text-[11px] font-medium text-[#91A0B5]">Interval</label>
          <select
            value={intervalSec}
            onChange={(e) => setIntervalSec(Number(e.target.value))}
            className="w-full rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-white"
          >
            <option value={60}>60s</option>
            <option value={300}>300s (5m)</option>
            <option value={900}>900s (15m)</option>
          </select>
        </div>
      </div>

      {error && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          {error}
        </div>
      )}

      {/* Time-Series Chart */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">
              {metricName} ({aggregation})
            </h2>
            <p className="text-xs text-[#91A0B5]">
              Unit: {aggData?.unit ?? 'N/A'} | Samples: {samples.length}
            </p>
          </div>
        </div>

        {isLoading ? (
          <div className="flex h-64 items-center justify-center text-xs text-[#91A0B5]">
            Loading telemetry metrics...
          </div>
        ) : chartData.length === 0 ? (
          <EmptyState
            icon={BarChart3}
            title="No telemetry recorded"
            description="No metric samples found for the selected service and metric."
          />
        ) : (
          <div className="h-72 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={chartData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#1E293B" />
                <XAxis dataKey="time" stroke="#91A0B5" fontSize={11} />
                <YAxis stroke="#91A0B5" fontSize={11} />
                <Tooltip
                  contentStyle={{
                    backgroundColor: '#101722',
                    borderColor: '#263449',
                    fontSize: '12px',
                    color: '#fff',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="value"
                  stroke="#168BFF"
                  fill="#168BFF"
                  fillOpacity={0.2}
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
};
