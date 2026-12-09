import { StatusBar } from 'expo-status-bar';
import { useEffect, useState } from 'react';
import { StyleSheet, Text, View } from 'react-native';

// Must be written exactly like this so Expo inlines it at build time.
// render.yaml sets it for the deployed site; locally we call the dev API.
const API_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

const COLORS = {
  sky: '#0b1f14', // deep night green
  hillFar: '#143a24',
  hillMid: '#1d5232',
  hillNear: '#276b40',
  accent: '#b6e36b', // fresh grass lime
  text: '#f1f7ec',
  muted: '#9db8a3',
  glass: 'rgba(255, 255, 255, 0.07)',
  glassBorder: 'rgba(255, 255, 255, 0.16)',
  ok: '#7ee08a',
  wait: '#f3c969',
  error: '#ff7a7a',
};

const STATUS = {
  loading: { label: 'Waking up the API', color: COLORS.wait },
  ok: { label: 'API online', color: COLORS.ok },
  error: { label: 'API offline', color: COLORS.error },
};

export default function App() {
  const [state, setState] = useState({ status: 'loading' });

  useEffect(() => {
    // GET /hello -> HelloResponse, see fiktivt-betestod-2027-openapi/openapi.yaml
    fetch(`${API_URL}/hello`)
      .then((response) => {
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        return response.json();
      })
      .then((body) => setState({ status: 'ok', message: body.message }))
      .catch((error) => setState({ status: 'error', error: String(error) }));
  }, []);

  const status = STATUS[state.status];

  return (
    <View style={styles.page}>
      {/* Decorative backdrop: moon glow and three rolling hills */}
      <View style={[styles.decor, styles.moonGlow]} />
      <View style={[styles.decor, styles.moon]} />
      <View style={[styles.decor, styles.hill, styles.hillFar]} />
      <View style={[styles.decor, styles.hill, styles.hillMid]} />
      <View style={[styles.decor, styles.hill, styles.hillNear]} />

      <View style={styles.header}>
        <View style={styles.brand}>
          <View style={styles.logo}>
            <Text style={styles.logoText}>🌾</Text>
          </View>
          <View>
            <Text style={styles.headerTitle}>Fiktivt betesstöd</Text>
            <Text style={styles.headerSubtitle}>Fictional grazing support</Text>
          </View>
        </View>
        <View style={styles.badge}>
          <Text style={styles.badgeText}>2027</Text>
        </View>
      </View>

      <View style={styles.container}>
        <View style={styles.card}>
          <View style={styles.statusPill}>
            <View style={[styles.statusDot, { backgroundColor: status.color }]} />
            <Text style={[styles.statusText, { color: status.color }]}>{status.label}</Text>
          </View>

          {state.status === 'loading' && (
            <Text style={styles.info}>
              Contacting the API… (a sleeping free-tier API can take about a minute to wake up)
            </Text>
          )}
          {state.status === 'ok' && <Text style={styles.message}>{state.message}</Text>}
          {state.status === 'error' && (
            <Text style={styles.error}>Could not reach the API: {state.error}</Text>
          )}
        </View>
      </View>

      <View style={styles.footer}>
        <Text style={styles.footerText}>
          Everything here is fictional: no real agency rules or data.
        </Text>
        <Text style={styles.apiUrl}>API · {API_URL}</Text>
      </View>
      <StatusBar style="light" />
    </View>
  );
}

const styles = StyleSheet.create({
  page: {
    flex: 1,
    backgroundColor: COLORS.sky,
    overflow: 'hidden',
  },
  decor: {
    position: 'absolute',
    pointerEvents: 'none',
  },
  moonGlow: {
    top: -120,
    right: -80,
    width: 420,
    height: 420,
    borderRadius: 210,
    backgroundColor: COLORS.accent,
    opacity: 0.06,
  },
  moon: {
    top: 70,
    right: 70,
    width: 90,
    height: 90,
    borderRadius: 45,
    backgroundColor: '#e9f5c9',
    opacity: 0.85,
    shadowColor: COLORS.accent,
    shadowOpacity: 0.6,
    shadowRadius: 40,
  },
  hill: {
    width: 1800,
    height: 1800,
    borderRadius: 900,
  },
  hillFar: {
    bottom: -1560,
    left: -900,
    backgroundColor: COLORS.hillFar,
  },
  hillMid: {
    bottom: -1640,
    right: -1000,
    backgroundColor: COLORS.hillMid,
  },
  hillNear: {
    bottom: -1720,
    left: -500,
    backgroundColor: COLORS.hillNear,
  },
  header: {
    flexDirection: 'row',
    alignItems: 'center',
    justifyContent: 'space-between',
    paddingVertical: 18,
    paddingHorizontal: 24,
    borderBottomColor: COLORS.glassBorder,
    borderBottomWidth: 1,
    backgroundColor: 'rgba(11, 31, 20, 0.6)',
  },
  brand: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  logo: {
    width: 42,
    height: 42,
    borderRadius: 12,
    backgroundColor: COLORS.accent,
    alignItems: 'center',
    justifyContent: 'center',
  },
  logoText: {
    fontSize: 22,
  },
  headerTitle: {
    color: COLORS.text,
    fontSize: 20,
    fontWeight: '800',
    letterSpacing: 0.5,
  },
  headerSubtitle: {
    color: COLORS.muted,
    fontSize: 12,
    letterSpacing: 2,
    textTransform: 'uppercase',
  },
  badge: {
    borderColor: COLORS.accent,
    borderWidth: 1,
    borderRadius: 999,
    paddingVertical: 4,
    paddingHorizontal: 12,
  },
  badgeText: {
    color: COLORS.accent,
    fontWeight: '700',
    letterSpacing: 2,
  },
  container: {
    flex: 1,
    alignItems: 'center',
    justifyContent: 'center',
    padding: 24,
  },
  card: {
    backgroundColor: COLORS.glass,
    borderColor: COLORS.glassBorder,
    borderWidth: 1,
    borderRadius: 24,
    paddingVertical: 40,
    paddingHorizontal: 32,
    alignItems: 'center',
    gap: 20,
    maxWidth: 560,
    width: '100%',
    shadowColor: '#000',
    shadowOpacity: 0.4,
    shadowRadius: 30,
    shadowOffset: { width: 0, height: 12 },
  },
  statusPill: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 8,
    backgroundColor: 'rgba(0, 0, 0, 0.25)',
    borderRadius: 999,
    paddingVertical: 6,
    paddingHorizontal: 14,
  },
  statusDot: {
    width: 8,
    height: 8,
    borderRadius: 4,
  },
  statusText: {
    fontSize: 12,
    fontWeight: '700',
    letterSpacing: 1,
    textTransform: 'uppercase',
  },
  message: {
    fontSize: 44,
    fontWeight: '800',
    color: COLORS.accent,
    textAlign: 'center',
  },
  info: {
    fontSize: 16,
    color: COLORS.text,
    textAlign: 'center',
    lineHeight: 24,
  },
  error: {
    fontSize: 16,
    color: COLORS.error,
    textAlign: 'center',
  },
  footer: {
    paddingVertical: 14,
    paddingHorizontal: 24,
    alignItems: 'center',
    gap: 4,
    backgroundColor: 'rgba(0, 0, 0, 0.35)',
  },
  footerText: {
    fontSize: 12,
    color: COLORS.text,
  },
  apiUrl: {
    fontSize: 11,
    color: COLORS.muted,
    fontFamily: 'monospace',
  },
});
