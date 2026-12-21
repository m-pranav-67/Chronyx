import React, { useCallback, useEffect, useMemo, useState } from 'react';
import {
  ReactFlow,
  Background,
  ReactFlowProvider,
  useReactFlow,
  type Node,
} from '@xyflow/react';
import '@xyflow/react/dist/style.css';
import { chronyxApi } from '../../services/apiClient';
import { GraphNode } from './GraphNode';
import { GraphControls } from './GraphControls';
import { GraphDetailsPanel } from './GraphDetailsPanel';
import { buildFlowElements } from './graphLayout';
import type {
  CustomServiceNodeData,
  DependencyGraphResponse,
  ServiceGraphDetailsResponse,
} from './types';

interface DependencyGraphProps {
  graphData: DependencyGraphResponse | null;
}

const nodeTypes = {
  serviceNode: GraphNode,
};

const DependencyGraphInner: React.FC<DependencyGraphProps> = ({ graphData }) => {
  const { zoomIn, zoomOut, fitView } = useReactFlow();
  const [selectedDetails, setSelectedDetails] = useState<ServiceGraphDetailsResponse | null>(null);
  const [isLoadingDetails, setIsLoadingDetails] = useState<boolean>(false);
  const [detailsError, setDetailsError] = useState<string | null>(null);
  const [layoutVersion, setLayoutVersion] = useState<number>(0);

  useEffect(() => {
    setSelectedDetails(null);
    setDetailsError(null);
  }, [graphData]);

  const { nodes, edges } = useMemo(() => {
    if (!graphData || graphData.nodes.length === 0) {
      return { nodes: [], edges: [] };
    }
    return buildFlowElements(graphData, selectedDetails);
  }, [graphData, selectedDetails, layoutVersion]);

  const handleNodeClick = useCallback(
    async (_: React.MouseEvent, node: Node<CustomServiceNodeData>) => {
      setIsLoadingDetails(true);
      setDetailsError(null);
      try {
        const details = await chronyxApi.getServiceGraphDetails(node.id);
        setSelectedDetails(details);
      } catch (err) {
        setDetailsError(err instanceof Error ? err.message : 'Failed to load service details');
      } finally {
        setIsLoadingDetails(false);
      }
    },
    []
  );

  const handleResetLayout = useCallback(() => {
    setLayoutVersion((v) => v + 1);
    window.setTimeout(() => void fitView({ padding: 0.2 }), 50);
  }, [fitView]);

  if (!graphData || graphData.nodes.length === 0) {
    return (
      <div className="flex h-[320px] items-center justify-center rounded-lg border border-dashed border-[#263449] bg-[#0B111A] text-xs text-[#91A0B5]">
        No dependency graph data available. Upload or parse a valid YAML configuration to render the graph.
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <GraphControls
          onZoomIn={() => void zoomIn()}
          onZoomOut={() => void zoomOut()}
          onFitView={() => void fitView({ padding: 0.2 })}
          onResetLayout={handleResetLayout}
          hasSelection={selectedDetails !== null}
          onClearSelection={() => {
            setSelectedDetails(null);
            setDetailsError(null);
          }}
        />
        <span className="font-mono text-xs text-[#91A0B5]">
          Nodes: {graphData.total_nodes} | Edges: {graphData.total_edges} | Cycles: {graphData.cycles.length}
        </span>
      </div>

      {graphData.cycles.length > 0 && (
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
          Detected cycles: {graphData.cycles.map((c) => c.join(' → ')).join('; ')}
        </div>
      )}

      {Object.keys(graphData.missing_dependencies).length > 0 && (
        <div className="rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-2 text-xs text-amber-200">
          Missing dependencies: {JSON.stringify(graphData.missing_dependencies)}
        </div>
      )}

      <div className="h-[460px] w-full rounded-lg border border-[#263449] bg-[#0B111A]">
        <ReactFlow
          nodes={nodes}
          edges={edges}
          nodeTypes={nodeTypes}
          onNodeClick={handleNodeClick}
          fitView
          fitViewOptions={{ padding: 0.2 }}
          proOptions={{ hideAttribution: true }}
        >
          <Background color="#1E293B" gap={20} />
        </ReactFlow>
      </div>

      <GraphDetailsPanel
        details={selectedDetails}
        isLoading={isLoadingDetails}
        error={detailsError}
      />
    </div>
  );
};

export const DependencyGraph: React.FC<DependencyGraphProps> = (props) => (
  <ReactFlowProvider>
    <DependencyGraphInner {...props} />
  </ReactFlowProvider>
);
