import React, { useRef } from 'react';
import { animate } from 'animejs';
import { MOTION_DURATION, MOTION_EASE, prefersReducedMotion } from '../../animations/motionTokens';

interface MagneticButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  children: React.ReactNode;
  strength?: number;
}

export const MagneticButton: React.FC<MagneticButtonProps> = ({
  children,
  strength = 4,
  className = '',
  disabled,
  ...props
}) => {
  const ref = useRef<HTMLButtonElement | null>(null);

  const isTouch =
    typeof window !== 'undefined' && window.matchMedia?.('(pointer: coarse)').matches;

  const handleMouseMove = (e: React.MouseEvent<HTMLButtonElement>) => {
    if (prefersReducedMotion() || isTouch || disabled || !ref.current) return;
    const rect = ref.current.getBoundingClientRect();
    const relX = (e.clientX - rect.left) / rect.width - 0.5;
    const relY = (e.clientY - rect.top) / rect.height - 0.5;
    animate(ref.current, {
      translateX: relX * strength * 2,
      translateY: relY * strength * 2,
      duration: MOTION_DURATION.hover,
      ease: MOTION_EASE.standard,
    });
  };

  const handleMouseLeave = () => {
    if (!ref.current || prefersReducedMotion()) return;
    animate(ref.current, {
      translateX: 0,
      translateY: 0,
      duration: MOTION_DURATION.hover,
      ease: MOTION_EASE.snappy,
    });
  };

  return (
    <button
      ref={ref}
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      disabled={disabled}
      className={`active:scale-[0.98] transition-transform duration-100 ${className}`}
      {...props}
    >
      {children}
    </button>
  );
};
