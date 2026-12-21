import React from 'react';

interface StatusBadgeProps {
  label: string;
  variant?: 'neutral' | 'azure' | 'warning';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, variant = 'neutral' }) => {
  const styles = {
    neutral: 'border-[#263449] bg-[#151F2D] text-[#91A0B5]',
    azure: 'border-[#168BFF]/40 bg-[#168BFF]/10 text-[#168BFF]',
    warning: 'border-amber-500/30 bg-amber-500/10 text-amber-300',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${styles[variant]}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          variant === 'azure'
            ? 'bg-[#168BFF]'
            : variant === 'warning'
            ? 'bg-amber-400'
            : 'bg-[#91A0B5]'
        }`}
      />
      {label}
    </span>
  );
};
