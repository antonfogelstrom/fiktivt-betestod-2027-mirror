// True when the user has asked for less motion (OS setting; prefers-reduced-motion on the web).
// The decorative animations (sun, landscape) stand still then.
import { useEffect, useState } from 'react';
import { AccessibilityInfo } from 'react-native';

export default function useReducedMotion() {
  const [reduce, setReduce] = useState(false);
  useEffect(() => {
    let cancelled = false;
    AccessibilityInfo.isReduceMotionEnabled?.()
      .then((value) => !cancelled && setReduce(Boolean(value)))
      .catch(() => {});
    const sub = AccessibilityInfo.addEventListener?.('reduceMotionChanged', (value) => setReduce(Boolean(value)));
    return () => {
      cancelled = true;
      sub?.remove?.();
    };
  }, []);
  return reduce;
}
