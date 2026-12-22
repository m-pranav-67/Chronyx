import React, { useEffect, useRef, useState } from 'react';
import { GlyphIcon } from '../icons/GlyphIcon';

interface HoldToConfirmProps {
  label: string;
  holdingLabel?: string;
  durationMs?: number;
  onConfirm: () => void;
  disabled?: boolean;
}

export const HoldToConfirm: React.FC<HoldToConfirmProps> = ({
  label,
  holdingLabel = 'Hold to confirm...',
  durationMs = 1200,
  onConfirm,
  disabled = false,
}) => {
  const [holding, setHolding] = useState(false);
  const [progress, setProgress] = useState(0);
  const rafRef = useRef<number | null>(null);
  const startRef = useRef<number>(0);

  const cancelHold = () => {
    setHolding(false);
    setProgress(0);
    if (rafRef.current !== null) {
      cancelAnimationFrame(rafRef.current);
      rafRef.current = null;
    }
  };

  const startHold = () => {
    if (disabled) return;
    setHolding(true);
    startRef.current = performance.now();

    const tick = (now: number) => {
      const elapsed = now - startRef.current;
      const pct = Math.min(100, (elapsed / durationMs) * 100);
      setProgress(pct);
      if (pct >= 100) {
        cancelHold();
        onConfirm();
      } else {
        rafRef.current = requestAnimationFrame(tick);
      }
    };

    rafRef.current = requestAnimationFrame(tick);
  };

  useEffect(() => {
    return () => {
      if (rafRef.current !== null) cancelAnimationFrame(rafRef.current);
    };
  }, []);

  return (
    <button
      type="button"
      disabled={disabled}
      onPointerDown={startHold}
      onPointerUp={cancelHold}
      onPointerLeave={cancelHold}
      onPointerCancel={cancelHold}
      onKeyDown={(e) => {
        if ((e.key === 'Enter' || e.key === ' ') && !holding) {
          e.preventDefault();
          startHold();
        }
      }}
      onKeyUp={(e) => {
        if (e.key === 'Enter' || e.key === ' ') {
          cancelHold();
        }
      }}
      aria-label={`${label} (press and hold)`}
      className="relative inline-flex items-center gap-2 overflow-hidden rounded-lg border border-[#E58E9C] bg-[#E58E9C]/15 px-3.5 py-2 text-xs font-medium text-[#121D20] transition-colors hover:bg-[#E58E9C]/25 focus:outline-none focus:ring-2 focus:ring-[#E58E9C]/50 disabled:cursor-not-allowed disabled:opacity-50 select-none"
    >
      <span
        className="pointer-events-none absolute inset-y-0 left-0 bg-[#E58E9C]/35 transition-none"
        style={{ width: `${progress}%` }}
      />
      <GlyphIcon name="delete" size={14} className="relative" />
      <span className="relative">{holding ? holdingLabel : label}</span>
    </button>
  );
};
