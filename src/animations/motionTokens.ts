export const MOTION_DURATION = {
  buttonPress: 120,
  hover: 150,
  dropdown: 180,
  tab: 240,
  cardEntrance: 300,
  pageTransition: 280,
  modal: 200,
} as const;

export const MOTION_EASE = {
  standard: 'out(3)',
  snappy: 'out(4)',
  smooth: 'inOut(2)',
} as const;

export const prefersReducedMotion = (): boolean => {
  if (typeof window === 'undefined') return false;
  return window.matchMedia?.('(prefers-reduced-motion: reduce)').matches ?? false;
};
