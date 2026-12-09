// Statistics: totals from GET /statistik (spec 6.4, 7.6). Bars are Views with a percentage width.
import { useCallback, useEffect, useState } from 'react';
import { ActivityIndicator, StyleSheet, Text, View } from 'react-native';
import { getStatistik } from '../api';
import Bar from '../components/Bar';
import ErrorBox from '../components/ErrorBox';
import Section from '../components/Section';
import { kr } from '../format';
import { explain } from '../reasons';
import { colors, font, space, text } from '../theme';

const BAR_COLOR = { BEVILJAD: colors.ok, DELVIS: colors.orangeDark, AVSLAG: colors.redDark };

export default function StatisticsScreen() {
  const [state, setState] = useState({ status: 'loading' });

  const load = useCallback(async () => {
    setState({ status: 'loading' });
    try {
      setState({ status: 'done', data: await getStatistik() });
    } catch (error) {
      setState({ status: 'error', error });
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  if (state.status === 'loading') return <ActivityIndicator color={colors.primary} />;
  if (state.status === 'error') return <ErrorBox error={state.error} title="Could not load statistics" onRetry={load} />;

  const s = state.data;
  const maxAntal = Math.max(0, ...s.per_beslut.map((b) => b.antal));
  const maxKr = Math.max(0, ...s.per_beslut.map((b) => b.belopp_kr));
  const maxOrsak = Math.max(0, ...s.per_orsak.map((o) => o.antal));

  return (
    <View style={styles.screen}>
      <View style={styles.figures}>
        <Figure label="Applications" value={String(s.antal_ansokningar)} />
        <Figure label="Payouts" value={String(s.antal_utbetalningar)} />
        <Figure label="Total paid" value={kr(s.totalt_utbetalt_kr)} />
      </View>

      <View style={styles.columns}>
        <Section title="Decisions by count" style={styles.column}>
          {s.per_beslut.map((b) => (
            <Bar key={b.beslut} label={b.beslut} value={b.antal} max={maxAntal} color={BAR_COLOR[b.beslut]} />
          ))}
        </Section>
        <Section title="Decisions by amount" style={styles.column}>
          {s.per_beslut.map((b) => (
            <Bar key={b.beslut} label={b.beslut} value={b.belopp_kr} max={maxKr} display={kr(b.belopp_kr)} color={BAR_COLOR[b.beslut]} />
          ))}
        </Section>
      </View>

      <Section title="Top reasons">
        {s.per_orsak.length === 0 && <Text style={text.body}>No reason codes.</Text>}
        {s.per_orsak.map((o) => (
          <View key={o.kod} style={styles.reason}>
            <Bar label={o.kod} value={o.antal} max={maxOrsak} color={colors.blueDark} />
            <Text style={[text.small, styles.muted]}>{explain(o.kod)}</Text>
          </View>
        ))}
      </Section>

      <Section title="Counties">
        <View style={[styles.tr, styles.th]}>
          <Text style={[text.small, styles.cellName, styles.bold]}>County (län)</Text>
          <Text style={[text.small, styles.cellNum, styles.bold]}>Applications</Text>
          <Text style={[text.small, styles.cellNum, styles.bold]}>Approved</Text>
          <Text style={[text.small, styles.cellKr, styles.bold]}>Paid</Text>
        </View>
        <View>
          {s.per_lan.map((l, i) => (
            <View key={l.lan ?? 'none'} style={[styles.tr, i % 2 === 1 && styles.striped]}>
              <Text style={[text.body, styles.cellName]}>{l.lan ?? 'No county (farm not found)'}</Text>
              <Text style={[text.body, styles.cellNum]}>{l.antal}</Text>
              <Text style={[text.body, styles.cellNum]}>{l.beviljade}</Text>
              <Text style={[text.body, styles.cellKr]}>{kr(l.belopp_kr)}</Text>
            </View>
          ))}
        </View>
        <Text style={[text.small, styles.muted]}>Approved = BEVILJAD + DELVIS.</Text>
      </Section>
    </View>
  );
}

function Figure({ label, value }) {
  return (
    <Section style={styles.figure}>
      <Text style={[text.small, styles.figureLabel]}>{label}</Text>
      <Text style={styles.figureValue}>{value}</Text>
    </Section>
  );
}

const styles = StyleSheet.create({
  screen: { gap: space.s110 },
  figures: { flexDirection: 'row', flexWrap: 'wrap', gap: space.s100 },
  figure: { flexGrow: 1, flexBasis: 180, gap: space.s060 },
  figureLabel: { fontWeight: font.bold, textTransform: 'uppercase', letterSpacing: 1, color: colors.gray060 },
  figureValue: { fontFamily: font.family, fontSize: font.size130, fontWeight: font.heavy, color: colors.primaryText },
  columns: { flexDirection: 'row', flexWrap: 'wrap', gap: space.s110 },
  column: { flexGrow: 1, flexBasis: 280 },
  reason: { gap: space.s050 },
  tr: {
    flexDirection: 'row',
    gap: space.s080,
    paddingVertical: space.s060,
    paddingHorizontal: space.s080,
    borderBottomWidth: 1,
    borderBottomColor: colors.brownMid,
  },
  th: { borderBottomColor: colors.brownAccent },
  striped: { backgroundColor: colors.striped },
  bold: { fontWeight: font.bold },
  cellName: { flex: 2 },
  cellNum: { flex: 1, textAlign: 'right', fontVariant: ['tabular-nums'] },
  cellKr: { flex: 1.4, textAlign: 'right', fontVariant: ['tabular-nums'] },
  muted: { color: colors.gray060 },
});
