// The animated farm landscape behind the app, drawn only with Views (no images, no packages):
// three hills that glide sideways at different speeds (parallax), a falu-red barn, a silo and a
// farmer walking between them on the far hill, a tractor harrowing a ploughed field on the right
// hill, a fence, grazing cows and sheep and a farmer with a pitchfork on the near hill, and
// clouds drifting across. Also: a windmill with turning sails, pecking hens and a weathervane on
// the silo on the far hill; swaying wheat and a scarecrow by the field; an apple tree that drops
// an apple now and then, bees round a hive, a cat walking along the fence, a sheepdog running
// round the herd and fireflies over the meadow. Behind the hills lies a whole little world: a town
// (lit windows, a church, a smoking factory chimney, a radio mast), wind turbines and a train
// running between town and farm; swallows, a plane and a hot-air balloon cross the sky.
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
  const town = useSwing(44000, still, 800);
  const townLeft = Math.max(width * 0.4, 150);

  return (
    <View style={styles.fill} pointerEvents="none">
      <Cloud width={width} top={70} scale={1} ms={90000} startAt={0.15} still={still} />
      <Cloud width={width} top={190} scale={0.7} ms={120000} startAt={0.6} still={still} />
      <Cloud width={width} top={300} scale={0.85} ms={105000} startAt={0.85} still={still} />
      <Plane width={width} still={still} />
      <Balloon width={width} still={still} />
      <Swallow width={width} top={150} ms={16000} startAt={0.1} still={still} />
      <Swallow width={width} top={175} ms={17500} startAt={0.16} still={still} />
      <Swallow width={width} top={260} ms={21000} startAt={0.6} still={still} />

      <Animated.View style={[styles.fill, sway(town, 8)]}>
        <Town left={townLeft} still={still} />
        <Turbine x={townLeft + 470} h={150} ms={7000} still={still} />
        <Turbine x={townLeft + 530} h={175} ms={8200} still={still} />
        <Turbine x={townLeft + 600} h={140} ms={6400} still={still} />
        <Train width={width} still={still} />
      </Animated.View>

      <Animated.View style={[styles.fill, sway(far, 14)]}>
        <View style={[styles.hill, FAR, { backgroundColor: colors.hillFar }]} />
        <Windmill x={70} still={still} />
        <Barn x={190} />
        <Silo x={268} />
        <Weathervane x={268} still={still} />
        <Hen x={150} ms={9000} still={still} delay={0} />
        <Hen x={168} ms={11000} still={still} delay={1400} flip />
        <Hen x={292} ms={10000} still={still} delay={700} />
        <Farmer from={120} to={330} hillY={farY} still={still} />
      </Animated.View>

      <Animated.View style={[styles.fill, sway(mid, 24)]}>
        <View style={[styles.hill, MID, { backgroundColor: colors.hillMid }]} />
        <Field from={20} to={258} />
        <Wheat from={284} to={332} still={still} />
        <Scarecrow d={269} still={still} />
        <Tractor from={250} to={40} still={still} />
      </Animated.View>

      <Animated.View style={[styles.fill, sway(near, 36)]}>
        <View style={[styles.hill, NEAR, { backgroundColor: colors.hillNear }]} />
        <AppleTree x={30} still={still} />
        <Beehive x={92} still={still} />
        <Fence from={120} to={330} />
        <FenceCat from={140} to={300} still={still} />
        <PitchforkFarmer x={336} still={still} />
        <Animal kind="ko" x={360} ms={26000} still={still} delay={0} />
        <Animal kind="far" x={430} ms={19000} still={still} delay={2500} />
        <Animal kind="far" x={470} ms={23000} still={still} delay={6000} flip />
        <Animal kind="ko" x={520} ms={31000} still={still} delay={4000} flip />
        <Animal kind="far" x={585} ms={21000} still={still} delay={1200} />
        <Sheepdog from={400} to={640} still={still} />
        {FIREFLIES.map((f, i) => (
          <Firefly key={f.x} x={f.x} up={f.up} still={still} delay={i * 700} />
        ))}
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

// A white windmill on the far hill whose four sails turn slowly.
const ROTOR = 76;
function Windmill({ x, still }) {
  const turn = useCycle(14000, still);
  const base = farY(x) - 4;
  const spin = { transform: [{ rotate: turn.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] }) }] };
  return (
    <View style={[styles.abs, { left: x - ROTOR / 2, bottom: base, width: ROTOR, height: 96 }]}>
      <View style={styles.millTower} />
      <View style={styles.millDoor} />
      <View style={styles.millCap} />
      <Animated.View style={[styles.rotor, spin]}>
        <View style={styles.armH} />
        <View style={styles.armV} />
        <View style={[styles.sailPanel, { left: 44, top: 30, width: 30, height: 8 }]} />
        <View style={[styles.sailPanel, { left: 2, top: 38, width: 30, height: 8 }]} />
        <View style={[styles.sailPanel, { left: 38, top: 2, width: 8, height: 30 }]} />
        <View style={[styles.sailPanel, { left: 30, top: 44, width: 8, height: 30 }]} />
        <View style={styles.millHub} />
      </Animated.View>
    </View>
  );
}

// A weathervane with a little rooster on the silo's dome; it turns slowly from side to side.
function Weathervane({ x, still }) {
  const wind = useSwing(7000, still, 1000);
  const top = farY(x + 9) - 4 + 60; // silo body 50 + dome 10
  const turn = { transform: [{ scaleX: wind.interpolate({ inputRange: [0, 0.5, 1], outputRange: [1, 0.2, -1] }) }] };
  return (
    <View style={[styles.abs, { left: x + 9 - 8, bottom: top, width: 16, height: 18 }]}>
      <View style={styles.vanePole} />
      <Animated.View style={[styles.vaneTurn, turn]}>
        <View style={styles.vaneArrow} />
        <View style={styles.vaneTip} />
        <View style={styles.vaneBird} />
        <View style={styles.vaneBirdTail} />
      </Animated.View>
    </View>
  );
}

// A hen that potters a few steps back and forth and pecks at the ground.
function Hen({ x, ms, still, delay, flip = false }) {
  const walk = useSwing(ms, still, delay);
  const peck = useSwing(900, still, delay + 300);
  const base = farY(x + 6) - 3;
  const move = {
    transform: [{ translateX: walk.interpolate({ inputRange: [0, 1], outputRange: [-7, 7] }) }, { scaleX: flip ? -1 : 1 }],
  };
  const head = { transform: [{ translateY: peck.interpolate({ inputRange: [0, 0.6, 1], outputRange: [0, 0, 4] }) }] };
  return (
    <Animated.View style={[styles.abs, { left: x, bottom: base, width: 14, height: 13 }, move]}>
      <View style={[styles.henLeg, { left: 4 }]} />
      <View style={[styles.henLeg, { left: 7 }]} />
      <View style={styles.henBody} />
      <View style={styles.henTail} />
      <Animated.View style={[styles.henHead, head]}>
        <View style={styles.henComb} />
        <View style={styles.henBeak} />
      </Animated.View>
    </Animated.View>
  );
}

// Swallows flying right to left across the sky, flapping and dipping as they go.
function Swallow({ width, top, ms, startAt, still }) {
  const v = useDrift(ms, still, startAt);
  const flap = useSwing(360, still);
  const bob = useSwing(2600, still);
  const fly = {
    top,
    transform: [
      { translateX: v.interpolate({ inputRange: [0, 1], outputRange: [width + 40, -60] }) },
      { translateY: bob.interpolate({ inputRange: [0, 1], outputRange: [-10, 10] }) },
    ],
  };
  const left = { transform: [{ rotate: flap.interpolate({ inputRange: [0, 1], outputRange: ['30deg', '-15deg'] }) }] };
  const right = { transform: [{ rotate: flap.interpolate({ inputRange: [0, 1], outputRange: ['-30deg', '15deg'] }) }] };
  return (
    <Animated.View style={[styles.swallow, fly]}>
      <Animated.View style={[styles.wing, styles.wingLeft, left]} />
      <Animated.View style={[styles.wing, styles.wingRight, right]} />
      <View style={styles.birdBody} />
    </Animated.View>
  );
}

// A small plane crossing the sky high up, right to left, with a blinking light.
function Plane({ width, still }) {
  const v = useDrift(70000, still, 0.35);
  const blink = useSwing(1000, still);
  const fly = {
    transform: [
      { translateX: v.interpolate({ inputRange: [0, 1], outputRange: [width + 60, -80] }) },
      { translateY: v.interpolate({ inputRange: [0, 1], outputRange: [0, 30] }) },
      { rotate: '-2deg' },
    ],
  };
  return (
    <Animated.View style={[styles.plane, fly]}>
      <View style={styles.planeTrail} />
      <View style={styles.planeBody} />
      <View style={styles.planeFin} />
      <View style={styles.planeWing} />
      <Animated.View style={[styles.planeLight, { opacity: blink.interpolate({ inputRange: [0, 0.5, 1], outputRange: [0, 0, 1] }) }]} />
    </Animated.View>
  );
}

// A striped hot-air balloon drifting slowly left to right, rising and sinking a little.
function Balloon({ width, still }) {
  const v = useDrift(160000, still, 0.55);
  const bob = useSwing(9000, still);
  const fly = {
    transform: [
      { translateX: v.interpolate({ inputRange: [0, 1], outputRange: [-60, width + 60] }) },
      { translateY: bob.interpolate({ inputRange: [0, 1], outputRange: [-14, 14] }) },
    ],
  };
  return (
    <Animated.View style={[styles.balloon, fly]}>
      <View style={styles.envelope}>
        {[0, 1, 2].map((i) => (
          <View key={i} style={[styles.envelopeStripe, { left: 5 + i * 10 }]} />
        ))}
      </View>
      <View style={[styles.balloonRope, { left: 9 }]} />
      <View style={[styles.balloonRope, { left: 22 }]} />
      <View style={styles.basket} />
    </Animated.View>
  );
}

// The town on the horizon, behind every hill: blocks of flats, a church, a factory chimney and a
// radio mast. Positions are relative to the town's left edge; heights are from the screen bottom.
const BLOCKS = [
  { x: 0, w: 34, h: 120 },
  { x: 30, w: 26, h: 170 },
  { x: 52, w: 40, h: 140 },
  { x: 88, w: 22, h: 205 },
  { x: 106, w: 44, h: 112 },
  { x: 206, w: 36, h: 155 },
  { x: 238, w: 28, h: 190 },
  { x: 262, w: 46, h: 126 },
  { x: 330, w: 38, h: 146 },
  { x: 364, w: 30, h: 102 },
];
// Lit windows: a fixed scatter over the blocks, split into three groups that switch on and off.
const WINDOWS = BLOCKS.flatMap((b, i) => {
  const out = [];
  for (let col = 0; 5 + col * 8 + 3 <= b.w - 3; col += 1) {
    for (let row = 0; 10 + row * 12 < b.h - 20; row += 1) {
      if ((i * 7 + col * 3 + row * 5) % 4 === 0) {
        out.push({ key: `${i}-${col}-${row}`, left: b.x + 5 + col * 8, bottom: b.h - 12 - row * 12, group: (i + col + row) % 3 });
      }
    }
  }
  return out;
});
function Town({ left, still }) {
  const g0 = useSwing(9000, still);
  const g1 = useSwing(13000, still, 2500);
  const g2 = useSwing(11000, still, 5000);
  const blink = useSwing(1400, still);
  const puffA = useCycle(3600, still);
  const puffB = useCycle(3600, still, 1800);
  const onOff = (v) => ({ opacity: v.interpolate({ inputRange: [0, 0.45, 0.55, 1], outputRange: [0.9, 0.9, 0.12, 0.12] }) });
  const groups = [onOff(g0), onOff(g1), onOff(g2)];
  const smoke = (v) => ({
    opacity: v.interpolate({ inputRange: [0, 0.15, 1], outputRange: [0, 0.35, 0] }),
    transform: [
      { translateY: v.interpolate({ inputRange: [0, 1], outputRange: [0, -34] }) },
      { translateX: v.interpolate({ inputRange: [0, 1], outputRange: [0, 18] }) },
      { scale: v.interpolate({ inputRange: [0, 1], outputRange: [0.6, 2.2] }) },
    ],
  });
  return (
    <View style={[styles.abs, { left, bottom: 0, width: 420, height: 280 }]}>
      {BLOCKS.map((b) => (
        <View key={b.x} style={[styles.block, { left: b.x, width: b.w, height: b.h }]} />
      ))}
      {/* Church: nave, tower and spire */}
      <View style={[styles.block, { left: 156, width: 34, height: 84 }]} />
      <View style={[styles.block, { left: 182, width: 14, height: 132 }]} />
      <View style={[styles.spire, { left: 182 }]} />
      {/* Factory chimney with smoke */}
      <View style={[styles.block, { left: 316, width: 9, height: 178 }]} />
      <Animated.View style={[styles.townSmoke, { left: 315, bottom: 176 }, smoke(puffA)]} />
      <Animated.View style={[styles.townSmoke, { left: 315, bottom: 176 }, smoke(puffB)]} />
      {/* Radio mast with a blinking light */}
      <View style={[styles.block, { left: 402, width: 2, height: 236 }]} />
      <Animated.View style={[styles.beacon, { left: 400.5, bottom: 234 }, { opacity: blink.interpolate({ inputRange: [0, 0.5, 1], outputRange: [0.1, 0.1, 1] }) }]} />
      {WINDOWS.map((w) => (
        <Animated.View key={w.key} style={[styles.townWindow, { left: w.left, bottom: w.bottom }, groups[w.group]]} />
      ))}
      <View style={[styles.townWindow, styles.churchClock]} />
    </View>
  );
}

// A wind turbine on the horizon: a slim tower and three blades turning about the hub.
const BLADE = 34;
function Turbine({ x, h, ms, still }) {
  const v = useCycle(ms, still);
  const spin = { transform: [{ rotate: v.interpolate({ inputRange: [0, 1], outputRange: ['0deg', '360deg'] }) }] };
  return (
    <View style={[styles.abs, { left: x - BLADE, bottom: 0, width: 2 * BLADE, height: h + BLADE }]}>
      <View style={[styles.turbineTower, { height: h }]} />
      <Animated.View style={[styles.turbineRotor, { bottom: h - BLADE }, spin]}>
        {[0, 120, 240].map((a) => (
          <View key={a} style={[styles.blade, { transform: [{ rotate: `${a}deg` }] }]} />
        ))}
        <View style={styles.turbineHub} />
      </Animated.View>
    </View>
  );
}

// A red local train with lit windows running right to left along the horizon. It is drawn behind
// the hills, so it shows in the gaps between them.
const TRAIN_Y = 66;
function Train({ width, still }) {
  const v = useDrift(32000, still, 0.3);
  const move = { transform: [{ translateX: v.interpolate({ inputRange: [0, 1], outputRange: [width + 40, -220] }) }] };
  return (
    <>
      <View style={[styles.track, { width }]} />
      <Animated.View style={[styles.train, move]}>
        <View style={[styles.carriage, styles.loco]}>
          <View style={styles.cabWindow} />
        </View>
        {[0, 1, 2].map((i) => (
          <View key={i} style={[styles.carriage, { left: 40 + i * 50 }]}>
            {[0, 1, 2, 3].map((j) => (
              <View key={j} style={[styles.trainWindow, { left: 5 + j * 10 }]} />
            ))}
          </View>
        ))}
      </Animated.View>
    </>
  );
}

// A strip of wheat beside the field on the right hill, swaying in the wind.
// `from`/`to` are distances from the right edge.
function Wheat({ from, to, still }) {
  const wind = useSwing(3400, still);
  const stalks = useMemo(() => {
    const out = [];
    for (let d = from; d <= to; d += 6) out.push({ d, y: midY(d) - 4, h: 14 + ((d * 7) % 5) });
    return out;
  }, [from, to]);
  const bend = { transform: [{ rotate: wind.interpolate({ inputRange: [0, 1], outputRange: ['-7deg', '7deg'] }) }] };
  return stalks.map((st) => (
    <Animated.View key={st.d} style={[styles.stalk, { right: st.d, bottom: st.y, height: st.h + 6 }, bend]}>
      <View style={styles.ear} />
      <View style={[styles.stem, { height: st.h }]} />
    </Animated.View>
  ));
}

// A scarecrow on a pole between the field and the wheat; its arms rock in the wind.
function Scarecrow({ d, still }) {
  const wind = useSwing(2800, still, 400);
  const base = midY(d) - 4;
  const rock = { transform: [{ rotate: wind.interpolate({ inputRange: [0, 1], outputRange: ['-6deg', '6deg'] }) }] };
  return (
    <View style={[styles.abs, { right: d - 13, bottom: base, width: 26, height: 44 }]}>
      <View style={styles.scarePole} />
      <Animated.View style={[styles.scareTop, rock]}>
        <View style={styles.scareArms} />
        <View style={styles.scareShirt} />
        <View style={styles.scareHead} />
        <View style={styles.scareHatBrim} />
        <View style={styles.scareHatCrown} />
      </Animated.View>
    </View>
  );
}

// An apple tree on the near hill: the crown sways gently and now and then an apple falls.
function AppleTree({ x, still }) {
  const wind = useSwing(5000, still);
  const drop = useCycle(9000, still, 2000);
  const base = nearY(x + 25) - 4;
  const sway = { transform: [{ rotate: wind.interpolate({ inputRange: [0, 1], outputRange: ['-2deg', '2deg'] }) }] };
  const fall = {
    opacity: drop.interpolate({ inputRange: [0, 0.1, 0.9, 1], outputRange: [0, 1, 1, 0] }),
    transform: [{ translateY: drop.interpolate({ inputRange: [0, 0.6, 0.68, 1], outputRange: [0, 0, 30, 30] }) }],
  };
  return (
    <View style={[styles.abs, { left: x, bottom: base, width: 52, height: 72 }]}>
      <View style={styles.trunk} />
      <Animated.View style={[styles.crown, sway]}>
        <View style={[styles.leafBall, { left: 2, bottom: 0, width: 28, height: 26 }]} />
        <View style={[styles.leafBall, { left: 20, bottom: 2, width: 30, height: 28 }]} />
        <View style={[styles.leafBall, { left: 9, bottom: 16, width: 32, height: 28 }]} />
        {[[10, 10], [30, 18], [20, 30], [38, 8]].map(([l, b]) => (
          <View key={`${l}-${b}`} style={[styles.appleDot, { left: l, bottom: b }]} />
        ))}
      </Animated.View>
      <Animated.View style={[styles.appleDot, { left: 34, bottom: 32 }, fall]} />
    </View>
  );
}

// A straw bee skep by the apple tree, with bees looping round it.
const BEE_LOOPS = [
  { ms: 3200, rx: 16, ry: 9, cy: 20, delay: 0 },
  { ms: 4100, rx: 22, ry: 12, cy: 26, delay: 600 },
  { ms: 2700, rx: 11, ry: 7, cy: 30, delay: 1300 },
];
function Beehive({ x, still }) {
  const base = nearY(x + 9) - 4;
  return (
    <View style={[styles.abs, { left: x, bottom: base, width: 18, height: 20 }]}>
      <View style={styles.hiveStand} />
      <View style={[styles.hiveRing, { bottom: 3, left: 0, width: 18, height: 6 }]} />
      <View style={[styles.hiveRing, { bottom: 8, left: 1.5, width: 15, height: 6 }]} />
      <View style={[styles.hiveRing, { bottom: 13, left: 4, width: 10, height: 6 }]} />
      <View style={styles.hiveDoor} />
      {BEE_LOOPS.map((b) => (
        <Bee key={b.ms} {...b} still={still} />
      ))}
    </View>
  );
}

// One bee flying an uneven figure of eight round the hive.
function Bee({ ms, rx, ry, cy, delay, still }) {
  const v = useCycle(ms, still, delay);
  const path = useMemo(
    () => ({
      x: samples(16, (t) => 7 + rx * Math.sin(t * 2 * Math.PI)),
      y: samples(16, (t) => -(cy + ry * Math.sin(t * 4 * Math.PI))),
    }),
    [rx, ry, cy],
  );
  return <Animated.View style={[styles.bee, { transform: [{ translateX: v.interpolate(path.x) }, { translateY: v.interpolate(path.y) }] }]} />;
}

// A cat walking along the tops of the fence posts, following the slope; it sits and swishes its tail at each end.
function FenceCat({ from, to, still }) {
  const { pos, face } = usePatrol(15000, still, 3500, 4000);
  const step = useSwing(500, still);
  const swish = useSwing(1600, still);
  const path = useMemo(() => {
    const at = (t) => from + (to - from) * t;
    const cx = NEAR.left + R;
    return {
      x: samples(12, (t) => at(t) - 9),
      y: samples(12, (t) => -(nearY(at(t)) - 3 + 18)),
      r: samples(12, (t) => `${tilt(at(t), cx)}deg`),
    };
  }, [from, to]);
  const move = {
    transform: [{ translateX: pos.interpolate(path.x) }, { translateY: pos.interpolate(path.y) }, { rotate: pos.interpolate(path.r) }, { scaleX: face }],
  };
  const legA = { transform: [{ rotate: step.interpolate({ inputRange: [0, 1], outputRange: ['-20deg', '20deg'] }) }] };
  const legB = { transform: [{ rotate: step.interpolate({ inputRange: [0, 1], outputRange: ['20deg', '-20deg'] }) }] };
  const tail = { transform: [{ rotate: swish.interpolate({ inputRange: [0, 1], outputRange: ['20deg', '60deg'] }) }] };
  return (
    <Animated.View style={[styles.catBox, move]}>
      <Animated.View style={[styles.catTail, tail]} />
      <Animated.View style={[styles.catLeg, { left: 3 }, legA]} />
      <Animated.View style={[styles.catLeg, { left: 11 }, legB]} />
      <View style={styles.catBody} />
      <View style={styles.catHead} />
      <View style={[styles.catEar, { left: 13 }]} />
      <View style={[styles.catEar, { left: 16.5 }]} />
    </Animated.View>
  );
}

// A sheepdog running back and forth round the herd on the near hill, following the slope.
function Sheepdog({ from, to, still }) {
  const { pos, face } = usePatrol(6500, still, 1400, 1500);
  const step = useSwing(260, still);
  const wag = useSwing(400, still);
  const path = useMemo(() => {
    const at = (t) => from + (to - from) * t;
    const cx = NEAR.left + R;
    return {
      x: samples(12, (t) => at(t) - 12),
      y: samples(12, (t) => -(nearY(at(t)) - 3)),
      r: samples(12, (t) => `${tilt(at(t), cx)}deg`),
    };
  }, [from, to]);
  const move = {
    transform: [{ translateX: pos.interpolate(path.x) }, { translateY: pos.interpolate(path.y) }, { rotate: pos.interpolate(path.r) }, { scaleX: face }],
  };
  const legA = { transform: [{ rotate: step.interpolate({ inputRange: [0, 1], outputRange: ['-25deg', '25deg'] }) }] };
  const legB = { transform: [{ rotate: step.interpolate({ inputRange: [0, 1], outputRange: ['25deg', '-25deg'] }) }] };
  const tail = { transform: [{ rotate: wag.interpolate({ inputRange: [0, 1], outputRange: ['-50deg', '-10deg'] }) }] };
  return (
    <Animated.View style={[styles.dogBox, move]}>
      <Animated.View style={[styles.dogTail, tail]} />
      <Animated.View style={[styles.dogLeg, { left: 4 }, legA]} />
      <Animated.View style={[styles.dogLeg, { left: 7 }, legB]} />
      <Animated.View style={[styles.dogLeg, { left: 14 }, legB]} />
      <Animated.View style={[styles.dogLeg, { left: 17 }, legA]} />
      <View style={styles.dogBody} />
      <View style={styles.dogChest} />
      <View style={styles.dogHead} />
      <View style={styles.dogEar} />
    </Animated.View>
  );
}

// Fireflies over the near hill: each glows up and fades while drifting a little.
// `up` is the height above the hill top.
const FIREFLIES = [
  { x: 70, up: 70 },
  { x: 200, up: 48 },
  { x: 350, up: 64 },
  { x: 480, up: 42 },
  { x: 660, up: 58 },
  { x: 820, up: 46 },
  { x: 990, up: 60 },
  { x: 1160, up: 40 },
];
function Firefly({ x, up, still, delay }) {
  const glow = useSwing(2600 + (x % 7) * 220, still, delay);
  const drift = useSwing(5200 + (x % 5) * 400, still, delay / 2);
  const y = nearY(x);
  if (y === null) return null;
  const style = {
    left: x,
    bottom: y + up,
    opacity: still ? 0.6 : glow.interpolate({ inputRange: [0, 0.6, 1], outputRange: [0, 0.15, 0.95] }),
    transform: [
      { translateX: drift.interpolate({ inputRange: [0, 1], outputRange: [-10, 10] }) },
      { translateY: drift.interpolate({ inputRange: [0, 0.5, 1], outputRange: [0, -8, 0] }) },
    ],
  };
  return (
    <Animated.View style={[styles.firefly, style]}>
      <View style={styles.fireflyCore} />
    </Animated.View>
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

  // Windmill: the tower is a trapezoid (border trick), the rotor turns about its centre on the cap.
  millTower: {
    position: 'absolute',
    left: ROTOR / 2 - 11,
    bottom: 0,
    width: 12,
    height: 0,
    borderLeftWidth: 5,
    borderRightWidth: 5,
    borderBottomWidth: 56,
    borderLeftColor: 'transparent',
    borderRightColor: 'transparent',
    borderBottomColor: colors.mill,
  },
  millDoor: { position: 'absolute', left: ROTOR / 2 - 3, bottom: 0, width: 6, height: 10, borderTopLeftRadius: 3, borderTopRightRadius: 3, backgroundColor: colors.barnRoof },
  millCap: { position: 'absolute', left: ROTOR / 2 - 8, bottom: 54, width: 16, height: 8, borderTopLeftRadius: 8, borderTopRightRadius: 8, backgroundColor: colors.barnRoof },
  rotor: { position: 'absolute', left: 0, bottom: 58 - ROTOR / 2, width: ROTOR, height: ROTOR },
  armH: { position: 'absolute', left: 0, top: ROTOR / 2 - 1, width: ROTOR, height: 2, backgroundColor: colors.barnRoof },
  armV: { position: 'absolute', left: ROTOR / 2 - 1, top: 0, width: 2, height: ROTOR, backgroundColor: colors.barnRoof },
  sailPanel: { position: 'absolute', backgroundColor: colors.sail, opacity: 0.85, borderWidth: 1, borderColor: colors.barnRoof },
  millHub: { position: 'absolute', left: ROTOR / 2 - 4, top: ROTOR / 2 - 4, width: 8, height: 8, borderRadius: 4, backgroundColor: colors.barnRoof },

  vanePole: { position: 'absolute', left: 7.5, bottom: 0, width: 1, height: 12, backgroundColor: colors.barnRoof },
  vaneTurn: { position: 'absolute', left: 0, bottom: 8, width: 16, height: 10 },
  vaneArrow: { position: 'absolute', left: 1, bottom: 2, width: 14, height: 1, backgroundColor: colors.barnRoof },
  vaneTip: { position: 'absolute', left: 13, bottom: 1, width: 3, height: 3, borderRadius: 1, backgroundColor: colors.barnRoof },
  vaneBird: { position: 'absolute', left: 5, bottom: 3, width: 6, height: 5, borderTopLeftRadius: 3, borderTopRightRadius: 2, backgroundColor: colors.barnRoof },
  vaneBirdTail: { position: 'absolute', left: 2, bottom: 4, width: 3, height: 5, borderTopLeftRadius: 3, backgroundColor: colors.barnRoof },

  henLeg: { position: 'absolute', bottom: 0, width: 1.5, height: 4, backgroundColor: colors.henBeak },
  henBody: { position: 'absolute', left: 1, bottom: 3, width: 10, height: 7, borderRadius: 4, backgroundColor: colors.animalLight },
  henTail: { position: 'absolute', left: 0, bottom: 7, width: 4, height: 5, borderTopLeftRadius: 3, backgroundColor: colors.animalLight },
  henHead: { position: 'absolute', left: 8, bottom: 7, width: 5, height: 5, borderRadius: 3, backgroundColor: colors.animalLight },
  henComb: { position: 'absolute', left: 1, top: -2, width: 3, height: 2, borderRadius: 1, backgroundColor: colors.henComb },
  henBeak: { position: 'absolute', left: 4.5, top: 2, width: 2.5, height: 1.5, backgroundColor: colors.henBeak },

  swallow: { position: 'absolute', left: 0, width: 20, height: 10, opacity: 0.85 },
  wing: { position: 'absolute', top: 4, width: 9, height: 1.8, borderRadius: 1, backgroundColor: colors.bird },
  wingLeft: { left: 1, transformOrigin: 'right' },
  wingRight: { left: 10, transformOrigin: 'left' },
  birdBody: { position: 'absolute', left: 8, top: 3, width: 4, height: 4, borderRadius: 2, backgroundColor: colors.bird },

  // Plane box: 120 × 14, the plane at its left, a fading trail behind it.
  plane: { position: 'absolute', left: 0, top: 120, width: 120, height: 14, opacity: 0.8 },
  planeTrail: { position: 'absolute', left: 34, top: 5, width: 86, height: 1.5, backgroundColor: colors.dust, opacity: 0.25 },
  planeBody: { position: 'absolute', left: 0, top: 4, width: 34, height: 5, borderRadius: 2, borderTopLeftRadius: 3, borderBottomLeftRadius: 3, backgroundColor: colors.plane },
  planeFin: { position: 'absolute', left: 28, top: 0, width: 6, height: 6, borderTopRightRadius: 2, backgroundColor: colors.plane },
  planeWing: { position: 'absolute', left: 12, top: 6, width: 10, height: 3, borderRadius: 1, backgroundColor: colors.plane, transform: [{ skewX: '-30deg' }] },
  planeLight: { position: 'absolute', left: 16, top: 9, width: 3, height: 3, borderRadius: 2, backgroundColor: colors.beacon },

  balloon: { position: 'absolute', left: 0, top: 210, width: 32, height: 50, opacity: 0.85 },
  envelope: { position: 'absolute', left: 0, top: 0, width: 32, height: 36, borderRadius: 16, borderBottomLeftRadius: 10, borderBottomRightRadius: 10, backgroundColor: colors.balloonA, overflow: 'hidden' },
  envelopeStripe: { position: 'absolute', top: 0, width: 5, height: 36, backgroundColor: colors.balloonB },
  balloonRope: { position: 'absolute', top: 35, width: 1, height: 8, backgroundColor: colors.fence },
  basket: { position: 'absolute', left: 9, top: 42, width: 14, height: 8, borderRadius: 1, backgroundColor: colors.fence },

  block: { position: 'absolute', bottom: 0, backgroundColor: colors.city },
  spire: {
    position: 'absolute',
    bottom: 132,
    width: 0,
    height: 0,
    borderLeftWidth: 7,
    borderRightWidth: 7,
    borderBottomWidth: 40,
    borderLeftColor: 'transparent',
    borderRightColor: 'transparent',
    borderBottomColor: colors.city,
  },
  townWindow: { position: 'absolute', width: 3, height: 4, backgroundColor: colors.cityWindow },
  churchClock: { left: 186, bottom: 112, width: 6, height: 6, borderRadius: 3, opacity: 0.7 },
  townSmoke: { position: 'absolute', width: 12, height: 10, borderRadius: 6, backgroundColor: colors.dust },
  beacon: { position: 'absolute', width: 5, height: 5, borderRadius: 3, backgroundColor: colors.beacon },

  turbineTower: { position: 'absolute', left: BLADE - 1.5, bottom: 0, width: 3, backgroundColor: colors.turbine, opacity: 0.55 },
  turbineRotor: { position: 'absolute', left: 0, width: 2 * BLADE, height: 2 * BLADE, opacity: 0.6 },
  blade: { position: 'absolute', left: BLADE, top: BLADE - 1, width: BLADE, height: 2, borderRadius: 1, backgroundColor: colors.turbine, transformOrigin: 'left' },
  turbineHub: { position: 'absolute', left: BLADE - 2.5, top: BLADE - 2.5, width: 5, height: 5, borderRadius: 3, backgroundColor: colors.turbine },

  track: { position: 'absolute', left: 0, bottom: TRAIN_Y - 2, height: 2, backgroundColor: colors.rail },
  train: { position: 'absolute', left: 0, bottom: TRAIN_Y, width: 190, height: 16 },
  carriage: { position: 'absolute', bottom: 0, width: 46, height: 14, borderRadius: 3, backgroundColor: colors.train },
  loco: { left: 0, width: 36, borderTopLeftRadius: 8 },
  cabWindow: { position: 'absolute', left: 5, top: 3, width: 8, height: 5, borderRadius: 1, backgroundColor: colors.cityWindow, opacity: 0.85 },
  trainWindow: { position: 'absolute', top: 3, width: 6, height: 5, borderRadius: 1, backgroundColor: colors.cityWindow, opacity: 0.85 },

  stalk: { position: 'absolute', width: 4, alignItems: 'center', transformOrigin: 'bottom' },
  ear: { width: 3.5, height: 7, borderRadius: 2, backgroundColor: colors.wheatEar },
  stem: { width: 1.2, backgroundColor: colors.wheatStem },

  scarePole: { position: 'absolute', left: 12, bottom: 0, width: 2.5, height: 34, backgroundColor: colors.fence },
  scareTop: { position: 'absolute', left: 0, bottom: 14, width: 26, height: 30, transformOrigin: 'bottom' },
  scareArms: { position: 'absolute', left: 0, bottom: 15, width: 26, height: 3, borderRadius: 1, backgroundColor: colors.scarecrowShirt },
  scareShirt: { position: 'absolute', left: 8, bottom: 4, width: 10, height: 14, borderRadius: 2, backgroundColor: colors.scarecrowShirt },
  scareHead: { position: 'absolute', left: 9, bottom: 17, width: 8, height: 8, borderRadius: 4, backgroundColor: colors.farmerSkin },
  scareHatBrim: { position: 'absolute', left: 5, bottom: 23, width: 16, height: 2, borderRadius: 1, backgroundColor: colors.farmerHat },
  scareHatCrown: { position: 'absolute', left: 9, bottom: 24, width: 8, height: 5, borderTopLeftRadius: 3, borderTopRightRadius: 3, backgroundColor: colors.farmerHat },

  trunk: { position: 'absolute', left: 22, bottom: 0, width: 7, height: 30, borderRadius: 2, backgroundColor: colors.fence },
  crown: { position: 'absolute', left: 0, bottom: 24, width: 52, height: 46, transformOrigin: 'bottom' },
  leafBall: { position: 'absolute', borderRadius: 999, backgroundColor: colors.leaves },
  appleDot: { position: 'absolute', width: 5, height: 5, borderRadius: 3, backgroundColor: colors.apple },

  hiveStand: { position: 'absolute', left: 1, bottom: 0, width: 16, height: 3, backgroundColor: colors.fence },
  hiveRing: { position: 'absolute', borderRadius: 4, backgroundColor: colors.hive, borderBottomWidth: 1, borderBottomColor: colors.wheatStem },
  hiveDoor: { position: 'absolute', left: 7, bottom: 3, width: 4, height: 3, borderTopLeftRadius: 2, borderTopRightRadius: 2, backgroundColor: colors.animalDark },
  bee: { position: 'absolute', left: 0, bottom: 0, width: 3, height: 2.5, borderRadius: 2, backgroundColor: colors.bee },

  // Cat box: 20 × 12, anchored at the bottom left and placed by translate.
  catBox: { position: 'absolute', left: 0, bottom: 0, width: 20, height: 12 },
  catLeg: { position: 'absolute', bottom: 0, width: 2, height: 4, backgroundColor: colors.cat, transformOrigin: 'top' },
  catBody: { position: 'absolute', left: 2, bottom: 3, width: 13, height: 5, borderRadius: 3, backgroundColor: colors.cat },
  catHead: { position: 'absolute', left: 13, bottom: 5, width: 6, height: 5, borderRadius: 3, backgroundColor: colors.cat },
  catEar: { position: 'absolute', bottom: 9, width: 2, height: 2.5, borderTopLeftRadius: 1, borderTopRightRadius: 1, backgroundColor: colors.cat },
  catTail: { position: 'absolute', left: -4, bottom: 6, width: 8, height: 1.8, borderRadius: 1, backgroundColor: colors.cat, transformOrigin: 'right' },

  // Sheepdog box: 24 × 14, anchored at the bottom left and placed by translate.
  dogBox: { position: 'absolute', left: 0, bottom: 0, width: 24, height: 14 },
  dogLeg: { position: 'absolute', bottom: 0, width: 2, height: 5, backgroundColor: colors.animalDark, transformOrigin: 'top' },
  dogBody: { position: 'absolute', left: 3, bottom: 4, width: 16, height: 6, borderRadius: 3, backgroundColor: colors.animalDark },
  dogChest: { position: 'absolute', left: 15, bottom: 4, width: 4, height: 5, borderRadius: 2, backgroundColor: colors.animalLight },
  dogHead: { position: 'absolute', left: 17, bottom: 7, width: 7, height: 6, borderRadius: 3, backgroundColor: colors.animalDark },
  dogEar: { position: 'absolute', left: 18, bottom: 11, width: 3, height: 3, borderTopLeftRadius: 2, backgroundColor: colors.animalDark },
  dogTail: { position: 'absolute', left: 0, bottom: 8, width: 6, height: 2, borderRadius: 1, backgroundColor: colors.animalDark, transformOrigin: 'right' },

  firefly: { position: 'absolute', width: 9, height: 9, borderRadius: 5, backgroundColor: 'rgba(251, 239, 116, 0.25)', alignItems: 'center', justifyContent: 'center' }, // --jv-ljus-gul
  fireflyCore: { width: 3, height: 3, borderRadius: 2, backgroundColor: colors.firefly },
});
