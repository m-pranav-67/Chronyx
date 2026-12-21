import React, { useCallback, useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  FolderGit2,
  SearchCode,
  AlertOctagon,
  FileDiff,
  ShieldCheck,
  Clock,
  Plus,
  Archive,
  Activity,
  FileText,
  ArrowRight,
  BarChart3,
  RefreshCw,
  Upload,
} from 'lucide-react';
import { ResponsiveContainer, AreaChart, Area, XAxis, YAxis, Tooltip } from 'recharts';
import { PageHeader } from '../../components/common/PageHeader';
import { EmptyState } from '../../components/common/EmptyState';
import { StatusBadge } from '../../components/common/StatusBadge';
import { DependencyGraph } from '../../components/DependencyGraph/DependencyGraph';
import {
  chronyxApi,
  type DependencyGraphResponse,
  type DiscoveredService,
  type HealthResponse,
  type ServiceGraphDetailsResponse,
} from '../../services/apiClient';

type ConnectionState = 'connecting' | 'connected' | 'disconnected';

export const DashboardPage: React.FC = () => {
  const navigate = useNavigate();
  const [connectionState, setConnectionState] = useState<ConnectionState>('connecting');
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [connectionError, setConnectionError] = useState<string | null>(null);
  const [services, setServices] = useState<DiscoveredService[]>([]);
  const [graph, setGraph] = useState<DependencyGraphResponse | null>(null);
  const [unknownDeps, setUnknownDeps] = useState<Record<string, string[]>>({});
  const [selectedService, setSelectedService] = useState<ServiceGraphDetailsResponse | null>(null);
  const [yamlInput, setYamlInput] = useState<string>('');
  const [parseError, setParseError] = useState<string | null>(null);
  const [isParsing, setIsParsing] = useState<boolean>(false);
  const [activeView, setActiveView] = useState<'graph' | 'inventory'>('graph');

  const loadBackendData = useCallback(async () => {
    setConnectionState('connecting');
    setConnectionError(null);
    try {
      const healthData = await chronyxApi.getHealth();
      setHealth(healthData);
      setConnectionState('connected');

      const [svcList, graphData] = await Promise.all([
        chronyxApi.getServices(),
        chronyxApi.getGraph(),
      ]);
      setServices(svcList);
      setGraph(graphData);
    } catch (err) {
      setConnectionState('disconnected');
      setHealth(null);
      setConnectionError(err instanceof Error ? err.message : 'Unable to reach backend');
    }
  }, []);

  useEffect(() => {
    void loadBackendData();
  }, [loadBackendData]);

  const handleParseYaml = async () => {
    if (!yamlInput.trim()) {
      setParseError('Please provide YAML configuration content.');
      return;
    }
    setIsParsing(true);
    setParseError(null);
    try {
      const result = await chronyxApi.parseConfig(yamlInput);
      setServices(result.services);
      setUnknownDeps(result.unknown_dependencies);
      const graphData = await chronyxApi.getGraph();
      setGraph(graphData);
      setSelectedService(null);
    } catch (err) {
      setParseError(err instanceof Error ? err.message : 'Configuration parsing failed');
    } finally {
      setIsParsing(false);
    }
  };

  const handleFileUpload = async (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;
    setIsParsing(true);
    setParseError(null);
    try {
      const result = await chronyxApi.parseConfigFile(file);
      setServices(result.services);
      setUnknownDeps(result.unknown_dependencies);
      const graphData = await chronyxApi.getGraph();
      setGraph(graphData);
      setSelectedService(null);
    } catch (err) {
      setParseError(err instanceof Error ? err.message : 'File upload parsing failed');
    } finally {
      setIsParsing(false);
      event.target.value = '';
    }
  };

  const handleInspectService = async (serviceId: string) => {
    try {
      const details = await chronyxApi.getServiceGraphDetails(serviceId);
      setSelectedService(details);
    } catch (err) {
      setParseError(err instanceof Error ? err.message : 'Failed to load service details');
    }
  };

  const headerBadge =
    connectionState === 'connected'
      ? `Connected (${health?.environment ?? 'unknown'})`
      : connectionState === 'connecting'
        ? 'Connecting...'
        : 'Disconnected';

  const metrics = [
    { label: 'Total Projects', value: '—', icon: FolderGit2 },
    { label: 'Active Investigations', value: '—', icon: SearchCode },
    { label: 'Failures Detected', value: '—', icon: AlertOctagon },
    { label: 'Patches Under Review', value: '—', icon: FileDiff },
    { label: 'Verified Fixes', value: '—', icon: ShieldCheck },
    { label: 'Pending Verifications', value: '—', icon: Clock },
  ];

  const pipelineStages = [
    'Failure Detection',
    'Evidence Collection',
    'Root Cause Analysis',
    'Patch Inspection',
    'Verification',
  ];

  const quickActions = [
    { label: 'Create Project', icon: Plus, path: '/projects' },
    { label: 'Start Investigation', icon: SearchCode, path: '/investigations' },
    { label: 'Add Evidence', icon: Archive, path: '/evidence' },
    { label: 'Inspect Patch', icon: FileDiff, path: '/patches' },
    { label: 'Explore Traces', icon: Activity, path: '/traces' },
    { label: 'View Reports', icon: FileText, path: '/reports' },
  ];

  // Empty dataset for Recharts container until real backend data is connected
  const emptyChartData: Array<{ name: string; value: number }> = [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Operational Dashboard"
        description="Overview of connected repositories, failure investigations, and verification status."
        badge={headerBadge}
        actions={
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => void loadBackendData()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs font-medium text-white hover:border-[#168BFF]/50 transition-colors"
            >
              <RefreshCw className="h-3.5 w-3.5" />
              Retry
            </button>
            <button
              type="button"
              onClick={() => navigate('/investigations')}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] transition-colors"
            >
              <Plus className="h-3.5 w-3.5" />
              New Investigation
            </button>
          </div>
        }
      />

      {connectionState === 'disconnected' && connectionError && (
        <div className="rounded-xl border border-red-500/40 bg-red-500/10 px-4 py-3 text-xs text-red-200">
          Backend disconnected: {connectionError}
        </div>
      )}

      {/* Six Metric Card Structures */}
      <section aria-label="Key Metrics" className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
        {metrics.map((metric) => {
          const Icon = metric.icon;
          return (
            <div
              key={metric.label}
              className="rounded-xl border border-[#263449] bg-[#101722] p-4"
            >
              <div className="flex items-center justify-between">
                <span className="text-xs font-medium text-[#91A0B5]">{metric.label}</span>
                <Icon className="h-4 w-4 text-[#168BFF]" />
              </div>
              <p className="mt-3 font-mono text-2xl font-semibold text-white">{metric.value}</p>
              <p className="mt-1 text-[11px] text-[#91A0B5]">Awaiting data</p>
            </div>
          );
        })}
      </section>

      {/* Investigation Pipeline */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Investigation Pipeline</h2>
            <p className="text-xs text-[#91A0B5]">
              Structural workflow from failure detection through patch verification.
            </p>
          </div>
          <StatusBadge label="Idle" variant="neutral" />
        </div>
        <div className="grid gap-3 sm:grid-cols-5">
          {pipelineStages.map((stage, idx) => (
            <div
              key={stage}
              className="relative flex items-center justify-between rounded-lg border border-[#263449] bg-[#151F2D] px-3.5 py-3"
            >
              <div>
                <span className="font-mono text-[10px] text-[#168BFF]">STAGE 0{idx + 1}</span>
                <p className="mt-0.5 text-xs font-medium text-white">{stage}</p>
              </div>
              {idx < pipelineStages.length - 1 && (
                <ArrowRight className="hidden h-3.5 w-3.5 text-[#91A0B5] sm:block" />
              )}
            </div>
          ))}
        </div>
      </section>

      {/* Quick Actions */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        <h2 className="mb-3 text-sm font-semibold text-white">Quick Actions</h2>
        <div className="grid gap-2.5 sm:grid-cols-3 lg:grid-cols-6">
          {quickActions.map((action) => {
            const Icon = action.icon;
            return (
              <button
                key={action.label}
                type="button"
                onClick={() => navigate(action.path)}
                className="flex items-center gap-2.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3.5 py-2.5 text-left text-xs font-medium text-white hover:border-[#168BFF]/50 hover:bg-[#168BFF]/10 transition-colors"
              >
                <Icon className="h-4 w-4 shrink-0 text-[#168BFF]" />
                <span>{action.label}</span>
              </button>
            );
          })}
        </div>
      </section>

      {/* Service Discovery & Dependency Graph */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold text-white">Service Discovery & Dependency Graph</h2>
            <p className="text-xs text-[#91A0B5]">
              Upload or paste a YAML service configuration to inspect normalized inventory and structural dependencies (A → B means A depends on B).
            </p>
          </div>
          <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-1.5 text-xs font-medium text-white hover:border-[#168BFF]/50 transition-colors">
            <Upload className="h-3.5 w-3.5 text-[#168BFF]" />
            <span>Upload YAML</span>
            <input
              type="file"
              accept=".yaml,.yml"
              onChange={(e) => void handleFileUpload(e)}
              className="hidden"
            />
          </label>
        </div>

        <div className="grid gap-4 lg:grid-cols-2">
          <div className="space-y-2">
            <details className="rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-2 text-xs text-[#91A0B5]">
              <summary className="cursor-pointer font-medium text-white">
                View configuration format
              </summary>
              <pre className="mt-2 overflow-x-auto font-mono text-[11px] text-[#91A0B5]">{`services:
  - id: api-gateway        # required, unique
    name: API Gateway      # optional (defaults to id)
    type: gateway          # optional (defaults to "service")
    ports: [8080]          # optional (1-65535)
    dependencies:          # optional (string or {target, type})
      - user-service
  - id: user-service
    name: User Service
    type: backend
    ports: [8001]
    dependencies: []`}</pre>
            </details>
            <textarea
              value={yamlInput}
              onChange={(e) => setYamlInput(e.target.value)}
              placeholder="Paste YAML service configuration (e.g. services: [...])"
              rows={6}
              className="w-full rounded-lg border border-[#263449] bg-[#0B111A] p-3 font-mono text-xs text-white placeholder-[#5B6B82] focus:border-[#168BFF] focus:outline-none"
            />
            <div className="flex items-center justify-between">
              <button
                type="button"
                disabled={isParsing || connectionState !== 'connected'}
                onClick={() => void handleParseYaml()}
                className="inline-flex items-center gap-1.5 rounded-lg bg-[#168BFF] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#0866D9] disabled:opacity-50 transition-colors"
              >
                {isParsing ? 'Parsing...' : 'Parse Configuration'}
              </button>
              <span className="text-xs text-[#91A0B5]">
                Discovered: {services.length} | Edges: {graph?.total_edges ?? 0}
              </span>
            </div>
            {parseError && (
              <div className="rounded-lg border border-red-500/40 bg-red-500/10 px-3 py-2 text-xs text-red-200">
                {parseError}
              </div>
            )}
          </div>

          <div className="space-y-3 rounded-lg border border-[#263449] bg-[#151F2D] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="inline-flex rounded-lg border border-[#263449] bg-[#101722] p-0.5 text-xs">
                <button
                  type="button"
                  onClick={() => setActiveView('graph')}
                  className={`rounded-md px-3 py-1 font-medium transition-colors ${
                    activeView === 'graph'
                      ? 'bg-[#168BFF] text-white'
                      : 'text-[#91A0B5] hover:text-white'
                  }`}
                >
                  Dependency Graph
                </button>
                <button
                  type="button"
                  onClick={() => setActiveView('inventory')}
                  className={`rounded-md px-3 py-1 font-medium transition-colors ${
                    activeView === 'inventory'
                      ? 'bg-[#168BFF] text-white'
                      : 'text-[#91A0B5] hover:text-white'
                  }`}
                >
                  Inventory ({services.length})
                </button>
              </div>
              {graph && graph.cycles.length > 0 && (
                <StatusBadge label={`${graph.cycles.length} Cycle(s)`} variant="warning" />
              )}
            </div>

            {activeView === 'graph' ? (
              <DependencyGraph graphData={graph} />
            ) : services.length === 0 ? (
              <p className="text-xs text-[#91A0B5]">
                No service configuration loaded yet. Upload or paste YAML to populate inventory.
              </p>
            ) : (
              <div className="space-y-2 max-h-[460px] overflow-y-auto">
                {services.map((svc) => (
                  <button
                    key={svc.id}
                    type="button"
                    onClick={() => void handleInspectService(svc.id)}
                    className="flex w-full items-center justify-between rounded-md border border-[#263449] bg-[#101722] px-3 py-2 text-left text-xs hover:border-[#168BFF]/50 transition-colors"
                  >
                    <div>
                      <span className="font-medium text-white">{svc.name}</span>
                      <span className="ml-2 font-mono text-[11px] text-[#91A0B5]">({svc.id})</span>
                    </div>
                    <span className="font-mono text-[11px] text-[#91A0B5]">{svc.status}</span>
                  </button>
                ))}
              </div>
            )}

            {Object.keys(unknownDeps).length > 0 && (
              <div className="rounded-md border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
                Unknown dependencies: {JSON.stringify(unknownDeps)}
              </div>
            )}

            {activeView === 'inventory' && selectedService && (
              <div className="rounded-md border border-[#263449] bg-[#101722] p-3 text-xs text-[#91A0B5] space-y-1">
                <p className="font-semibold text-white">{selectedService.name} ({selectedService.service_id})</p>
                <p>Direct dependencies: {selectedService.direct_dependencies.join(', ') || 'None'}</p>
                <p>Dependent services: {selectedService.dependent_services.join(', ') || 'None'}</p>
              </div>
            )}
          </div>
        </div>
      </section>

      {/* Overview Panels Grid */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Project Overview */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Project Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/projects')}
              className="text-xs text-[#168BFF] hover:underline"
            >
              Manage Projects
            </button>
          </div>
          <EmptyState
            compact
            icon={FolderGit2}
            title="No projects connected yet."
            description="Add a repository configuration to begin tracking failures and patches."
            actionLabel="Add Project"
            onAction={() => navigate('/projects')}
          />
        </section>

        {/* Investigation Overview */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Investigation Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/investigations')}
              className="text-xs text-[#168BFF] hover:underline"
            >
              View All
            </button>
          </div>
          <EmptyState
            compact
            icon={SearchCode}
            title="Your investigations will appear here."
            description="Start an investigation to collect evidence, analyse traces, and isolate root causes."
            actionLabel="Start Investigation"
            onAction={() => navigate('/investigations')}
          />
        </section>

        {/* Verification Overview */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Verification Overview</h2>
            <button
              type="button"
              onClick={() => navigate('/verification')}
              className="text-xs text-[#168BFF] hover:underline"
            >
              Verification Centre
            </button>
          </div>
          <EmptyState
            compact
            icon={ShieldCheck}
            title="Verification results will appear here after integration."
            description="Once a backend verification runner is connected, patch verification outcomes will be recorded here."
          />
        </section>

        {/* Activity Section */}
        <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-white">Recent Activity</h2>
            <StatusBadge label="Not Connected" />
          </div>
          <EmptyState
            compact
            icon={Activity}
            title="No system activity recorded."
            description="Execution events, evidence uploads, and verification runs will appear here."
          />
        </section>
      </div>

      {/* Analytics Section with Recharts Empty State */}
      <section className="rounded-xl border border-[#263449] bg-[#101722] p-5">
        <div className="mb-4 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-white">Failure & Verification Trends</h2>
            <p className="text-xs text-[#91A0B5]">
              Time-series analytics will render here once investigation telemetry is available.
            </p>
          </div>
          <button
            type="button"
            onClick={() => navigate('/analytics')}
            className="text-xs text-[#168BFF] hover:underline"
          >
            Open Analytics
          </button>
        </div>
        {emptyChartData.length === 0 ? (
          <EmptyState
            compact
            icon={BarChart3}
            title="No analytics data available."
            description="Connect a data source to populate failure distribution and verification trend charts."
          />
        ) : (
          <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={emptyChartData}>
                <XAxis dataKey="name" stroke="#91A0B5" fontSize={11} />
                <YAxis stroke="#91A0B5" fontSize={11} />
                <Tooltip />
                <Area type="monotone" dataKey="value" stroke="#168BFF" fill="#168BFF" fillOpacity={0.2} />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        )}
      </section>
    </div>
  );
};
