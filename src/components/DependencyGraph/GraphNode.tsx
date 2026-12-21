import React from 'react';
import { Handle, Position, type NodeProps, type Node } from '@xyflow/react';
import type { CustomServiceNodeData, HighlightRole } from './types';

const ROLE_STYLES: Record<HighlightRole, string> = {
  selected: 'border-[#168BFF] ring-2 ring-[#168BFF]/40 bg-[#152236]',
  direct_dependency: 'border-emerald-400 bg-[#11241E]',
  transitive_dependency: 'border-emerald-700/80 bg-[#101C18]',
  direct_dependent: 'border-amber-400 bg-[#241E11]',
  transitive_dependent: 'border-amber-700/80 bg-[#1C1810]',
  none: 'border-[#263449] bg-[#101722]',
};

export const GraphNode: React.FC<NodeProps<Node<CustomServiceNodeData>>> = ({ data }) => {
  return (
    <div
      className={`min-w-[200px] rounded-xl border px-3.5 py-2.5 shadow-md transition-colors ${ROLE_STYLES[data.highlightRole]}`}
    >
      <Handle type="target" position={Position.Left} className="!bg-[#168BFF] !w-2 !h-2" />
      <div className="flex items-center justify-between gap-2">
        <span className="truncate text-xs font-semibold text-white">{data.name}</span>
        <span className="rounded bg-[#1E293B] px-1.5 py-0.5 font-mono text-[10px] text-[#91A0B5]">
          {data.type}
        </span>
      </div>
      <div className="mt-1 flex items-center justify-between text-[11px] text-[#91A0B5]">
        <span className="font-mono">{data.id}</span>
        <span className="font-mono text-[10px] uppercase">{data.status}</span>
      </div>
      <Handle type="source" position={Position.Right} className="!bg-[#168BFF] !w-2 !h-2" />
    </div>
  );
};
