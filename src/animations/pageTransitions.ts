import { animate, stagger } from 'animejs';
import { MOTION_DURATION, MOTION_EASE } from './motionTokens';

export function animatePageSections(root: HTMLElement, selector = '[data-aurora-section]') {
  const targets = root.querySelectorAll(selector);
  if (!targets.length) return;

  animate(targets, {
    opacity: [0, 1],
    translateY: [10, 0],
    duration: MOTION_DURATION.pageTransition,
    delay: stagger(45),
    ease: MOTION_EASE.standard,
  });
}
