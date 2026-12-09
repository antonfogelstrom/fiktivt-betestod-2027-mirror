// Thrown by src/api.js. status 0 = no response (network error or timeout).
// For a 422, `detail` is FastAPI's list of {loc, msg}.
export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

// FastAPI/Pydantic validation messages are English; the UI is Swedish. Translate by the stable
// error `type` (not the English `msg`), using `ctx` for limits. Unknown types get a generic text.
// Pydantic lists allowed values as "'a', 'b' or 'c'"; the last separator is English.
function tillatna(c) {
  const expected = (c?.expected ?? '').replace(/ or (?=[^ ]+$)/, ' eller ');
  return expected ? `Ogiltigt värde. Tillåtna värden: ${expected}.` : 'Ogiltigt värde.';
}

const VALIDATION = {
  missing: () => 'Värdet saknas.',
  date_parsing: () => 'Ange ett giltigt datum (ÅÅÅÅ-MM-DD).',
  date_from_datetime_parsing: () => 'Ange ett giltigt datum (ÅÅÅÅ-MM-DD).',
  date_from_datetime_inexact: () => 'Ange ett datum utan klockslag (ÅÅÅÅ-MM-DD).',
  date_type: () => 'Ange ett giltigt datum (ÅÅÅÅ-MM-DD).',
  int_parsing: () => 'Ange ett heltal.',
  int_type: () => 'Ange ett heltal.',
  int_from_float: () => 'Ange ett heltal, utan decimaler.',
  float_parsing: () => 'Ange ett tal.',
  float_type: () => 'Ange ett tal.',
  finite_number: () => 'Ange ett ändligt tal.',
  greater_than_equal: (c) => `Måste vara minst ${c?.ge}.`,
  greater_than: (c) => `Måste vara större än ${c?.gt}.`,
  less_than_equal: (c) => `Får vara högst ${c?.le}.`,
  less_than: (c) => `Måste vara mindre än ${c?.lt}.`,
  string_type: () => 'Ange text.',
  string_too_long: (c) => `För lång text (högst ${c?.max_length} tecken).`,
  too_long: (c) => `För många rader (högst ${c?.max_length}).`,
  enum: (c) => tillatna(c),
  literal_error: (c) => tillatna(c),
  json_invalid: () => 'Anropet var inte giltig JSON.',
};

export function valideringstext(d) {
  const t = VALIDATION[d?.type];
  return t ? t(d.ctx) : 'Ogiltigt värde.';
}
