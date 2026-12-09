// Dev-only fake API, on when EXPO_PUBLIC_API_MOCK=1. It serves the fixed test data set from
// spec 6.7 (A-0001 BEVILJAD, A-0002 DELVIS, A-0003 AVSLAG) so the screens can be built before #9.
// It is NOT an engine: POST /berakna only answers the manual-checklist cases it knows, and any other
// input gets a 501. Everything is fictional.
import { ApiError } from './errors';

const delay = (value, ms = 250) => new Promise((resolve) => setTimeout(() => resolve(value), ms));

const DJUR = [
  { djurslag: 'NOT_OVER_6M', antal: 20 },
  { djurslag: 'FAR_GET', antal: 10 },
];

// The worked example's trace (spec 3.3): 21.5 DE, 30 ha, R4 tier 36,000 kr, no organic bonus.
const FULL_TRACE = {
  avslag_steg: null,
  forseningsdagar: 0,
  de_totalt: 21.5,
  stodberattigad_areal_ha: 30,
  belopp_utan_r5: 36000,
  grundbelopp: 36000,
  eko: false,
  belopp_fore_tak_kr: 36000,
};

const EMPTY_TRACE = {
  avslag_steg: null,
  forseningsdagar: null,
  de_totalt: null,
  stodberattigad_areal_ha: null,
  belopp_utan_r5: null,
  grundbelopp: null,
  eko: null,
  belopp_fore_tak_kr: null,
};

const ANSOKAN = {
  'A-0001': {
    ansokan: { ansokan_id: 'A-0001', gardsnummer: 'FG-10001', inkommen_datum: '2027-04-02', betesmark_ha: 30 },
    gard: {
      gardsnummer: 'FG-10001',
      sokande_id: 'S-0001',
      lan: 'Kalmar',
      registrerad_datum: '2012-05-14',
      eko_fran: null,
      eko_till: null,
    },
    sokande: { sokande_id: 'S-0001', namn: 'Agnes Backlund', lan: 'Kalmar' },
    djur: DJUR,
    beslut: { beslut: 'BEVILJAD', belopp_kr: 36000, orsak: '', koder: [] },
    utbetalning: { utbetald_datum: '2027-12-20', belopp_kr: 36000 },
    berakning: FULL_TRACE,
  },
  // R2: received 2027-04-20, three working days after 15 April -> -3% (36,000 × 0.97).
  'A-0002': {
    ansokan: { ansokan_id: 'A-0002', gardsnummer: 'FG-10002', inkommen_datum: '2027-04-20', betesmark_ha: 30 },
    gard: {
      gardsnummer: 'FG-10002',
      sokande_id: 'S-0002',
      lan: 'Skåne',
      registrerad_datum: '2015-03-01',
      eko_fran: null,
      eko_till: null,
    },
    sokande: { sokande_id: 'S-0002', namn: 'Hugo Ekstrand', lan: 'Skåne' },
    djur: DJUR,
    beslut: { beslut: 'DELVIS', belopp_kr: 34920, orsak: 'R2:-3%', koder: ['R2:-3%'] },
    utbetalning: { utbetald_datum: '2027-12-20', belopp_kr: 34920 },
    berakning: { ...FULL_TRACE, forseningsdagar: 3, belopp_fore_tak_kr: 34920 },
  },
  // R1: malformed farm number, so no farm, applicant or county.
  'A-0003': {
    ansokan: { ansokan_id: 'A-0003', gardsnummer: 'FG-1234', inkommen_datum: '2027-04-02', betesmark_ha: 30 },
    gard: null,
    sokande: null,
    djur: DJUR,
    beslut: { beslut: 'AVSLAG', belopp_kr: 0, orsak: 'R1', koder: ['R1'] },
    utbetalning: null,
    berakning: { ...EMPTY_TRACE, avslag_steg: 'R1' },
  },
};

function rad(a) {
  return {
    ansokan_id: a.ansokan.ansokan_id,
    gardsnummer: a.ansokan.gardsnummer,
    sokande_id: a.sokande?.sokande_id ?? null,
    namn: a.sokande?.namn ?? null,
    lan: a.gard?.lan ?? null,
    beslut: a.beslut.beslut,
    belopp_kr: a.beslut.belopp_kr,
    orsak: a.beslut.orsak,
  };
}

export function health() {
  return delay({ status: 'ok' });
}

// Filter rules from spec 6.3: orsak matches a code `c` if c == p or c starts with p + ":".
export function listBeslut({ beslut, lan, orsak, limit = 50, offset = 0 } = {}) {
  const all = Object.values(ANSOKAN)
    .filter((a) => !beslut || a.beslut.beslut === beslut)
    .filter((a) => !lan || a.gard?.lan === lan)
    .filter((a) => !orsak || a.beslut.koder.some((c) => c === orsak || c.startsWith(`${orsak}:`)))
    .sort((x, y) => x.ansokan.ansokan_id.localeCompare(y.ansokan.ansokan_id));
  return delay({ total: all.length, limit, offset, items: all.slice(offset, offset + limit).map(rad) });
}

export function getAnsokan(id) {
  const a = ANSOKAN[id];
  if (!a) return delay(null).then(() => Promise.reject(new ApiError(404, 'ansokan not found')));
  return delay(a);
}

// The GET /statistik example from spec 6.7.
export function getStatistik() {
  return delay({
    antal_ansokningar: 3,
    per_beslut: [
      { beslut: 'BEVILJAD', antal: 1, belopp_kr: 36000 },
      { beslut: 'DELVIS', antal: 1, belopp_kr: 34920 },
      { beslut: 'AVSLAG', antal: 1, belopp_kr: 0 },
    ],
    antal_utbetalningar: 2,
    totalt_utbetalt_kr: 70920,
    per_lan: [
      { lan: 'Kalmar', antal: 1, beviljade: 1, belopp_kr: 36000 },
      { lan: 'Skåne', antal: 1, beviljade: 1, belopp_kr: 34920 },
      { lan: null, antal: 1, beviljade: 0, belopp_kr: 0 },
    ],
    per_orsak: [
      { kod: 'R1', antal: 1 },
      { kod: 'R2:-%', antal: 1 },
    ],
  });
}

function validDate(s) {
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return false;
  const d = new Date(`${s}T00:00:00Z`);
  return !Number.isNaN(d.getTime()) && d.toISOString().slice(0, 10) === s;
}

function avslag(id, koder, steg) {
  return delay({
    ansokan_id: id,
    beslut: 'AVSLAG',
    belopp_kr: 0,
    orsak: koder.join(';'),
    koder,
    utbetalning: null,
    berakning: { ...EMPTY_TRACE, avslag_steg: steg },
  });
}

// Structural checks give 422 like FastAPI would (D-19); business-invalid input is decided (D-14).
export function berakna(body) {
  const { ansokan = {}, gard = null, djur = [] } = body ?? {};
  const id = ansokan.ansokan_id ?? 'A-0000';

  const errors = [];
  const checkDate = (loc, value) => {
    if (value !== null && value !== undefined && !validDate(value)) {
      errors.push({ loc: ['body', ...loc], msg: 'Input should be a valid date', type: 'date_from_datetime_parsing' });
    }
  };
  checkDate(['ansokan', 'inkommen_datum'], ansokan.inkommen_datum);
  if (gard) {
    checkDate(['gard', 'registrerad_datum'], gard.registrerad_datum);
    checkDate(['gard', 'eko_fran'], gard.eko_fran);
    checkDate(['gard', 'eko_till'], gard.eko_till);
  }
  djur.forEach((d, i) => {
    if (!Number.isInteger(d.antal) || d.antal < 0) {
      errors.push({ loc: ['body', 'djur', i, 'antal'], msg: 'Input should be an integer ≥ 0', type: 'int_parsing' });
    }
  });
  if (errors.length) return delay(null).then(() => Promise.reject(new ApiError(422, errors)));

  // Step 1: DATA (D-14, D-17). Both codes can apply at once.
  const data = [];
  if (!ansokan.inkommen_datum) data.push('DATA:inkommen_datum');
  if (ansokan.betesmark_ha === null || ansokan.betesmark_ha === undefined || ansokan.betesmark_ha <= 0) {
    data.push('DATA:betesmark_ha');
  }
  if (data.length) return avslag(id, data, 'DATA');

  // Step 2: R1, the farm is not registered.
  if (!gard) return avslag(id, ['R1'], 'R1');

  // The worked example (rules.md): 30 ha, 20 cattle > 6 months + 10 sheep/goats -> 36,000 kr.
  const count = (kod) => djur.filter((d) => d.djurslag === kod).reduce((s, d) => s + d.antal, 0);
  const worked =
    ansokan.inkommen_datum === '2027-04-02' &&
    ansokan.betesmark_ha === 30 &&
    gard.registrerad_datum < '2027-01-01' &&
    !gard.eko_fran &&
    !gard.eko_till &&
    count('NOT_OVER_6M') === 20 &&
    count('FAR_GET') === 10 &&
    count('NOT_UNDER_6M') === 0;
  if (worked) {
    return delay({
      ansokan_id: id,
      beslut: 'BEVILJAD',
      belopp_kr: 36000,
      orsak: '',
      koder: [],
      utbetalning: { utbetald_datum: '2027-12-20', belopp_kr: 36000 },
      berakning: FULL_TRACE,
    });
  }

  return delay(null).then(() =>
    Promise.reject(
      new ApiError(501, 'Mock mode only knows the worked example, R1 and the DATA cases. Run the real API (#9) for this input.'),
    ),
  );
}
