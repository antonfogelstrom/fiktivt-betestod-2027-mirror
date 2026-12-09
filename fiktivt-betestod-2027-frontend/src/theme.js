// The "night pasture" design, coloured with Jordbruksverket's design-system palette v23.4.5
// (used as a style guide only, CLAUDE.md). Every colour is a `--jv-*` token from the Storybook's CSS,
// converted from HSL to hex; translucent values are that token with an alpha. Every colour, size and
// space value in the app goes through this file, so the look can be switched in one place.
import { Platform } from 'react-native';

export const colors = {
  // Base
  page: '#2e614c', // --jv-mork-gron (the sky)
  hillFar: '#514939', // --jv-mork-brun
  hillMid: '#525147', // --jv-gra-070
  hillNear: '#1b1b18', // --jv-gra-090
  sun: '#fffef5', // --jv-latt-beige
  sunGlow: '#fbef74', // --jv-ljus-gul (glow and rays)

  // Farm landscape (src/components/Landscape.js)
  cloud: '#fffef5', // --jv-latt-beige, drawn at low opacity
  barn: '#9c261c', // --jv-mork-rod (falu red)
  barnTrim: '#fffef5', // --jv-latt-beige
  barnRoof: '#37362f', // --jv-gra-080
  silo: '#d0cfc8', // --jv-gra-020
  fence: '#ad8843', // --jv-mellan-brun
  cow: '#ad8843', // --jv-mellan-brun
  animalLight: '#fffef5', // --jv-latt-beige (sheep wool, cow patch)
  animalDark: '#37362f', // --jv-gra-080 (legs, sheep faces)
  furrow: '#ad8843', // --jv-mellan-brun (ploughed rows)
  tractor: '#dd7300', // --jv-mellan-orange
  tractorWindow: '#d0eaf1', // --jv-ljus-bla
  dust: '#e7e7e4', // --jv-gra-010 (exhaust smoke, dust behind the harrow)
  farmerSuit: '#499fb6', // --jv-mellan-bla (boiler suit)
  farmerSkin: '#e6d7bd', // --jv-ljus-brun
  farmerHat: '#fbef74', // --jv-ljus-gul (straw hat)
  mill: '#e7e7e4', // --jv-gra-010 (windmill tower)
  sail: '#fffef5', // --jv-latt-beige (windmill sails)
  henComb: '#9c261c', // --jv-mork-rod
  henBeak: '#dd7300', // --jv-mellan-orange
  bird: '#1b1b18', // --jv-gra-090 (swallows)
  wheatEar: '#fbef74', // --jv-ljus-gul
  wheatStem: '#ad8843', // --jv-mellan-brun
  leaves: '#609a6c', // --jv-mellan-gron (apple tree)
  apple: '#9c261c', // --jv-mork-rod
  scarecrowShirt: '#9c261c', // --jv-mork-rod
  cat: '#dd7300', // --jv-mellan-orange
  hive: '#fbef74', // --jv-ljus-gul (straw bee skep)
  bee: '#fbef74', // --jv-ljus-gul
  firefly: '#fbef74', // --jv-ljus-gul
  city: '#525147', // --jv-gra-070 (town on the horizon)
  cityWindow: '#fbef74', // --jv-ljus-gul (lit windows)
  beacon: '#9c261c', // --jv-mork-rod (mast and plane lights)
  plane: '#d0cfc8', // --jv-gra-020
  train: '#9c261c', // --jv-mork-rod
  rail: '#37362f', // --jv-gra-080
  turbine: '#d0cfc8', // --jv-gra-020
  balloonA: '#dd7300', // --jv-mellan-orange
  balloonB: '#fbef74', // --jv-ljus-gul
  text: '#fffef5', // --jv-latt-beige
  heading: '#fffef5', // --jv-latt-beige
  gray060: '#e7e7e4', // --jv-gra-010 (muted text)
  white: '#ffffff', // --jv-gra-000
  black: '#000000', // --jv-gra-100

  // Accent: buttons, links, chips, logo
  primary: '#c2ddb0', // --jv-ljus-gron (fills and borders)
  primaryText: '#e4f0db', // --jv-latt-gron (accent text: 4.5:1 or more on the glass cards)
  onPrimary: '#1b1b18', // --jv-gra-090 (text on an accent fill)
  tabActive: '#dd7300', // --jv-mellan-orange (as the design system's active tab)

  // Glass surfaces
  card: 'rgba(27, 27, 24, 0.55)', // --jv-gra-090 (dark frosted glass, blurred in `card` below)
  cardBorder: 'rgba(255, 254, 245, 0.14)', // --jv-latt-beige
  headerBg: 'rgba(27, 27, 24, 0.45)', // --jv-gra-090
  footerBg: 'rgba(27, 27, 24, 0.6)', // --jv-gra-090
  inputBg: 'rgba(27, 27, 24, 0.35)', // --jv-gra-090
  gray010: 'rgba(255, 254, 245, 0.12)', // --jv-latt-beige (bar track, disabled fill)
  gray030: 'rgba(255, 254, 245, 0.3)', // --jv-latt-beige (disabled border, switch off)
  gray050: '#b8b7ad', // --jv-gra-030 (input border, placeholder)
  brownMid: 'rgba(255, 254, 245, 0.12)', // --jv-latt-beige (table row rules)
  brownAccent: 'rgba(230, 215, 189, 0.45)', // --jv-ljus-brun (table header rule)
  striped: 'rgba(255, 254, 245, 0.04)', // --jv-latt-beige
  rowHover: 'rgba(194, 221, 176, 0.12)', // --jv-ljus-gron

  // Status: a `latt-*` JV colour for text and borders (4.5:1 or more on the cards),
  // a tint of its darker partner behind it
  ok: '#e4f0db', // --jv-latt-gron
  greenLight: 'rgba(96, 154, 108, 0.3)', // --jv-mellan-gron
  orangeDark: '#fbe4cb', // --jv-latt-orange
  orangeLight: 'rgba(221, 115, 0, 0.22)', // --jv-mellan-orange
  brownLight: 'rgba(221, 115, 0, 0.22)', // --jv-mellan-orange
  redDark: '#f8e9e8', // --jv-latt-rod
  redLight: 'rgba(156, 38, 28, 0.4)', // --jv-mork-rod
  blueDark: '#d0eaf1', // --jv-ljus-bla
  blueLight: 'rgba(73, 159, 182, 0.25)', // --jv-mellan-bla
};

// System font, as in the original design.
const family = undefined;

export const font = {
  family,
  size080: 11,
  size090: 13,
  size100: 16,
  size110: 19,
  size120: 23,
  size130: 28,
  size140: 36,
  regular: '400',
  medium: '400',
  demibold: '600',
  bold: '700',
  heavy: '800',
  lineHeight: 1.5,
  headingLineHeight: 1.25,
};

export const space = {
  s050: 2,
  s060: 4,
  s070: 6,
  s080: 8,
  s090: 12,
  s100: 16,
  s105: 20,
  s110: 24,
  s120: 32,
  s130: 48,
};

export const radius = {
  r010: 4, // inputs, bar tracks
  r015: 6,
  r020: 12, // buttons
  r030: 24, // glass cards
  tag: 999, // pills
};

// Top padding for the header: `min` px below the camera cutout / status bar area in the
// fullscreen installed app (needs viewport-fit=cover in public/index.html), so the header's
// background reaches the top edge of the phone while its content stays clear of the camera.
// The inset is 0 in a normal browser; native builds get the plain number.
export function safeTop(min) {
  if (Platform.OS !== 'web') return min;
  return `calc(${min}px + env(safe-area-inset-top))`;
}

// Keyboard focus ring (web only).
export const focusRing =
  Platform.OS === 'web'
    ? { outlineStyle: 'solid', outlineWidth: 2, outlineColor: colors.primary, outlineOffset: 2 }
    : {};

// Shared text styles.
export const text = {
  body: { fontFamily: font.family, fontSize: font.size100, color: colors.text, lineHeight: font.size100 * font.lineHeight },
  small: { fontFamily: font.family, fontSize: font.size090, color: colors.text, lineHeight: font.size090 * font.lineHeight },
  h2: {
    fontFamily: font.family,
    fontSize: font.size120,
    fontWeight: font.heavy,
    color: colors.heading,
    lineHeight: font.size120 * font.headingLineHeight,
    letterSpacing: 0.5,
  },
  h3: {
    fontFamily: font.family,
    fontSize: font.size110,
    fontWeight: font.heavy,
    color: colors.heading,
    lineHeight: font.size110 * font.headingLineHeight,
    letterSpacing: 0.3,
  },
  label: { fontFamily: font.family, fontSize: font.size100, fontWeight: font.demibold, color: colors.text },
  mono: { fontFamily: Platform.select({ web: 'monospace', ios: 'Menlo', default: 'monospace' }), fontSize: font.size090, color: colors.text },
};

// Frosted-glass card: dark and blurring the landscape behind it (backdrop-filter, web only).
export const card = {
  backgroundColor: colors.card,
  ...(Platform.OS === 'web' ? { backdropFilter: 'blur(14px) saturate(120%)' } : {}),
  borderColor: colors.cardBorder,
  borderWidth: 1,
  borderRadius: radius.r030,
  padding: space.s110,
  shadowColor: colors.black,
  shadowOpacity: 0.4,
  shadowRadius: 30,
  shadowOffset: { width: 0, height: 12 },
};
