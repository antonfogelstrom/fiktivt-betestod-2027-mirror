// The decorative sun in the backdrop, animated with React Native's own Animated API:
// the glow breathes, the sun floats a few pixels up and down, and a ring of rays turns slowly.
// With "reduce motion" on (OS setting, prefers-reduced-motion on the web) it stays still.
import { useEffect, useRef } from 'react';
import { Animated, Easing, Platform, StyleSheet, View } from 'react-native';
import { colors } from '../theme';
import useReducedMotion from '../useReducedMotion';

const BREATH_MS = 4000; // one slow breath: glow out and back
const TURN_MS = 60000; // one full turn of the rays
const RAYS = 12;
const SUN = 90;
const RING = 170; // the rays sit on this circle around the sun

// The native driver is not available on the web build.
const useNativeDriver = Platform.OS !== 'web';

export default function Sun() {
  const breath = useRef(new Animated.Value(0)).current;
  const turn = useRef(new Animated.Value(0)).current;
  const still = useReducedMotion();

  useEffect(() => {
    if (still) {
      breath.setValue(0);
      turn.setValue(0);
      return undefined;
    }
    const breathing = Animated.loop(
      Animated.sequence([
        Animated.timing(breath, { toValue: 1, duration: BREATH_MS / 2, easing: Easing.inOut(Easing.sin), useNativeDriver }),
        Animated.timing(breath, { toValue: 0, duration: BREATH_MS / 2, easing: Easing.inOut(Easing.sin), useNativeDriver }),
      ]),
    );
    const turning = Animated.loop(
      Animated.timing(turn, { toValue: 1, duration: TURN_MS, easing: Easing.linear, useNativeDriver }),
    );
    breathing.start();
    turning.start();
    return () => {
      breathing.stop();
      turning.stop();
    };
  }, [still, breath, turn]);

  const glowStyle = {
    opacity: breath.interpolate({ inputRange: [0, 1], outputRange: [0.08, 0.15] }),
    transform: [{ scale: breath.interpolate({ inputRange: [0, 1], outputRange: [1, 1.12] }) }],
  };
  const floatStyle = {
    transform: [{ translateY: breath.interpolate({ inputRange: [0, 1], outputRange: [0, -8] }) }],
  };
  const raysStyle = {
    opacity: breath.interpolate({ inputRange: [0, 1], outputRange: [0.35, 0.6] }),
    transform: [{ rotate: turn.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] }) }],
  };

  return (
    <>
      <Animated.View style={[styles.decor, styles.glow, glowStyle]} />
      <Animated.View style={[styles.decor, styles.sunBox, floatStyle]}>
        <Animated.View style={[styles.rays, raysStyle]}>
          {Array.from({ length: RAYS }, (_, i) => (
            <View key={i} style={[styles.rayArm, { transform: [{ rotate: `${(360 / RAYS) * i}deg` }] }]}>
              <View style={styles.ray} />
            </View>
          ))}
        </Animated.View>
        <View style={styles.sun} />
      </Animated.View>
    </>
  );
}

const styles = StyleSheet.create({
  decor: { position: 'absolute', pointerEvents: 'none' },
  glow: {
    top: -120,
    right: -80,
    width: 420,
    height: 420,
    borderRadius: 210,
    backgroundColor: colors.sunGlow,
  },
  // A RING-sized box centred where the sun was (top 150, right 70, 90 px).
  sunBox: {
    top: 150 - (RING - SUN) / 2,
    right: 70 - (RING - SUN) / 2,
    width: RING,
    height: RING,
    alignItems: 'center',
    justifyContent: 'center',
  },
  rays: { position: 'absolute', width: RING, height: RING },
  // Each arm spans the ring vertically and is rotated around the centre; its ray sits at the top.
  rayArm: { position: 'absolute', left: RING / 2 - 2, top: 0, width: 4, height: RING, alignItems: 'center' },
  ray: { width: 4, height: 22, borderRadius: 2, backgroundColor: colors.sunGlow },
  sun: {
    width: SUN,
    height: SUN,
    borderRadius: SUN / 2,
    backgroundColor: colors.sun,
    opacity: 0.9,
    shadowColor: colors.sunGlow,
    shadowOpacity: 0.6,
    shadowRadius: 40,
  },
});
