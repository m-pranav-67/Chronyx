import React, { useState } from 'react';
import { ReactFlow, Background, Controls, MiniMap, useNodesState, useEdgesState } from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { Maximize2, Minimize2, Network } from 'lucide-react';
import { PageHeader } from '../../components/common/PageHeader';
import { StatusBadge } from '../../components/common/StatusBadge';

type GraphCanvasId =
  | 'failure-distribution'
  | 'investigation-pipeline'
  | 'execution-dependency'
  | 'evidence-relationship'
  | 'agent-orchestration';

const GRAPH_TABS: Array<{ id: GraphCanvasId; label: string; description: string }> = [
  {
    id: 'failure-distribution',
    label: 'Failure Distribution',
    description: 'Visualise failure clusters across modules and services.',
  },
  {
    id: 'investigation-pipeline',
    label: 'Investigation Pipeline',
    description: 'Inspect stage transitions across active investigations.',
  },
  {
    id: 'execution-dependency',
    label: 'Execution Dependency Graph',
    description: 'Explore runtime call and service dependencies.',
  },
  {
    id: 'evidence-relationship',
    label: 'Evidence Relationship Graph',
    description: 'Map relationships between logs, traces, and root causes.',
  },
  {
    id: 'agent-orchestration',
    label: 'Agent Orchestration Graph',
    description: 'Configure future multi-agent investigation topologies.',
  },
];

export const AnalyticsPage: React.FC = () => {
  const [activeGraph, setActiveGraph] = useState<GraphCanvasId>('failure-distribution');
  const [fullscreen, setFullscreen] = useState(false);
  const [nodes, , onNodesChange] = useNodesState([]);
  const [edges, , onEdgesChange] = useEdgesState([]);

  const currentTab = GRAPH_TABS.find((t) => t.id === activeGraph)!;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Analytics & Graph Visualisation"
        description="Interactive graph canvases for failure distribution, dependencies, and evidence relationships."
        badge="Empty Canvas"
      />

      {/* Graph Selector Tabs */}
      <div className="flex flex-wrap gap-2">
        {GRAPH_TABS.map((tab) => (
          <button
            key={tab.id}
            type="button"
            onClick={() => setActiveGraph(tab.id)}
            className={`rounded-lg border px-3.5 py-2 text-xs font-medium transition-colors ${
              activeGraph === tab.id
                ? 'border-[#24D2E9] bg-[#E9F9FB] text-[#121D20]'
                : 'border-[#DCE7E9] bg-white text-[#64757A] hover:text-[#121D20]'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Graph Canvas Container */}
      <div
        className={`rounded-xl border border-[#DCE7E9] bg-white p-4 shadow-xs ${
          fullscreen ? 'fixed inset-4 z-50 flex flex-col' : ''
        }`}
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <Network className="h-4 w-4 text-[#3C5BE7]" />
            <div>
              <h2 className="text-sm font-semibold text-[#121D20]">{currentTab.label}</h2>
              <p className="text-xs text-[#64757A]">{currentTab.description}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge label="0 Nodes / 0 Edges" />
            <button
              type="button"
              onClick={() => setFullscreen((f) => !f)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] px-3 py-1.5 text-xs font-medium text-[#121D20] hover:bg-[#E9F9FB]"
            >
              {fullscreen ? (
                <>
                  <Minimize2 className="h-3.5 w-3.5" />
                  Exit Fullscreen
                </>
              ) : (
                <>
                  <Maximize2 className="h-3.5 w-3.5" />
                  Fullscreen
                </>
              )}
            </button>
          </div>
        </div>

        <div
          className={`w-full overflow-hidden rounded-lg border border-[#DCE7E9] bg-[#F5F9FA] ${
            fullscreen ? 'flex-1' : 'h-[480px]'
          }`}
        >
          <ReactFlow
            nodes={nodes}
            edges={edges}
            onNodesChange={onNodesChange}
            onEdgesChange={onEdgesChange}
            fitView
          >
            <Background color="#DCE7E9" gap={24} />
            <Controls />
            <MiniMap nodeColor="#24D2E9" maskColor="rgba(245, 249, 250, 0.75)" />
          </ReactFlow>
        </div>
      </div>
    </div>
  );
};
