import React from 'react';

interface ChronyxLogoProps {
  collapsed?: boolean;
  size?: 'sm' | 'md' | 'lg';
}

export const ChronyxLogo: React.FC<ChronyxLogoProps> = ({ collapsed = false, size = 'md' }) => {
  const iconSize = size === 'sm' ? 'h-7 w-7' : size === 'lg' ? 'h-11 w-11' : 'h-9 w-9';
  const textSize =
    size === 'sm'
      ? 'text-sm tracking-[0.14em]'
      : size === 'lg'
      ? 'text-xl tracking-[0.16em]'
      : 'text-base sm:text-lg tracking-[0.16em]';

  return (
    <div className="flex items-center gap-3 select-none">
      {/* Hexagonal NF Shield Icon: Crimson Red, Blue & White */}
      <div className={`relative flex items-center justify-center shrink-0 ${iconSize}`}>
        <svg viewBox="0 0 64 64" fill="none" className="h-full w-full" aria-hidden="true">
          <path d="M12 22V40L15 37V24L32 14L44 21L47 19L32 10L12 22Z" fill="#FFFFFF" />
          <path d="M52 24V42L32 54L18 46L21 43L32 50L49 40V26L52 24Z" fill="#DC143C" />
          <path d="M16 44L25 22H31L29 33L37 22H42L32 42H27L29 31L21 44H16Z" fill="#FFFFFF" />
          <path d="M35 22H52L49 27H37L35 22Z" fill="#2563EB" />
          <path d="M34 30H47L45 34H36L33 42H28L34 30Z" fill="#FFFFFF" />
        </svg>
      </div>

      {!collapsed && (
        <div className="flex items-center gap-3">
          <div className="h-6 w-px bg-[#243559]" aria-hidden="true" />
          <span className={`font-extrabold uppercase leading-none ${textSize}`}>
            <span className="text-white">NULL </span>
            <span className="text-[#DC143C]">FORCE</span>
          </span>
        </div>
      )}
    </div>
  );
};
