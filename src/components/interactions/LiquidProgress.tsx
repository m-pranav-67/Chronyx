import React from 'react';

interface LiquidProgressProps {
  value: number | null;
  label: string;
}

export const LiquidProgress: React.FC<LiquidProgressProps> = ({ value, label }) => {
  const clamped = value === null ? 0 : Math.max(0, Math.min(100, value));

  return (
    <div className="flex items-center gap-3.5 rounded-xl border border-[#DCE7E9] bg-[#F5F9FA] p-3.5">
      <div className="relative h-12 w-12 shrink-0 overflow-hidden rounded-lg border border-[#DCE7E9] bg-white">
        <div
          className="absolute inset-x-0 bottom-0 bg-[#24D2E9]/30 transition-all duration-500"
          style={{ height: `${clamped}%` }}
        />
        <div className="relative z-10 flex h-full w-full items-center justify-center font-mono text-xs font-semibold text-[#121D20]">
          {value === null ? '—' : `${clamped}%`}
        </div>
      </div>
      <div>
        <p className="text-xs font-medium text-[#121D20]">{label}</p>
        <p className="mt-0.5 text-[11px] text-[#64757A]">
          {value === null
            ? 'Awaiting measured backend verification data'
            : 'Measured from connected verification runner'}
        </p>
      </div>
    </div>
  );
};
