// Fiktivt betesstöd 2027 in the "night pasture" look, coloured from the JV palette (src/theme.js): header with three tabs switched with state
// (no navigation library), the API status line with a cold-start banner and Retry, and a footer.
// Everything is fictional.
import { StatusBar } from 'expo-status-bar';
import { useCallback, useEffect, useState } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, useWindowDimensions, View } from 'react-native';
import { API_URL, health } from './src/api';
import Banner from './src/components/Banner';
import Button from './src/components/Button';
import Landscape from './src/components/Landscape';
import Sun from './src/components/Sun';
import CalculatorScreen from './src/screens/CalculatorScreen';
import DecisionsScreen from './src/screens/DecisionsScreen';
import StatisticsScreen from './src/screens/StatisticsScreen';
import { colors, focusRing, font, safeTop, space, text } from './src/theme';

const TABS = [
  { key: 'calculator', label: 'Kalkylator', Screen: CalculatorScreen, fetchesOnMount: false },
  { key: 'decisions', label: 'Beslut', Screen: DecisionsScreen, fetchesOnMount: true },
  { key: 'statistics', label: 'Statistik', Screen: StatisticsScreen, fetchesOnMount: true },
];

// Below this window width (phones) the tabs share one row, with tighter spacing.
const NARROW = 600;

// After this long without an answer we explain the free-tier cold start.
const COLD_START_HINT_MS = 3000;

export default function App() {
  const [tab, setTab] = useState('calculator');
  const narrow = useWindowDimensions().width < NARROW;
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
      {/* Decorative backdrop: an animated sun and farm landscape */}
      <Sun />
      <Landscape />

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
              <Text style={styles.headerSubtitle}>Påhittat stöd för betesmark</Text>
            </View>
          </View>
          <View style={styles.badge}>
            <Text style={styles.badgeText}>2027</Text>
          </View>
        </View>
        <View style={[styles.inner, styles.tabs, narrow && styles.tabsNarrow]} accessibilityRole="tablist">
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
                  narrow && styles.tabNarrow,
                  active && styles.tabActive,
                  hovered && !active && styles.tabHover,
                  focused && focusRing,
                ]}
              >
                <Text numberOfLines={1} style={[styles.tabText, narrow && styles.tabTextNarrow, active && styles.tabTextActive]}>
                  {t.label}
                </Text>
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
        <Text style={styles.footerText}>Allt här är påhittat: inga riktiga myndighetsregler eller data.</Text>
        <Text style={styles.footerApi}>
          API · {API_URL}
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
      <Banner kind="warning" title="API:et vaknar">
        API:et körs på en gratisnivå och somnar när ingen använder det. Det kan ta ungefär en minut
        att vakna; sidan fylls i av sig själv när det svarar.
      </Banner>
    );
  }
  return (
    <Banner kind="error" title="API:et svarar inte" action={<Button title="Försök igen" onPress={onRetry} compact />}>
      {`Kunde inte nå ${API_URL}. Om det sov, vänta en stund och försök igen.`}
    </Banner>
  );
}

const styles = StyleSheet.create({
  page: { flex: 1, backgroundColor: colors.page, overflow: 'hidden' },
  inner: { width: '100%', maxWidth: 1110, alignSelf: 'center', paddingHorizontal: space.s110 },
  header: {
    paddingTop: safeTop(space.s105), // background up to the edge, content below the camera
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
  tabs: { flexDirection: 'row', flexWrap: 'nowrap', gap: space.s060 },
  tab: {
    paddingVertical: space.s090,
    paddingHorizontal: space.s100,
    borderBottomWidth: 3,
    borderBottomColor: 'transparent',
    marginBottom: -1,
  },
  // Phones: each tab gets its natural width plus an equal share of what's left, text centred.
  tabsNarrow: { paddingLeft: space.s090, paddingRight: space.s090, gap: space.s050 },
  tabNarrow: { flexGrow: 1, flexShrink: 1, flexBasis: 'auto', minWidth: 0, paddingHorizontal: space.s060, alignItems: 'center' },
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
  tabTextNarrow: { letterSpacing: 0.8, textAlign: 'center' },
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
