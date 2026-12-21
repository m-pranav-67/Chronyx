import { useEffect, useRef } from 'react';
import { createScope } from 'animejs';
import { prefersReducedMotion } from './motionTokens';

/**
 * Scoped Anime.js hook that cleans up all animation instances on unmount.
 */
export function useAnimeScope<T extends HTMLElement>(
  setup: (root: T) => void,
  deps: React.DependencyList = []
) {
  const rootRef = useRef<T | null>(null);

  useEffect(() => {
    const el = rootRef.current;
    if (!el || prefersReducedMotion()) return;

    const scope = createScope({ root: el }).add(() => {
      setup(el);
    });

    return () => {
      scope.revert();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);

  return rootRef;
}
