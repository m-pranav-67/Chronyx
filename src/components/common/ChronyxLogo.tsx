import React from 'react';

interface ChronyxLogoProps {
  collapsed?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export const ChronyxLogo: React.FC<ChronyxLogoProps> = ({ collapsed = false, size = 'md' }) => {
  const iconSize = size === 'sm' ? 'h-6 w-6' : size === 'lg' ? 'h-9 w-9' : 'h-7 w-7';
  const textSize = size === 'sm' ? 'text-sm' : size === 'lg' ? 'text-xl' : 'text-base';

  return (
    <div className="flex items-center gap-2.5 select-none">
      <div
        className={`relative flex items-center justify-center rounded-lg border border-[#168BFF]/40 bg-gradient-to-br from-[#168BFF]/20 to-[#0866D9]/10 ${iconSize}`}
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          className="h-4 w-4 text-[#168BFF]"
          stroke="currentColor"
          strokeWidth="2"
          strokeLinecap="round"
          strokeLinejoin="round"
        >
          <path d="M12 2L3 7v10l9 5 9-5V7l-9-5z" />
          <path d="M12 22V12" />
          <path d="M12 12l9-5" />
          <path d="M12 12L3 7" />
        </svg>
      </div>
      {!collapsed && (
        <span className={`font-semibold tracking-[0.14em] text-white ${textSize}`}>
          CHRONYX
        </span>
      )}
    </div>
  );
};
