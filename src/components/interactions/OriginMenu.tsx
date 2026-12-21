import React, { useEffect, useRef } from 'react';
import { animate } from 'animejs';
import { MOTION_DURATION, MOTION_EASE, prefersReducedMotion } from '../../animations/motionTokens';

interface OriginMenuProps {
  open: boolean;
  onClose: () => void;
  trigger: React.ReactNode;
  children: React.ReactNode;
  align?: 'left' | 'right';
  widthClass?: string;
}

export const OriginMenu: React.FC<OriginMenuProps> = ({
  open,
  onClose,
  trigger,
  children,
  align = 'right',
  widthClass = 'w-64',
}) => {
  const containerRef = useRef<HTMLDivElement | null>(null);
  const menuRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    if (menuRef.current && !prefersReducedMotion()) {
      animate(menuRef.current, {
        opacity: [0, 1],
        scale: [0.95, 1],
        translateY: [-4, 0],
        duration: MOTION_DURATION.dropdown,
        ease: MOTION_EASE.snappy,
      });
    }
    const handleKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    const handleClickOutside = (e: MouseEvent) => {
      if (containerRef.current && !containerRef.current.contains(e.target as Node)) {
        onClose();
      }
    };
    window.addEventListener('keydown', handleKey);
    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      window.removeEventListener('keydown', handleKey);
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, [open, onClose]);

  return (
    <div ref={containerRef} className="relative">
      {trigger}
      {open && (
        <div
          ref={menuRef}
          style={{ transformOrigin: align === 'right' ? 'top right' : 'top left' }}
          className={`absolute ${
            align === 'right' ? 'right-0' : 'left-0'
          } z-40 mt-2 ${widthClass} rounded-xl border border-[#DCE7E9] bg-white p-3.5 shadow-lg`}
        >
          {children}
        </div>
      )}
    </div>
  );
};
