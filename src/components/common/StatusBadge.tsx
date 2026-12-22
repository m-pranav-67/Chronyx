import React from 'react';

interface StatusBadgeProps {
  label: string;
  variant?: 'neutral' | 'azure' | 'warning';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, variant = 'neutral' }) => {
  const styles = {
    neutral: 'border-[#243559] bg-[#162038] text-[#CBD5E1]',
    azure: 'border-[#2563EB]/60 bg-[#2563EB]/15 text-white',
    warning: 'border-[#DC143C]/60 bg-[#DC143C]/15 text-white',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${styles[variant]}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          variant === 'azure'
            ? 'bg-[#3B82F6]'
            : variant === 'warning'
            ? 'bg-[#DC143C]'
            : 'bg-[#CBD5E1]'
        }`}
      />
      {label}
    </span>
  );
};
