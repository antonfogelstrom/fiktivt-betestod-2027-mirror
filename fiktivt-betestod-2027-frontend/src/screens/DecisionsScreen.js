// Decisions: GET /beslut with decision / county / reason filters and "Load more" (spec 7.5).
// Tapping a row opens the detail from GET /ansokan/{id} inside the tab, with a Back button.
import { useCallback, useEffect, useRef, useState } from 'react';
import { ActivityIndicator, Pressable, ScrollView, StyleSheet, Text, View } from 'react-native';
import { getAnsokan, listBeslut } from '../api';
import Button from '../components/Button';
import Chip from '../components/Chip';
import DecisionBadge from '../components/DecisionBadge';
import ErrorBox from '../components/ErrorBox';
import KeyValueTable from '../components/KeyValueTable';
import ReasonList from '../components/ReasonList';
import Section from '../components/Section';
import TraceTable from '../components/TraceTable';
import { BESLUT, djurLabel, LAN, ORSAK_FILTER, PAGE_SIZE } from '../constants';
import { date, ha, kr } from '../format';
import { splitOrsak } from '../reasons';
import { colors, focusRing, font, space, text } from '../theme';

export default function DecisionsScreen() {
  const [selected, setSelected] = useState(null);
  // The list stays mounted while the detail is open, so filters and loaded pages survive Back.
  return (
    <>
      <View style={selected ? styles.hidden : undefined}>
        <DecisionList onOpen={setSelected} />
      </View>
      {selected && <Detail id={selected} onBack={() => setSelected(null)} />}
    </>
  );
}

function ChipRow({ label, values, value, onChange, scroll = false }) {
  const chips = [null, ...values].map((v) => (
    <Chip key={v ?? 'all'} label={v ?? 'All'} selected={value === v} onPress={() => onChange(v)} />
  ));
  return (
    <View style={styles.chipGroup}>
      <Text style={text.label}>{label}</Text>
      {scroll ? (
        <ScrollView horizontal showsHorizontalScrollIndicator contentContainerStyle={styles.chips}>
          {chips}
        </ScrollView>
      ) : (
        <View style={[styles.chips, styles.wrap]}>{chips}</View>
      )}
    </View>
  );
}

function DecisionList({ onOpen }) {
  const [filters, setFilters] = useState({ beslut: null, lan: null, orsak: null });
  const [page, setPage] = useState({ items: [], total: 0 });
  const [status, setStatus] = useState('loading');
  const [error, setError] = useState(null);
  const requestId = useRef(0);

  const load = useCallback(
    async (offset) => {
      const id = ++requestId.current; // ignore answers to older requests
      setStatus(offset === 0 ? 'loading' : 'more');
      setError(null);
      try {
        const res = await listBeslut({ ...filters, limit: PAGE_SIZE, offset });
        if (id !== requestId.current) return;
        setPage((p) => ({ items: offset === 0 ? res.items : [...p.items, ...res.items], total: res.total }));
        setStatus('done');
      } catch (e) {
        if (id !== requestId.current) return;
        setError({ error: e, offset });
        setStatus('error');
      }
    },
    [filters],
  );

  useEffect(() => {
    load(0);
  }, [load]);

  const setFilter = (key) => (value) => setFilters((f) => ({ ...f, [key]: value }));
  const hasMore = page.items.length < page.total;

  return (
    <View style={styles.screen}>
      <Section title="Filters">
        <ChipRow label="Decision" values={BESLUT} value={filters.beslut} onChange={setFilter('beslut')} />
        <ChipRow label="County (län)" values={LAN} value={filters.lan} onChange={setFilter('lan')} scroll />
        <ChipRow label="Reason" values={ORSAK_FILTER} value={filters.orsak} onChange={setFilter('orsak')} />
      </Section>

      <Section title="Decisions">
        {status === 'loading' ? (
          <ActivityIndicator color={colors.primary} />
        ) : (
          <Text style={text.body}>
            Showing {page.items.length} of {page.total}
          </Text>
        )}

        {status !== 'loading' && page.items.length === 0 && !error && (
          <Text style={text.body}>No decisions match these filters.</Text>
        )}

        <View>
          {status !== 'loading' &&
            page.items.map((row) => <Row key={row.ansokan_id} row={row} onPress={() => onOpen(row.ansokan_id)} />)}
        </View>

        {error && <ErrorBox error={error.error} title="Could not load decisions" onRetry={() => load(error.offset)} />}

        {status === 'more' && <ActivityIndicator color={colors.primary} />}
        {status === 'done' && hasMore && <Button title="Load more" onPress={() => load(page.items.length)} />}
      </Section>
    </View>
  );
}

function Row({ row, onPress }) {
  const koder = splitOrsak(row.orsak);
  return (
    <Pressable
      accessibilityRole="button"
      accessibilityLabel={`Open ${row.ansokan_id}`}
      onPress={onPress}
      style={({ hovered, focused }) => [styles.row, hovered && styles.rowHover, focused && focusRing]}
    >
      <View style={styles.rowMain}>
        <Text style={[text.body, styles.rowId]}>{row.ansokan_id}</Text>
        <Text style={text.body}>{row.namn ?? 'Unknown applicant'}</Text>
        <Text style={[text.small, styles.muted]}>
          {row.lan ?? 'No county'} · {row.gardsnummer}
        </Text>
      </View>
      <View style={styles.rowSide}>
        <DecisionBadge beslut={row.beslut} />
        <Text style={[text.body, styles.rowAmount]}>{kr(row.belopp_kr)}</Text>
        {koder.length > 0 && <Text style={[text.mono, styles.muted]}>{koder.join(' · ')}</Text>}
      </View>
    </Pressable>
  );
}

function Detail({ id, onBack }) {
  const [state, setState] = useState({ status: 'loading' });

  const load = useCallback(async () => {
    setState({ status: 'loading' });
    try {
      setState({ status: 'done', data: await getAnsokan(id) });
    } catch (error) {
      setState({ status: 'error', error });
    }
  }, [id]);

  useEffect(() => {
    load();
  }, [load]);

  return (
    <View style={styles.screen}>
      <Button title="← Back" onPress={onBack} />
      {state.status === 'loading' && <ActivityIndicator color={colors.primary} />}
      {state.status === 'error' && <ErrorBox error={state.error} title={`Could not load ${id}`} onRetry={load} />}
      {state.status === 'done' && <DetailBody data={state.data} />}
    </View>
  );
}

function DetailBody({ data }) {
  const { ansokan, gard, sokande, djur, beslut, utbetalning, berakning } = data;
  return (
    <>
      <Section title={`Application ${ansokan.ansokan_id}`}>
        <View style={styles.resultHead}>
          <DecisionBadge beslut={beslut.beslut} large />
          <Text style={styles.amount}>{kr(beslut.belopp_kr)}</Text>
        </View>
        <Text style={text.body}>
          Payout: {utbetalning ? `${kr(utbetalning.belopp_kr)} on ${date(utbetalning.utbetald_datum)}` : 'none'}
        </Text>
        <KeyValueTable
          rows={[
            ['Farm number', ansokan.gardsnummer],
            ['Date received', date(ansokan.inkommen_datum)],
            ['Pasture', ha(ansokan.betesmark_ha)],
          ]}
        />
      </Section>

      <Section title="Applicant and farm">
        {sokande || gard ? (
          <KeyValueTable
            rows={[
              ['Applicant', sokande ? `${sokande.namn} (${sokande.sokande_id})` : '–'],
              ['Applicant county', sokande?.lan ?? '–'],
              ['Farm county', gard?.lan ?? '–'],
              ['Registered', date(gard?.registrerad_datum)],
              ['Organic from', date(gard?.eko_fran)],
              ['Organic to', date(gard?.eko_till)],
            ]}
          />
        ) : (
          <Text style={text.body}>The farm number is not registered, so there is no farm or applicant (R1).</Text>
        )}
      </Section>

      <Section title="Animals">
        {djur.length ? (
          <KeyValueTable rows={djur.map((d) => [`${djurLabel(d.djurslag)} (${d.djurslag})`, String(d.antal)])} />
        ) : (
          <Text style={text.body}>No animals.</Text>
        )}
      </Section>

      <Section title="Reasons">
        <ReasonList koder={beslut.koder} />
      </Section>

      <Section title="Calculation">
        <TraceTable berakning={berakning} />
      </Section>
    </>
  );
}

const styles = StyleSheet.create({
  screen: { gap: space.s110 },
  hidden: { display: 'none' },
  chipGroup: { gap: space.s060 },
  chips: { flexDirection: 'row', gap: space.s070, paddingBottom: space.s060 },
  wrap: { flexWrap: 'wrap' },
  row: {
    flexDirection: 'row',
    flexWrap: 'wrap',
    justifyContent: 'space-between',
    gap: space.s080,
    paddingVertical: space.s090,
    paddingHorizontal: space.s080,
    borderBottomWidth: 1,
    borderBottomColor: colors.brownMid,
  },
  rowHover: { backgroundColor: colors.rowHover },
  rowMain: { flexShrink: 1, minWidth: 180, gap: space.s050 },
  rowId: { fontWeight: font.bold, color: colors.primaryText, textDecorationLine: 'underline' },
  rowSide: { alignItems: 'flex-end', gap: space.s060 },
  rowAmount: { fontWeight: font.bold, fontVariant: ['tabular-nums'] },
  muted: { color: colors.gray060 },
  resultHead: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: space.s100 },
  amount: { fontFamily: font.family, fontSize: font.size140, fontWeight: font.heavy, color: colors.primaryText },
});
