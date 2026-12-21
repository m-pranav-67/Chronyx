import React, { useRef } from 'react';
import { animate } from 'animejs';
import { MOTION_DURATION, MOTION_EASE, prefersReducedMotion } from '../../animations/motionTokens';

interface ToggleSquashProps {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label?: string;
  id?: string;
  disabled?: boolean;
}

export const ToggleSquash: React.FC<ToggleSquashProps> = ({
  checked,
  onChange,
  label,
  id,
  disabled = false,
}) => {
  const thumbRef = useRef<HTMLSpanElement | null>(null);

  const handleToggle = () => {
    if (disabled) return;
    if (thumbRef.current && !prefersReducedMotion()) {
      animate(thumbRef.current, {
        scaleX: [1, 1.24, 1],
        scaleY: [1, 0.84, 1],
        duration: MOTION_DURATION.tab,
        ease: MOTION_EASE.snappy,
      });
    }
    onChange(!checked);
  };

  return (
    <button
      id={id}
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={handleToggle}
      className={`relative inline-flex h-6 w-11 shrink-0 cursor-pointer items-center rounded-full border p-0.5 transition-colors duration-200 focus:outline-none focus:ring-2 focus:ring-[#24D2E9]/50 disabled:cursor-not-allowed disabled:opacity-50 ${
        checked
          ? 'border-[#24D2E9] bg-[#24D2E9]'
          : 'border-[#DCE7E9] bg-[#F5F9FA]'
      }`}
    >
      <span
        ref={thumbRef}
        className={`block h-4.5 w-4.5 rounded-full bg-white shadow-sm transition-transform duration-200 ${
          checked ? 'translate-x-5' : 'translate-x-0'
        }`}
      />
    </button>
  );
};
