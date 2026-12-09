// Fiktivt betesstöd 2027 in the "night pasture" look, coloured from the JV palette (src/theme.js): header with three tabs switched with state
// (no navigation library), the API status line with a cold-start banner and Retry, and a footer.
// Everything is fictional.
import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { API_URL, health, MOCK } from './src/api';
import Banner from './src/components/Banner';
import Button from './src/components/Button';
import CalculatorScreen from './src/screens/CalculatorScreen';
import DecisionsScreen from './src/screens/DecisionsScreen';
import StatisticsScreen from './src/screens/StatisticsScreen';
import { colors, focusRing, font, space, text } from './src/theme';

const TABS = [
  { key: 'calculator', label: 'Calculator', Screen: CalculatorScreen, fetchesOnMount: false },
  { key: 'decisions', label: 'Decisions', Screen: DecisionsScreen, fetchesOnMount: true },
  { key: 'statistics', label: 'Statistics', Screen: StatisticsScreen, fetchesOnMount: true },
];

// After this long without an answer we explain the free-tier cold start.
const COLD_START_HINT_MS = 3000;

export default function App() {
  const [tab, setTab] = useState('calculator');
  const [api, setApi] = useState({ status: 'loading', slow: false });
  // Bumped by Retry: remounts the screens that load data, so they fetch again (the calculator keeps its form).
  const [attempt, setAttempt] = useState(0);

  const check = useCallback(() => {
    setApi({ status: 'loading', slow: false });
    const timer = setTimeout(() => setApi((a) => (a.status === 'loading' ? { ...a, slow: true } : a)), COLD_START_HINT_MS);
    health()
      .then(() => setApi({ status: 'ok' }))
      .catch(() => setApi({ status: 'error' }))
      .finally(() => clearTimeout(timer));
  }, []);

  useEffect(check, [check]);

  const retry = () => {
    check();
    setAttempt((n) => n + 1);
  };

  return (
    <View style={styles.page}>
      {/* Decorative backdrop: moon glow and three rolling hills */}
      <View style={[styles.decor, styles.moonGlow]} />
      <View style={[styles.decor, styles.moon]} />
      <View style={[styles.decor, styles.hill, styles.hillFar]} />
      <View style={[styles.decor, styles.hill, styles.hillMid]} />
      <View style={[styles.decor, styles.hill, styles.hillNear]} />

      <View style={styles.header}>
        <View style={[styles.inner, styles.headerRow]}>
          <View style={styles.brand}>
            <View style={styles.logo}>
              <Text style={styles.logoText}>🌾</Text>
            </View>
            <View>
              <Text style={styles.headerTitle} accessibilityRole="header">
                Fiktivt betesstöd
              </Text>
              <Text style={styles.headerSubtitle}>Fictional grazing support</Text>
            </View>
          </View>
          <View style={styles.badge}>
            <Text style={styles.badgeText}>2027</Text>
          </View>
        </View>
        <View style={[styles.inner, styles.tabs]} accessibilityRole="tablist">
          {TABS.map((t) => {
            const active = t.key === tab;
            return (
              <Pressable
                key={t.key}
                accessibilityRole="tab"
                accessibilityState={{ selected: active }}
                onPress={() => setTab(t.key)}
                style={({ hovered, focused }) => [
                  styles.tab,
                  active && styles.tabActive,
                  hovered && !active && styles.tabHover,
                  focused && focusRing,
                ]}
              >
                <Text style={[styles.tabText, active && styles.tabTextActive]}>{t.label}</Text>
              </Pressable>
            );
          })}
        </View>
      </View>

      <ScrollView style={styles.scroll} contentContainerStyle={styles.scrollContent}>
        <View style={[styles.inner, styles.content]}>
          <ApiStatus api={api} onRetry={retry} />
          {TABS.map(({ key, Screen, fetchesOnMount }) => (
            // Every tab stays mounted, so the form and the loaded list survive a tab switch.
            <View key={key} style={key === tab ? undefined : styles.hidden}>
              <Screen key={fetchesOnMount ? attempt : 0} />
            </View>
          ))}
        </View>
      </ScrollView>

      <View style={styles.footer}>
        <Text style={styles.footerText}>Everything here is fictional: no real agency rules or data.</Text>
        <Text style={styles.footerApi}>
          API · {MOCK ? 'MOCK (EXPO_PUBLIC_API_MOCK=1, spec fixture data)' : API_URL}
        </Text>
      </View>
      <StatusBar style="light" />
    </View>
  );
}

function ApiStatus({ api, onRetry }) {
  if (api.status === 'ok') return null;
  if (api.status === 'loading') {
    if (!api.slow) return null;
    return (
      <Banner kind="warning" title="Waking up the API">
        The API runs on a free tier and sleeps when idle. It can take about a minute to wake up; the page
        fills in by itself when it answers.
      </Banner>
    );
  }
  return (
    <Banner kind="error" title="API offline" action={<Button title="Retry" onPress={onRetry} compact />}>
      {`Could not reach ${API_URL}. If it was asleep, wait a moment and retry.`}
    </Banner>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.page, overflow: 'hidden' },
  decor: { position: 'absolute', pointerEvents: 'none' },
  moonGlow: {
    top: -120,
    right: -80,
    width: 420,
    height: 420,
    borderRadius: 210,
    backgroundColor: colors.moonGlow,
    opacity: 0.08,
  },
  moon: {
    top: 150,
    right: 70,
    width: 90,
    height: 90,
    borderRadius: 45,
    backgroundColor: colors.moon,
    opacity: 0.85,
    shadowColor: colors.moonGlow,
    shadowOpacity: 0.6,
    shadowRadius: 40,
  },
  hill: { width: 1800, height: 1800, borderRadius: 900 },
  hillFar: { bottom: -1560, left: -900, backgroundColor: colors.hillFar },
  hillMid: { bottom: -1640, right: -1000, backgroundColor: colors.hillMid },
  hillNear: { bottom: -1720, left: -500, backgroundColor: colors.hillNear },
  inner: { width: '100%', maxWidth: 1110, alignSelf: 'center', paddingHorizontal: space.s110 },
  header: {
    paddingTop: space.s105,
    borderBottomColor: colors.cardBorder,
    borderBottomWidth: 1,
    backgroundColor: colors.headerBg,
    gap: space.s090,
  },
  headerRow: { flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' },
  brand: { flexDirection: 'row', alignItems: 'center', gap: space.s090 },
  logo: {
    width: 42,
    height: 42,
    borderRadius: 12,
    backgroundColor: colors.primary,
    alignItems: 'center',
    justifyContent: 'center',
  },
  logoText: { fontSize: 22 },
  headerTitle: { color: colors.text, fontSize: 20, fontWeight: font.heavy, letterSpacing: 0.5 },
  headerSubtitle: { color: colors.gray060, fontSize: 12, letterSpacing: 2, textTransform: 'uppercase' },
  badge: {
    borderColor: colors.primary,
    borderWidth: 1,
    borderRadius: 999,
    paddingVertical: space.s060,
    paddingHorizontal: space.s090,
  },
  badgeText: { color: colors.primaryText, fontWeight: font.bold, letterSpacing: 2 },
  tabs: { flexDirection: 'row', flexWrap: 'wrap', gap: space.s060 },
  tab: {
    paddingVertical: space.s090,
    paddingHorizontal: space.s100,
    borderBottomWidth: 3,
    borderBottomColor: 'transparent',
    marginBottom: -1,
  },
  tabHover: { backgroundColor: colors.rowHover },
  tabActive: { borderBottomColor: colors.tabActive },
  tabText: {
    fontFamily: font.family,
    fontSize: font.size090,
    fontWeight: font.bold,
    letterSpacing: 1.5,
    textTransform: 'uppercase',
    color: colors.gray060,
  },
  tabTextActive: { color: colors.primaryText },
  scroll: { flex: 1 },
  scrollContent: { paddingVertical: space.s110 },
  content: { gap: space.s110 },
  hidden: { display: 'none' },
  footer: {
    paddingVertical: space.s090,
    paddingHorizontal: space.s110,
    alignItems: 'center',
    gap: space.s060,
    backgroundColor: colors.footerBg,
  },
  footerText: { ...text.small },
  footerApi: { ...text.mono, color: colors.gray060, fontSize: font.size080 },
});
