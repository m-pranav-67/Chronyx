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
                ? 'border-[#168BFF] bg-[#168BFF]/15 text-[#168BFF]'
                : 'border-[#263449] bg-[#101722] text-[#91A0B5] hover:text-white'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      {/* Graph Canvas Container */}
      <div
        className={`rounded-xl border border-[#263449] bg-[#101722] p-4 ${
          fullscreen ? 'fixed inset-4 z-50 flex flex-col' : ''
        }`}
      >
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div className="flex items-center gap-2.5">
            <Network className="h-4 w-4 text-[#168BFF]" />
            <div>
              <h2 className="text-sm font-semibold text-white">{currentTab.label}</h2>
              <p className="text-xs text-[#91A0B5]">{currentTab.description}</p>
            </div>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge label="0 Nodes / 0 Edges" />
            <button
              type="button"
              onClick={() => setFullscreen((f) => !f)}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#263449] bg-[#151F2D] px-3 py-1.5 text-xs font-medium text-white hover:border-[#364966]"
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
          className={`w-full overflow-hidden rounded-lg border border-[#263449] bg-[#080B12] ${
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
            <Background color="#263449" gap={24} />
            <Controls />
            <MiniMap nodeColor="#168BFF" maskColor="rgba(8, 11, 18, 0.75)" />
          </ReactFlow>
        </div>
      </div>
    </div>
  );
};
