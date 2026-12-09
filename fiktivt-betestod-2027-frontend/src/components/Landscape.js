// The animated farm landscape behind the app, drawn only with Views (no images, no packages):
// three hills that glide sideways at different speeds (parallax), a falu-red barn, a silo and a
// farmer walking between them on the far hill, a tractor harrowing a ploughed field on the right
// hill, a fence, grazing cows and sheep and a farmer with a pitchfork on the near hill, and
// clouds drifting across.
// Everything on a hill moves with that hill. With "reduce motion" on, the scene stands still.
import { useEffect, useMemo, useRef } from 'react';
import { Animated, Easing, Platform, StyleSheet, useWindowDimensions, View } from 'react-native';
import { colors } from '../theme';
import useReducedMotion from '../useReducedMotion';

// The native driver is not available on the web build.
const useNativeDriver = Platform.OS !== 'web';

// Hills are big circles whose tops peek up from the bottom edge.
const R = 900; // radius
const FAR = { left: -900, bottom: -1560 }; // crest 240 px above the bottom, at x = 0
const MID = { right: -1000, bottom: -1640 }; // crest 160 px up, just right of the screen
const NEAR = { left: -500, bottom: -1690 }; // crest 110 px up, at x = 400

// Height of a hill's top edge above the screen bottom at x (centre cx), or null beside the hill.
function crest(x, cx, bottom) {
  const d = R * R - (x - cx) * (x - cx);
  return d < 0 ? null : bottom + R + Math.sqrt(d);
}
const farY = (x) => crest(x, FAR.left + R, FAR.bottom);
const nearY = (x) => crest(x, NEAR.left + R, NEAR.bottom);
// The right hill is placed from the right edge: d = distance from the right edge of the window.
// In x = -d coordinates (0 at the right edge, growing to the right) its centre is at MID_C = 100,
// i.e. 100 px beyond the right edge.
const MID_C = -MID.right - R;
const midY = (d) => crest(-d, MID_C, MID.bottom);
// Slope angle (degrees, screen rotation) of a hill top at x with centre cx: uphill to the right = negative.
const tilt = (x, cx) => (-Math.atan((cx - x) / Math.sqrt(R * R - (x - cx) * (x - cx))) * 180) / Math.PI;

// Interpolation tables along a path: n+1 samples of fn(t), t = 0..1.
function samples(n, fn) {
  const input = [];
  const output = [];
  for (let i = 0; i <= n; i += 1) {
    input.push(i / n);
    output.push(fn(i / n));
  }
  return { inputRange: input, outputRange: output };
}

// Back and forth along a path: `pos` runs 0 → 1, pause, turn (`face` 1 → -1), back 1 → 0, pause,
// turn again. Stands still with `still`.
function usePatrol(ms, still, pauseMs = 1500, delay = 0) {
  const pos = useRef(new Animated.Value(0)).current;
  const face = useRef(new Animated.Value(1)).current;
  useEffect(() => {
    if (still) {
      pos.setValue(0);
      face.setValue(1);
      return undefined;
    }
    const ease = Easing.inOut(Easing.quad);
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(pos, { toValue: 1, duration: ms, easing: ease, useNativeDriver }),
        Animated.delay(pauseMs),
        Animated.timing(face, { toValue: -1, duration: 600, easing: ease, useNativeDriver }),
        Animated.timing(pos, { toValue: 0, duration: ms, easing: ease, useNativeDriver }),
        Animated.delay(pauseMs),
        Animated.timing(face, { toValue: 1, duration: 600, easing: ease, useNativeDriver }),
      ]),
    );
    const timer = setTimeout(() => loop.start(), delay);
    return () => {
      clearTimeout(timer);
      loop.stop();
    };
  }, [ms, still, pauseMs, delay, pos, face]);
  return { pos, face };
}

// A value that runs 0 → 1 over and over (wheels, smoke, dust).
function useCycle(ms, still, delay = 0) {
  const v = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (still) {
      v.setValue(0);
      return undefined;
    }
    const loop = Animated.loop(Animated.timing(v, { toValue: 1, duration: ms, easing: Easing.linear, useNativeDriver }));
    const timer = setTimeout(() => loop.start(), delay);
    return () => {
      clearTimeout(timer);
      loop.stop();
    };
  }, [ms, still, delay, v]);
  return v;
}

// A value that swings 0 → 1 → 0 forever with a soft ease; stands still when `still` is set.
function useSwing(ms, still, delay = 0) {
  const v = useRef(new Animated.Value(0)).current;
  useEffect(() => {
    if (still) {
      v.setValue(0);
      return undefined;
    }
    const ease = Easing.inOut(Easing.sin);
    const loop = Animated.loop(
      Animated.sequence([
        Animated.timing(v, { toValue: 1, duration: ms / 2, easing: ease, useNativeDriver }),
        Animated.timing(v, { toValue: 0, duration: ms / 2, easing: ease, useNativeDriver }),
      ]),
    );
    const timer = setTimeout(() => loop.start(), delay);
    return () => {
      clearTimeout(timer);
      loop.stop();
    };
  }, [ms, still, delay, v]);
  return v;
}

// A value that runs 0 → 1 and starts over (for clouds crossing the sky).
function useDrift(ms, still, startAt) {
  const v = useRef(new Animated.Value(startAt)).current;
  useEffect(() => {
    if (still) return undefined;
    let loop;
    // First finish the lap from the start position, then loop full laps.
    const first = Animated.timing(v, { toValue: 1, duration: ms * (1 - startAt), easing: Easing.linear, useNativeDriver });
    first.start(({ finished }) => {
      if (!finished) return;
      v.setValue(0);
      loop = Animated.loop(Animated.timing(v, { toValue: 1, duration: ms, easing: Easing.linear, useNativeDriver }));
      loop.start();
    });
    return () => {
      first.stop();
      loop?.stop();
    };
  }, [ms, still, startAt, v]);
  return v;
}

const sway = (v, px) => ({ transform: [{ translateX: v.interpolate({ inputRange: [0, 1], outputRange: [-px, px] }) }] });

export default function Landscape() {
  const still = useReducedMotion();
  const { width } = useWindowDimensions();

  // Parallax: the nearer the hill, the further and faster it glides.
  const far = useSwing(36000, still);
  const mid = useSwing(28000, still, 1500);
  const near = useSwing(22000, still, 3000);

  return (
    <View style={styles.fill} pointerEvents="none">
      <Cloud width={width} top={70} scale={1} ms={90000} startAt={0.15} still={still} />
      <Cloud width={width} top={190} scale={0.7} ms={120000} startAt={0.6} still={still} />
      <Cloud width={width} top={300} scale={0.85} ms={105000} startAt={0.85} still={still} />

      <Animated.View style={[styles.fill, sway(far, 14)]}>
        <View style={[styles.hill, FAR, { backgroundColor: colors.hillFar }]} />
        <Barn x={190} />
        <Silo x={268} />
        <Farmer from={120} to={330} hillY={farY} still={still} />
      </Animated.View>

      <Animated.View style={[styles.fill, sway(mid, 24)]}>
        <View style={[styles.hill, MID, { backgroundColor: colors.hillMid }]} />
        <Field from={20} to={270} />
        <Tractor from={250} to={40} still={still} />
      </Animated.View>

      <Animated.View style={[styles.fill, sway(near, 36)]}>
        <View style={[styles.hill, NEAR, { backgroundColor: colors.hillNear }]} />
        <Fence from={120} to={330} />
        <PitchforkFarmer x={336} still={still} />
        <Animal kind="ko" x={360} ms={26000} still={still} delay={0} />
        <Animal kind="far" x={430} ms={19000} still={still} delay={2500} />
        <Animal kind="far" x={470} ms={23000} still={still} delay={6000} flip />
        <Animal kind="ko" x={520} ms={31000} still={still} delay={4000} flip />
        <Animal kind="far" x={585} ms={21000} still={still} delay={1200} />
      </Animated.View>
    </View>
  );
}

// A soft cloud of three overlapping pills, crossing the whole window from left to right.
function Cloud({ width, top, scale, ms, startAt, still }) {
  const v = useDrift(ms, still, startAt);
  const w = 160 * scale;
  const style = {
    top,
    width: w,
    height: 60 * scale,
    transform: [{ translateX: v.interpolate({ inputRange: [0, 1], outputRange: [-w - 40, width + 40] }) }],
  };
  return (
    <Animated.View style={[styles.cloud, style]}>
      <View style={[styles.puff, { left: 0, top: 24 * scale, width: 90 * scale, height: 34 * scale }]} />
      <View style={[styles.puff, { left: 40 * scale, top: 4 * scale, width: 70 * scale, height: 50 * scale }]} />
      <View style={[styles.puff, { left: 80 * scale, top: 20 * scale, width: 80 * scale, height: 38 * scale }]} />
    </Animated.View>
  );
}

// A falu-red barn with white trim and a dark roof, standing on the far hill.
function Barn({ x }) {
  const W = 58;
  const base = farY(x + W / 2) - 4;
  return (
    <View style={[styles.abs, { left: x, bottom: base, width: W, alignItems: 'center' }]}>
      <View style={[styles.roof, { borderLeftWidth: W / 2 + 6, borderRightWidth: W / 2 + 6, borderBottomWidth: 24 }]} />
      <View style={styles.barnBody}>
        <View style={styles.barnDoor}>
          <View style={styles.barnCrossA} />
          <View style={styles.barnCrossB} />
        </View>
      </View>
    </View>
  );
}

function Silo({ x }) {
  const base = farY(x + 9) - 4;
  return (
    <View style={[styles.abs, { left: x, bottom: base, alignItems: 'center' }]}>
      <View style={styles.siloDome} />
      <View style={styles.siloBody} />
    </View>
  );
}

// Posts every 24 px along the near hill's curve, joined by two rails that follow the slope.
function Fence({ from, to }) {
  const parts = useMemo(() => {
    const posts = [];
    for (let x = from; x <= to; x += 24) {
      const y = nearY(x);
      if (y !== null) posts.push({ x, y: y - 3 });
    }
    const rails = [];
    for (let i = 1; i < posts.length; i += 1) {
      const a = posts[i - 1];
      const b = posts[i];
      const dx = b.x - a.x;
      const dy = b.y - a.y;
      const len = Math.hypot(dx, dy);
      const angle = -(Math.atan2(dy, dx) * 180) / Math.PI;
      for (const h of [6, 12]) {
        rails.push({ key: `${i}-${h}`, left: (a.x + b.x) / 2 - len / 2 + 1.5, bottom: (a.y + b.y) / 2 + h, len, angle });
      }
    }
    return { posts, rails };
  }, [from, to]);
  return (
    <>
      {parts.rails.map((r) => (
        <View key={r.key} style={[styles.rail, { left: r.left, bottom: r.bottom, width: r.len, transform: [{ rotate: `${r.angle}deg` }] }]} />
      ))}
      {parts.posts.map((p) => (
        <View key={p.x} style={[styles.post, { left: p.x, bottom: p.y }]} />
      ))}
    </>
  );
}

// A cow (`ko`) or sheep (`far`) that ambles a little back and forth and dips its head to graze.
function Animal({ kind, x, ms, still, delay, flip = false }) {
  const walk = useSwing(ms, still, delay);
  const graze = useSwing(3200, still, delay + 800);
  const cow = kind === 'ko';
  const w = cow ? 38 : 26;
  const base = nearY(x + w / 2) - 3;

  const walkStyle = {
    transform: [
      { translateX: walk.interpolate({ inputRange: [0, 1], outputRange: [-14, 14] }) },
      { scaleX: flip ? -1 : 1 },
    ],
  };
  const headStyle = { transform: [{ translateY: graze.interpolate({ inputRange: [0, 1], outputRange: [0, cow ? 5 : 4] }) }] };

  return (
    <Animated.View style={[styles.abs, { left: x, bottom: base, width: w + 10, height: cow ? 26 : 20 }, walkStyle]}>
      {cow ? (
        <>
          <View style={[styles.leg, { left: 6, height: 9 }]} />
          <View style={[styles.leg, { left: 26, height: 9 }]} />
          <View style={styles.cowBody}>
            <View style={styles.cowPatch} />
          </View>
          <Animated.View style={[styles.cowHead, headStyle]} />
        </>
      ) : (
        <>
          <View style={[styles.leg, { left: 6, height: 7 }]} />
          <View style={[styles.leg, { left: 17, height: 7 }]} />
          <View style={styles.sheepBody} />
          <Animated.View style={[styles.sheepHead, headStyle]} />
        </>
      )}
    </Animated.View>
  );
}

// Ploughed furrows on the right hill: three lines under its top edge, following the curve.
function Field({ from, to }) {
  const rows = useMemo(() => {
    const out = [];
    for (const depth of [7, 14, 21, 28]) {
      for (let d = from; d < to; d += 18) {
        const d2 = Math.min(d + 18, to);
        const y1 = midY(d) - depth;
        const y2 = midY(d2) - depth;
        const dx = -(d2 - d); // moving left on screen
        const len = Math.hypot(dx, y2 - y1);
        const angle = -(Math.atan2(y2 - y1, dx) * 180) / Math.PI + 180;
        out.push({ key: `${depth}-${d}`, right: (d + d2) / 2 - len / 2, bottom: (y1 + y2) / 2, len, angle });
      }
    }
    return out;
  }, [from, to]);
  return rows.map((r) => (
    <View key={r.key} style={[styles.furrow, { right: r.right, bottom: r.bottom, width: r.len, transform: [{ rotate: `${r.angle}deg` }] }]} />
  ));
}

// A tractor with a farmer in the cab, pulling a harrow back and forth across the field on the
// right hill. It follows the hill's curve and tilt, turns at the ends, the wheels turn, the
// exhaust puffs smoke and dust rises behind the harrow. `from`/`to` are distances from the right edge.
const TBOX = 90; // the box is centred on the tractor body, so turning around flips it in place
function Tractor({ from, to, still }) {
  const { pos, face } = usePatrol(16000, still, 1800, 800);
  const wheel = useCycle(1400, still);
  const puff = useCycle(1800, still);
  const dust = useCycle(1100, still, 300);

  const path = useMemo(() => {
    const at = (t) => from + (to - from) * t;
    return {
      x: samples(10, (t) => -(at(t) - TBOX / 2)),
      y: samples(10, (t) => -(midY(at(t)) - 3)),
      r: samples(10, (t) => `${tilt(-at(t), MID_C)}deg`),
    };
  }, [from, to]);

  const move = {
    transform: [
      { translateX: pos.interpolate(path.x) },
      { translateY: pos.interpolate(path.y) },
      { rotate: pos.interpolate(path.r) },
      { scaleX: face },
    ],
  };
  const spin = { transform: [{ rotate: wheel.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] }) }] };
  const smoke = {
    opacity: puff.interpolate({ inputRange: [0, 0.15, 1], outputRange: [0, 0.6, 0] }),
    transform: [
      { translateY: puff.interpolate({ inputRange: [0, 1], outputRange: [0, -16] }) },
      { translateX: puff.interpolate({ inputRange: [0, 1], outputRange: [0, -6] }) },
      { scale: puff.interpolate({ inputRange: [0, 1], outputRange: [0.5, 1.6] }) },
    ],
  };
  const dustStyle = {
    opacity: dust.interpolate({ inputRange: [0, 0.2, 1], outputRange: [0, 0.45, 0] }),
    transform: [
      { translateX: dust.interpolate({ inputRange: [0, 1], outputRange: [0, -10] }) },
      { translateY: dust.interpolate({ inputRange: [0, 1], outputRange: [0, -6] }) },
      { scale: dust.interpolate({ inputRange: [0, 1], outputRange: [0.6, 1.5] }) },
    ],
  };

  return (
    <Animated.View style={[styles.tractorBox, move]}>
      {/* Harrow behind the tractor: drawbar, frame and tines, with dust rising from the soil */}
      <Animated.View style={[styles.dust, dustStyle]} />
      <View style={styles.drawbar} />
      <View style={styles.harrow}>
        {[0, 1, 2, 3].map((i) => (
          <View key={i} style={[styles.tine, { left: 1 + i * 4.5 }]} />
        ))}
      </View>
      {/* Tractor body */}
      <View style={styles.hood} />
      <View style={styles.cab}>
        <View style={styles.window}>
          <View style={styles.driverHat} />
          <View style={styles.driverHead} />
        </View>
      </View>
      <View style={styles.cabRoof} />
      <View style={styles.exhaust} />
      <Animated.View style={[styles.smoke, smoke]} />
      <Animated.View style={[styles.wheel, styles.rearWheel, spin]}>
        <View style={styles.spokeH} />
        <View style={styles.spokeV} />
        <View style={styles.hub} />
      </Animated.View>
      <Animated.View style={[styles.wheel, styles.frontWheel, spin]}>
        <View style={styles.spokeH} />
        <View style={styles.spokeV} />
        <View style={[styles.hub, styles.hubSmall]} />
      </Animated.View>
    </Animated.View>
  );
}

// A farmer in a straw hat and blue boiler suit. `children` are drawn in front (tools).
function FarmerFigure({ legA, legB, arm, children }) {
  return (
    <>
      <Animated.View style={[styles.farmerLeg, { left: 4 }, legA]} />
      <Animated.View style={[styles.farmerLeg, { left: 8 }, legB]} />
      <View style={styles.farmerBody} />
      <View style={styles.farmerHead} />
      <View style={styles.hatCrown} />
      <View style={styles.hatBrim} />
      <Animated.View style={[styles.farmerArm, arm]}>{children}</Animated.View>
    </>
  );
}

// A farmer walking back and forth along the far hill (between the barn and the silo).
function Farmer({ from, to, hillY, still }) {
  const { pos, face } = usePatrol(20000, still, 2500, 2000);
  const step = useSwing(700, still);
  const path = useMemo(() => {
    const at = (t) => from + (to - from) * t;
    return {
      x: samples(12, (t) => at(t) - 7),
      y: samples(12, (t) => -(hillY(at(t)) - 4)),
    };
  }, [from, to, hillY]);
  const move = { transform: [{ translateX: pos.interpolate(path.x) }, { translateY: pos.interpolate(path.y) }, { scaleX: face }] };
  const legA = { transform: [{ rotate: step.interpolate({ inputRange: [0, 1], outputRange: ['-20deg', '20deg'] }) }] };
  const legB = { transform: [{ rotate: step.interpolate({ inputRange: [0, 1], outputRange: ['20deg', '-20deg'] }) }] };
  const arm = { transform: [{ rotate: step.interpolate({ inputRange: [0, 1], outputRange: ['25deg', '-25deg'] }) }] };
  return (
    <Animated.View style={[styles.farmerBox, move]}>
      <FarmerFigure legA={legA} legB={legB} arm={arm} />
    </Animated.View>
  );
}

// A farmer standing by the fence, forking hay: the pitchfork dips and lifts.
function PitchforkFarmer({ x, still }) {
  const work = useSwing(2400, still, 500);
  const base = nearY(x + 7) - 3;
  const arm = { transform: [{ rotate: work.interpolate({ inputRange: [0, 1], outputRange: ['-10deg', '55deg'] }) }] };
  return (
    <View style={[styles.farmerBox, { left: x, bottom: base, transform: [] }]}>
      <FarmerFigure arm={arm}>
        <View style={styles.forkHandle} />
        <View style={styles.forkHead}>
          {[0, 1, 2].map((i) => (
            <View key={i} style={[styles.forkTine, { left: i * 3 }]} />
          ))}
        </View>
      </FarmerFigure>
    </View>
  );
}

const styles = StyleSheet.create({
  fill: { ...StyleSheet.absoluteFillObject, pointerEvents: 'none' },
  abs: { position: 'absolute' },
  hill: { position: 'absolute', width: 2 * R, height: 2 * R, borderRadius: R },

  cloud: { position: 'absolute', left: 0, opacity: 0.1 },
  puff: { position: 'absolute', borderRadius: 999, backgroundColor: colors.cloud },

  roof: {
    width: 0,
    height: 0,
    borderLeftColor: 'transparent',
    borderRightColor: 'transparent',
    borderBottomColor: colors.barnRoof,
  },
  barnBody: {
    width: 58,
    height: 34,
    backgroundColor: colors.barn,
    borderColor: colors.barnTrim,
    borderLeftWidth: 2,
    borderRightWidth: 2,
    alignItems: 'center',
    justifyContent: 'flex-end',
  },
  barnDoor: { width: 20, height: 22, borderWidth: 2, borderColor: colors.barnTrim, overflow: 'hidden' },
  barnCrossA: { position: 'absolute', left: -4, top: 8, width: 26, height: 2, backgroundColor: colors.barnTrim, transform: [{ rotate: '47deg' }] },
  barnCrossB: { position: 'absolute', left: -4, top: 8, width: 26, height: 2, backgroundColor: colors.barnTrim, transform: [{ rotate: '-47deg' }] },
  siloDome: { width: 18, height: 10, borderTopLeftRadius: 9, borderTopRightRadius: 9, backgroundColor: colors.barnRoof },
  siloBody: { width: 18, height: 50, backgroundColor: colors.silo },

  furrow: { position: 'absolute', height: 2, borderRadius: 1, backgroundColor: colors.furrow, opacity: 0.55 },

  // Tractor box: anchored at the bottom right, placed by translate; body centred at TBOX / 2.
  tractorBox: { position: 'absolute', right: 0, bottom: 0, width: TBOX, height: 40 },
  drawbar: { position: 'absolute', left: 22, bottom: 6, width: 12, height: 2, backgroundColor: colors.animalDark },
  harrow: { position: 'absolute', left: 6, bottom: 4, width: 17, height: 4, borderRadius: 1, backgroundColor: colors.animalDark },
  tine: { position: 'absolute', top: 3, width: 1.5, height: 4, backgroundColor: colors.animalDark },
  dust: { position: 'absolute', left: 0, bottom: 2, width: 12, height: 8, borderRadius: 6, backgroundColor: colors.dust },
  hood: { position: 'absolute', left: 48, bottom: 8, width: 26, height: 11, borderRadius: 3, backgroundColor: colors.tractor },
  cab: { position: 'absolute', left: 32, bottom: 12, width: 19, height: 21, borderRadius: 2, backgroundColor: colors.tractor },
  window: { position: 'absolute', left: 3, top: 3, width: 13, height: 9, borderRadius: 1, backgroundColor: colors.tractorWindow, overflow: 'hidden' },
  driverHead: { position: 'absolute', left: 4, top: 4, width: 5, height: 5, borderRadius: 3, backgroundColor: colors.farmerSkin },
  driverHat: { position: 'absolute', left: 3, top: 2, width: 7, height: 3, borderRadius: 1, backgroundColor: colors.farmerHat },
  cabRoof: { position: 'absolute', left: 30, bottom: 32, width: 23, height: 3, borderRadius: 1, backgroundColor: colors.animalDark },
  exhaust: { position: 'absolute', left: 66, bottom: 18, width: 3, height: 10, backgroundColor: colors.animalDark },
  smoke: { position: 'absolute', left: 63, bottom: 26, width: 8, height: 8, borderRadius: 4, backgroundColor: colors.dust },
  wheel: { position: 'absolute', backgroundColor: colors.animalDark, alignItems: 'center', justifyContent: 'center' },
  rearWheel: { left: 30, bottom: 0, width: 22, height: 22, borderRadius: 11 },
  frontWheel: { left: 63, bottom: 0, width: 13, height: 13, borderRadius: 7 },
  spokeH: { position: 'absolute', width: '70%', height: 2, backgroundColor: colors.silo, opacity: 0.6 },
  spokeV: { position: 'absolute', width: 2, height: '70%', backgroundColor: colors.silo, opacity: 0.6 },
  hub: { width: 7, height: 7, borderRadius: 4, backgroundColor: colors.tractor },
  hubSmall: { width: 4, height: 4, borderRadius: 2 },

  // Farmer box: 14 × 28, anchored at the bottom left and placed by translate (walking) or left/bottom.
  farmerBox: { position: 'absolute', left: 0, bottom: 0, width: 14, height: 28 },
  farmerLeg: { position: 'absolute', bottom: 0, width: 3, height: 9, borderRadius: 1, backgroundColor: colors.animalDark, transformOrigin: 'top' },
  farmerBody: { position: 'absolute', left: 3, bottom: 8, width: 9, height: 11, borderRadius: 3, backgroundColor: colors.farmerSuit },
  farmerHead: { position: 'absolute', left: 4, bottom: 19, width: 7, height: 7, borderRadius: 4, backgroundColor: colors.farmerSkin },
  hatCrown: { position: 'absolute', left: 4, bottom: 24, width: 7, height: 3, borderTopLeftRadius: 3, borderTopRightRadius: 3, backgroundColor: colors.farmerHat },
  hatBrim: { position: 'absolute', left: 1, bottom: 23, width: 13, height: 2, borderRadius: 1, backgroundColor: colors.farmerHat },
  farmerArm: { position: 'absolute', left: 8, bottom: 9, width: 2.5, height: 9, borderRadius: 1, backgroundColor: colors.farmerSuit, transformOrigin: 'top' },
  forkHandle: { position: 'absolute', left: 0.5, top: 4, width: 1.5, height: 18, backgroundColor: colors.fence },
  forkHead: { position: 'absolute', left: -2.5, top: 21, width: 8, height: 6 },
  forkTine: { position: 'absolute', top: 0, width: 1.2, height: 6, backgroundColor: colors.silo },

  post: { position: 'absolute', width: 3, height: 18, borderRadius: 1, backgroundColor: colors.fence },
  rail: { position: 'absolute', height: 2, backgroundColor: colors.fence, opacity: 0.85 },

  leg: { position: 'absolute', bottom: 0, width: 3, backgroundColor: colors.animalDark },
  cowBody: {
    position: 'absolute',
    left: 0,
    bottom: 7,
    width: 34,
    height: 16,
    borderRadius: 6,
    backgroundColor: colors.cow,
    overflow: 'hidden',
  },
  cowPatch: { position: 'absolute', left: 9, top: 2, width: 11, height: 8, borderRadius: 4, backgroundColor: colors.animalLight },
  cowHead: { position: 'absolute', left: 31, bottom: 12, width: 11, height: 10, borderRadius: 4, backgroundColor: colors.cow },
  sheepBody: { position: 'absolute', left: 0, bottom: 5, width: 25, height: 14, borderRadius: 8, backgroundColor: colors.animalLight },
  sheepHead: { position: 'absolute', left: 21, bottom: 9, width: 9, height: 8, borderRadius: 4, backgroundColor: colors.animalDark },
});
