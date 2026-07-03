import { useEffect, useRef, useState } from 'react';

/**
 * Animates a numeric value from its previous value to `target` over `duration` ms
 * with an ease-out curve. Re-animates whenever `target` changes.
 *
 * @param target   The final numeric value to animate toward.
 * @param duration Animation duration in milliseconds (default 800).
 * @returns        The current in-progress display value (a number).
 */
export function useAnimatedCounter(target: number, duration = 800): number {
  const [displayed, setDisplayed] = useState(0);
  const prevRef   = useRef(0);
  const rafRef    = useRef<number>(0);
  const startRef  = useRef<number | null>(null);
  const fromRef   = useRef(0);

  useEffect(() => {
    // Snapshot where we're animating from
    fromRef.current  = prevRef.current;
    startRef.current = null;

    // Ease-out cubic: decelerates toward the end
    const easeOut = (t: number) => 1 - Math.pow(1 - t, 3);

    const tick = (now: number) => {
      if (startRef.current === null) startRef.current = now;
      const elapsed = now - startRef.current;
      const progress = Math.min(elapsed / duration, 1);
      const eased    = easeOut(progress);
      const current  = fromRef.current + (target - fromRef.current) * eased;
      setDisplayed(current);

      if (progress < 1) {
        rafRef.current = requestAnimationFrame(tick);
      } else {
        setDisplayed(target);
        prevRef.current = target;
      }
    };

    rafRef.current = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafRef.current);
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [target, duration]);

  return displayed;
}
