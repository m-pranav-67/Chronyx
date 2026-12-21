import React, { useState } from 'react';
import { ReactFlow, Background, Controls, useNodesState, useEdgesState, addEdge } from '@xyflow/react';
import type { Connection } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { Bot, X } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';
import type { AgentConfig, AgentRoleType } from '../../types/chronyx';

const INITIAL_AGENTS: AgentConfig[] = [
  {
    id: 'agent-investigation',
    role: 'Investigation Agent',
    description: 'Coordinates incident intake, context assembly, and investigation workflow state.',
    connectionStatus: 'Not Connected',
    enabled: false,
  },
  {
    id: 'agent-trace',
    role: 'Trace Analysis Agent',
    description: 'Analyses execution spans, call hierarchies, and runtime anomalies.',
    connectionStatus: 'Not Connected',
    enabled: false,
  },
  {
    id: 'agent-evidence',
    role: 'Evidence Agent',
    description: 'Indexes runtime logs, stack traces, and test outputs into structured evidence.',
    connectionStatus: 'Not Connected',
    enabled: false,
  },
  {
    id: 'agent-root-cause',
    role: 'Root Cause Agent',
    description: 'Correlates execution paths and evidence to isolate underlying software defects.',
    connectionStatus: 'Not Connected',
    enabled: false,
  },
  {
    id: 'agent-patch',
    role: 'Patch Review Agent',
    description: 'Evaluates proposed code diffs against failure signatures and regression risks.',
    connectionStatus: 'Not Connected',
    enabled: false,
  },
  {
    id: 'agent-verification',
    role: 'Verification Agent',
    description: 'Validates that proposed fixes resolve the original failure without regressions.',
    connectionStatus: 'Not Connected',
    enabled: false,
  },
];

export const AgentsPage: React.FC = () => {
  const [selectedAgent, setSelectedAgent] = useState<AgentConfig | null>(null);
  const [nodes, , onNodesChange] = useNodesState([]);
  const [edges, setEdges, onEdgesChange] = useEdgesState([]);

  const onConnect = (params: Connection) => setEdges((eds) => addEdge(params, eds));

  return (
    <div className="space-y-6">
      <PageHeader
        title="Agent Workspace"
        description="Configure future AI agent roles and orchestration topology. No agents are currently connected."
        badge="Not Connected"
      />

      {/* Agent Role Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {INITIAL_AGENTS.map((agent) => (
          <div
            key={agent.id}
            onClick={() => setSelectedAgent(agent)}
            className="cursor-pointer rounded-xl border border-[#DCE7E9] bg-white p-5 hover:border-[#24D2E9] transition-colors shadow-xs"
          >
            <div className="flex items-start justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] text-[#3C5BE7]">
                  <Bot className="h-4 w-4" />
                </div>
                <h3 className="text-sm font-semibold text-[#121D20]">{agent.role}</h3>
              </div>
              <StatusBadge label={agent.connectionStatus} variant="neutral" />
            </div>
            <p className="mt-3 text-xs leading-relaxed text-[#64757A]">{agent.description}</p>
          </div>
        ))}
      </div>

      {/* Empty Agent Orchestration Canvas */}
      <div className="rounded-xl border border-[#DCE7E9] bg-white p-5 shadow-xs">
        <div className="mb-3 flex items-center justify-between">
          <div>
            <h2 className="text-sm font-semibold text-[#121D20]">Agent Orchestration Canvas</h2>
            <p className="text-xs text-[#64757A]">
              Empty orchestration canvas ready for future agent service integration.
            </p>
          </div>
          <StatusBadge label="0 Active Nodes" />
        </div>
        <div className="h-[340px] w-full overflow-hidden rounded-lg border border-[#DCE7E9] bg-[#F5F9FA]">
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            onConnect={onConnect}
            fitView
          >
            <Background color="#DCE7E9" gap={24} />
            <Controls />
          </ReactFlow>
        </div>
      </div>

      {/* Agent Detail Drawer */}
      {selectedAgent && (
        <div className="fixed inset-y-0 right-0 z-50 w-full max-w-md border-l border-[#263449] bg-[#101722] p-6 shadow-2xl">
          <div className="flex items-center justify-between border-b border-[#263449] pb-4">
            <h2 className="text-sm font-semibold text-white">{selectedAgent.role}</h2>
            <button
              type="button"
              onClick={() => setSelectedAgent(null)}
              className="rounded-lg p-1 text-[#91A0B5] hover:bg-[#151F2D] hover:text-white"
              aria-label="Close drawer"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
          <div className="mt-4 space-y-4 text-xs">
            <div>
              <span className="text-[#91A0B5]">Connection Status</span>
              <div className="mt-1">
                <StatusBadge label={selectedAgent.connectionStatus} />
              </div>
            </div>
            <div>
              <span className="text-[#91A0B5]">Role Description</span>
              <p className="mt-1 leading-relaxed text-white">{selectedAgent.description}</p>
            </div>
            <div className="rounded-lg border border-[#263449] bg-[#080B12] p-3 text-[#91A0B5]">
              Connect an agent service endpoint in Settings to enable orchestration for{' '}
              <span className="text-white">{selectedAgent.role as AgentRoleType}</span>.
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
