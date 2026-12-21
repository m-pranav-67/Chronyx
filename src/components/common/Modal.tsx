import React, { useEffect, useRef } from 'react';
import { animate } from 'animejs';
import { GlyphIcon } from '../icons/GlyphIcon';
import { MOTION_DURATION, MOTION_EASE, prefersReducedMotion } from '../../animations/motionTokens';

interface ModalProps {
  open: boolean;
  onClose: () => void;
  title: string;
  description?: string;
  children: React.ReactNode;
  maxWidthClass?: string;
}

export const Modal: React.FC<ModalProps> = ({
  open,
  onClose,
  title,
  description,
  children,
  maxWidthClass = 'max-w-lg',
}) => {
  const panelRef = useRef<HTMLDivElement | null>(null);

  useEffect(() => {
    if (!open) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    if (panelRef.current && !prefersReducedMotion()) {
      animate(panelRef.current, {
        opacity: [0, 1],
        scale: [0.97, 1],
        duration: MOTION_DURATION.modal,
        ease: MOTION_EASE.snappy,
      });
    }
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open, onClose]);

  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#121D20]/35 p-4 backdrop-blur-xs"
      role="dialog"
      aria-modal="true"
      aria-labelledby="modal-title"
    >
      <div
        ref={panelRef}
        className={`w-full ${maxWidthClass} rounded-xl border border-[#DCE7E9] bg-white shadow-xl`}
      >
        <div className="flex items-start justify-between border-b border-[#DCE7E9] px-5 py-4">
          <div>
            <h2 id="modal-title" className="text-base font-semibold text-[#121D20]">
              {title}
            </h2>
            {description && <p className="mt-1 text-xs text-[#64757A]">{description}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1.5 text-[#64757A] hover:bg-[#E9F9FB] hover:text-[#121D20] transition-colors"
            aria-label="Close modal"
          >
            <GlyphIcon name="close" size={16} />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  );
};
