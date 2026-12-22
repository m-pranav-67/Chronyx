import React from 'react';
import type { LucideIcon } from 'lucide-react';
import { GlyphIcon } from '../icons/GlyphIcon';
import type { GlyphName } from '../icons/IconRegistry';

interface EmptyStateProps {
  icon?: LucideIcon;
  glyph?: GlyphName;
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  secondaryActionLabel?: string;
  onSecondaryAction?: () => void;
  compact?: boolean;
}

export const EmptyState: React.FC<EmptyStateProps> = ({
  icon: Icon,
  glyph,
  title,
  description,
  actionLabel,
  onAction,
  secondaryActionLabel,
  onSecondaryAction,
  compact = false,
}) => {
  return (
    <div
      className={`flex flex-col items-center justify-center rounded-xl border border-dashed border-[#243559] bg-[#0F172A]/80 text-center ${
        compact ? 'px-6 py-8' : 'px-6 py-14'
      }`}
    >
      <div className="mb-3.5 flex h-11 w-11 items-center justify-center rounded-lg border border-[#243559] bg-[#162038]">
        {glyph ? (
          <GlyphIcon name={glyph} size={22} />
        ) : Icon ? (
          <Icon className="h-5 w-5 text-[#3B82F6]" />
        ) : null}
      </div>
      <h3 className="text-sm font-semibold text-white">{title}</h3>
      <p className="mt-1.5 max-w-md text-xs leading-relaxed text-[#CBD5E1]">{description}</p>
      {(actionLabel || secondaryActionLabel) && (
        <div className="mt-5 flex flex-wrap items-center justify-center gap-2.5">
          {actionLabel && onAction && (
            <button
              type="button"
              onClick={onAction}
              className="inline-flex items-center gap-1.5 rounded-lg bg-[#DC143C] px-3.5 py-2 text-xs font-semibold text-white hover:bg-[#B91C1C] transition-colors focus:outline-none focus:ring-2 focus:ring-[#DC143C]/50"
            >
              {actionLabel}
            </button>
          )}
          {secondaryActionLabel && onSecondaryAction && (
            <button
              type="button"
              onClick={onSecondaryAction}
              className="inline-flex items-center gap-1.5 rounded-lg border border-[#243559] bg-[#162038] px-3.5 py-2 text-xs font-medium text-[#CBD5E1] hover:text-white hover:border-[#3B82F6] transition-colors"
            >
              {secondaryActionLabel}
            </button>
          )}
        </div>
      )}
    </div>
  );
};
