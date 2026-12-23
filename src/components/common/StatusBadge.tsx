import React from 'react';

interface StatusBadgeProps {
  label: string;
  variant?: 'neutral' | 'azure' | 'warning';
}

export const StatusBadge: React.FC<StatusBadgeProps> = ({ label, variant = 'neutral' }) => {
  const styles = {
    neutral: 'border-[#3A4147] bg-[#252B30] text-[#C5C8C4]',
    azure: 'border-[#D8B83F]/60 bg-[#D8B83F]/15 text-[#D8B83F]',
    warning: 'border-[#B51F3A]/60 bg-[#B51F3A]/15 text-[#F1F3F2]',
  };

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-[11px] font-medium ${styles[variant]}`}
    >
      <span
        className={`h-1.5 w-1.5 rounded-full ${
          variant === 'azure'
            ? 'bg-[#D8B83F]'
            : variant === 'warning'
            ? 'bg-[#B51F3A]'
            : 'bg-[#C5C8C4]'
        }`}
      />
      {label}
    </span>
  );
};
