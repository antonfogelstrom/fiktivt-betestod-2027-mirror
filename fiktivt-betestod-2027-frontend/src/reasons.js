// Plain-English explanations of the reason codes in `koder` / `orsak` (spec 3.4, 7.7),
// paraphrased from docs/rules.md and docs/decision-log.md. Everything is fictional.
const TEXTS = {
  'DATA:inkommen_datum': 'The date received is missing (D-14).',
  'DATA:betesmark_ha': 'The pasture area is missing, zero or negative (D-14, D-17).',
  R1: 'The farm is not eligible: invalid or unknown farm number, or registered on or after 1 January 2027.',
  R7: 'Replaced by a later application for the same farm.',
  R2: 'Received outside 1 March – 10 May 2027.',
  R3: 'Fewer than 5 livestock units.',
  R5: 'Too few animals for the area (under 0.2 livestock units per ha): support is paid for DE / 0.2 ha only.',
  R6: 'Reduced by the 80,000 kr cap per applicant.',
  R9: 'Amounts under 500 kr are not paid.',
};

const LATE = /^R2:-(\d+)%$/;

export function explain(kod) {
  if (TEXTS[kod]) return TEXTS[kod];
  const late = LATE.exec(kod);
  if (late) {
    const n = Number(late[1]);
    return `Late: ${n} working day${n === 1 ? '' : 's'} after 15 April, so the amount is reduced by ${n}%.`;
  }
  if (kod === 'R2:-%') return 'Late: received after 15 April, so the amount is reduced by 1% per working day.';
  return kod;
}

// "R5;R2:-3%" -> ["R5", "R2:-3%"]
export function splitOrsak(orsak) {
  return orsak ? orsak.split(';') : [];
}
