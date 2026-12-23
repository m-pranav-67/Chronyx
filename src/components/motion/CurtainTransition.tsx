import React from 'react';
import { motion, AnimatePresence, useReducedMotion } from 'motion/react';
import { useLocation } from 'react-router-dom';

interface CurtainTransitionProps {
  children: React.ReactNode;
}

export const CurtainTransition: React.FC<CurtainTransitionProps> = ({ children }) => {
  const location = useLocation();
  const prefersReduced = useReducedMotion();

  if (prefersReduced) {
    return <div key={location.pathname}>{children}</div>;
  }

  return (
    <AnimatePresence mode="wait">
      <motion.div
        key={location.pathname}
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.2, ease: [0.22, 1, 0.36, 1] }}
        className="relative min-h-screen"
      >
        {/* Upper Mechanical Shutter */}
        <motion.div
          initial={{ scaleY: 1 }}
          animate={{ scaleY: 0 }}
          exit={{ scaleY: 1 }}
          transition={{ duration: 0.42, ease: [0.76, 0, 0.24, 1] }}
          style={{ transformOrigin: 'top' }}
          className="pointer-events-none fixed inset-x-0 top-0 z-50 h-1/2 bg-[#17191C] border-b border-[#D8B83F]/60"
          aria-hidden="true"
        />
        {/* Lower Mechanical Shutter */}
        <motion.div
          initial={{ scaleY: 1 }}
          animate={{ scaleY: 0 }}
          exit={{ scaleY: 1 }}
          transition={{ duration: 0.42, ease: [0.76, 0, 0.24, 1] }}
          style={{ transformOrigin: 'bottom' }}
          className="pointer-events-none fixed inset-x-0 bottom-0 z-50 h-1/2 bg-[#17191C] border-t border-[#D8B83F]/60"
          aria-hidden="true"
        />
        {children}
      </motion.div>
    </AnimatePresence>
  );
};
