// Calculator: one application -> POST /berakna -> decision, amount, reasons and trace (spec 7.4).
// There is no client-side business validation: the server decides, so the D-14 cases stay visible.
// Only parsing errors (letters in a number field, a missing registration date) block sending.
import { useState } from 'react';
import { StyleSheet, Switch, Text, View } from 'react-native';
import { berakna } from '../api';
import Banner from '../components/Banner';
import Button from '../components/Button';
import DecisionBadge from '../components/DecisionBadge';
import ErrorBox from '../components/ErrorBox';
import Field from '../components/Field';
import ReasonList from '../components/ReasonList';
import Section from '../components/Section';
import TraceTable from '../components/TraceTable';
import { DJURSLAG } from '../constants';
import { valideringstext } from '../errors';
import { date, kr } from '../format';
import { colors, font, space, text } from '../theme';

// The worked example from docs/rules.md: 30 ha, 21.5 DE -> 36,000 kr BEVILJAD.
const WORKED_EXAMPLE = {
  gardsnummer: 'FG-10001',
  registrerad: true,
  registrerad_datum: '2012-05-14',
  eko_fran: '',
  eko_till: '',
  inkommen_datum: '2027-04-02',
  betesmark_ha: '30',
  NOT_OVER_6M: '20',
  NOT_UNDER_6M: '0',
  FAR_GET: '10',
};

const EMPTY = {
  gardsnummer: '',
  registrerad: true,
  registrerad_datum: '',
  eko_fran: '',
  eko_till: '',
  inkommen_datum: '',
  betesmark_ha: '',
  NOT_OVER_6M: '',
  NOT_UNDER_6M: '',
  FAR_GET: '',
};

// Server 422 locations -> form fields.
const LOC_TO_FIELD = {
  'ansokan.gardsnummer': 'gardsnummer',
  'ansokan.inkommen_datum': 'inkommen_datum',
  'ansokan.betesmark_ha': 'betesmark_ha',
  'gard.registrerad_datum': 'registrerad_datum',
  'gard.eko_fran': 'eko_fran',
  'gard.eko_till': 'eko_till',
};

const NUMBER = /^-?\d+(\.\d+)?$/;
const WHOLE = /^\d+$/;

// Turns the form into a BerakningRequest, or returns {errors} for unparseable fields.
function buildRequest(form) {
  const errors = {};
  const orNull = (s) => (s.trim() === '' ? null : s.trim());

  let betesmark = null;
  const haText = form.betesmark_ha.trim().replace(',', '.');
  if (haText !== '') {
    if (NUMBER.test(haText)) betesmark = Number(haText);
    else errors.betesmark_ha = 'Ange ett tal, till exempel 30 eller 20,25.';
  }

  const djur = [];
  for (const { kod } of DJURSLAG) {
    const s = form[kod].trim();
    if (s === '') continue;
    if (!WHOLE.test(s)) {
      errors[kod] = 'Ange ett heltal, 0 eller mer.';
      continue;
    }
    const antal = Number(s);
    if (antal > 0) djur.push({ djurslag: kod, antal }); // rows with 0 are left out
  }

  let gard = null;
  if (form.registrerad) {
    if (form.registrerad_datum.trim() === '') errors.registrerad_datum = 'Krävs när gården är registrerad.';
    gard = {
      registrerad_datum: form.registrerad_datum.trim(),
      eko_fran: orNull(form.eko_fran),
      eko_till: orNull(form.eko_till),
    };
  }

  if (Object.keys(errors).length) return { errors };
  return {
    body: {
      ansokan: {
        gardsnummer: form.gardsnummer.trim(),
        inkommen_datum: orNull(form.inkommen_datum),
        betesmark_ha: betesmark,
      },
      gard,
      djur,
    },
  };
}

// FastAPI 422 detail -> {field: message}, plus messages that don't belong to a field.
function fieldErrors(detail, djur) {
  const errors = {};
  const other = [];
  for (const d of Array.isArray(detail) ? detail : []) {
    const loc = (d.loc ?? []).slice(1); // drop "body"
    let field = LOC_TO_FIELD[loc.slice(0, 2).join('.')];
    if (!field && loc[0] === 'djur' && typeof loc[1] === 'number') field = djur[loc[1]]?.djurslag;
    const msg = valideringstext(d);
    if (field) errors[field] = errors[field] ? `${errors[field]} ${msg}` : msg;
    else other.push(`${loc.join('.') || 'anrop'}: ${msg}`);
  }
  return { errors, other };
}

export default function CalculatorScreen() {
  const [form, setForm] = useState(WORKED_EXAMPLE);
  const [errors, setErrors] = useState({});
  const [state, setState] = useState({ status: 'idle' });

  const set = (key) => (value) => setForm((f) => ({ ...f, [key]: value }));

  const reset = (values) => {
    setForm(values);
    setErrors({});
    setState({ status: 'idle' });
  };

  async function calculate() {
    const built = buildRequest(form);
    if (built.errors) {
      setErrors(built.errors);
      setState({ status: 'idle' });
      return;
    }
    setErrors({});
    setState({ status: 'loading' });
    try {
      const result = await berakna(built.body);
      setState({ status: 'done', result });
    } catch (error) {
      if (error.status === 422) {
        const mapped = fieldErrors(error.detail, built.body.djur);
        setErrors(mapped.errors);
        setState({ status: 'invalid', other: mapped.other });
      } else {
        setState({ status: 'error', error });
      }
    }
  }

  return (
    <View style={styles.screen}>
      <Section title="Ansökan">
        <Text style={text.body}>
          Fyll i en ansökan. Servern beslutar; här stoppas bara tal som inte går att läsa.
        </Text>

        <View style={styles.row}>
          <Field label="Gårdsnummer" hint="gardsnummer" value={form.gardsnummer} onChangeText={set('gardsnummer')} error={errors.gardsnummer} />
          <Field
            label="Inkommen datum"
            hint="inkommen_datum, ÅÅÅÅ-MM-DD"
            value={form.inkommen_datum}
            onChangeText={set('inkommen_datum')}
            error={errors.inkommen_datum}
            placeholder="2027-04-02"
          />
          <Field
            label="Betesmark (ha)"
            hint="betesmark_ha"
            value={form.betesmark_ha}
            onChangeText={set('betesmark_ha')}
            error={errors.betesmark_ha}
            keyboardType="decimal-pad"
          />
        </View>

        <View style={styles.switchRow}>
          <Switch
            value={form.registrerad}
            onValueChange={set('registrerad')}
            trackColor={{ true: colors.primary, false: colors.gray030 }}
            thumbColor={colors.white}
            activeThumbColor={colors.white}
            accessibilityLabel="Gården är registrerad"
          />
          <Text style={text.label}>
            Gården är registrerad {form.registrerad ? '(ja)' : '(nej: skickas som gard = null, R1)'}
          </Text>
        </View>

        {form.registrerad && (
          <View style={styles.row}>
            <Field
              label="Registreringsdatum"
              hint="registrerad_datum"
              value={form.registrerad_datum}
              onChangeText={set('registrerad_datum')}
              error={errors.registrerad_datum}
              placeholder="2012-05-14"
            />
            <Field label="Ekologisk från" hint="eko_fran, valfritt" value={form.eko_fran} onChangeText={set('eko_fran')} error={errors.eko_fran} />
            <Field label="Ekologisk till" hint="eko_till, valfritt" value={form.eko_till} onChangeText={set('eko_till')} error={errors.eko_till} />
          </View>
        )}

        <Text style={text.h3}>Djur</Text>
        <View style={styles.row}>
          {DJURSLAG.map(({ kod, label, de }) => (
            <Field
              key={kod}
              label={label}
              hint={`${kod}, ${String(de).replace('.', ',')} DE per djur`}
              value={form[kod]}
              onChangeText={set(kod)}
              error={errors[kod]}
              keyboardType="number-pad"
            />
          ))}
        </View>

        <View style={styles.buttons}>
          <Button title={state.status === 'loading' ? 'Beräknar…' : 'Beräkna'} variant="primary" onPress={calculate} disabled={state.status === 'loading'} />
          <Button title="Fyll i räkneexemplet" onPress={() => reset(WORKED_EXAMPLE)} />
          <Button title="Rensa" onPress={() => reset(EMPTY)} />
        </View>
      </Section>

      {state.status === 'invalid' && (
        <Banner kind="error" title="Servern kunde inte läsa ansökan (422)">
          {state.other.length ? state.other.join('\n') : 'Se meddelandena vid fälten.'}
        </Banner>
      )}
      {state.status === 'error' && <ErrorBox title="Beräkningen misslyckades" error={state.error} onRetry={calculate} />}
      {state.status === 'done' && <Result result={state.result} />}
    </View>
  );
}

function Result({ result }) {
  return (
    <Section title="Beslut">
      <View style={styles.resultHead}>
        <DecisionBadge beslut={result.beslut} large />
        <Text style={styles.amount}>{kr(result.belopp_kr)}</Text>
      </View>
      <Text style={text.body}>
        Utbetalning: {result.utbetalning ? `${kr(result.utbetalning.belopp_kr)} den ${date(result.utbetalning.utbetald_datum)}` : 'ingen'}
      </Text>
      <Text style={text.h3}>Orsaker</Text>
      <ReasonList koder={result.koder} />
      <Text style={text.h3}>Beräkning</Text>
      <TraceTable berakning={result.berakning} />
      <Text style={[text.small, styles.muted]}>
        ansokan_id {result.ansokan_id} · orsak "{result.orsak}"
      </Text>
    </Section>
  );
}

const styles = StyleSheet.create({
  screen: { gap: space.s110 },
  row: { flexDirection: 'row', flexWrap: 'wrap', gap: space.s100 },
  switchRow: { flexDirection: 'row', alignItems: 'center', gap: space.s080 },
  buttons: { flexDirection: 'row', flexWrap: 'wrap', gap: space.s090, marginTop: space.s080 },
  resultHead: { flexDirection: 'row', alignItems: 'center', flexWrap: 'wrap', gap: space.s100 },
  amount: { fontFamily: font.family, fontSize: font.size140, fontWeight: font.heavy, color: colors.primaryText },
  muted: { color: colors.gray060 },
});
