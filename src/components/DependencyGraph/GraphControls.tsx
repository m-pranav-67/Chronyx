import React from 'react';
import { ZoomIn, ZoomOut, Maximize2, RotateCcw, X } from 'lucide-react';

interface GraphControlsProps {
  onZoomIn: () => void;
  onZoomOut: () => void;
  onFitView: () => void;
  onResetLayout: () => void;
  hasSelection: boolean;
  onClearSelection: () => void;
}

export const GraphControls: React.FC<GraphControlsProps> = ({
  onZoomIn,
  onZoomOut,
  onFitView,
  onResetLayout,
  hasSelection,
  onClearSelection,
}) => {
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      <button
        type="button"
        onClick={onZoomIn}
        title="Zoom In"
        className="inline-flex items-center gap-1 rounded-md border border-[#263449] bg-[#151F2D] px-2.5 py-1.5 text-xs text-white hover:border-[#168BFF]/50"
      >
        <ZoomIn className="h-3.5 w-3.5" />
        Zoom In
      </button>
      <button
        type="button"
        onClick={onZoomOut}
        title="Zoom Out"
        className="inline-flex items-center gap-1 rounded-md border border-[#263449] bg-[#151F2D] px-2.5 py-1.5 text-xs text-white hover:border-[#168BFF]/50"
      >
        <ZoomOut className="h-3.5 w-3.5" />
        Zoom Out
      </button>
      <button
        type="button"
        onClick={onFitView}
        title="Fit View"
        className="inline-flex items-center gap-1 rounded-md border border-[#263449] bg-[#151F2D] px-2.5 py-1.5 text-xs text-white hover:border-[#168BFF]/50"
      >
        <Maximize2 className="h-3.5 w-3.5" />
        Fit
      </button>
      <button
        type="button"
        onClick={onResetLayout}
        title="Reset Layout"
        className="inline-flex items-center gap-1 rounded-md border border-[#263449] bg-[#151F2D] px-2.5 py-1.5 text-xs text-white hover:border-[#168BFF]/50"
      >
        <RotateCcw className="h-3.5 w-3.5" />
        Reset
      </button>
      {hasSelection && (
        <button
          type="button"
          onClick={onClearSelection}
          className="inline-flex items-center gap-1 rounded-md border border-red-500/40 bg-red-500/10 px-2.5 py-1.5 text-xs text-red-200 hover:bg-red-500/20"
        >
          <X className="h-3.5 w-3.5" />
          Clear Selection
        </button>
      )}
    </div>
  );
};
