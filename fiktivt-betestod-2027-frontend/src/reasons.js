// Plain-Swedish explanations (the UI is in Swedish) of the reason codes in `koder` / `orsak` (spec 3.4, 7.7),
// paraphrased from docs/rules.md and docs/decision-log.md. Everything is fictional.
const TEXTS = {
  'DATA:inkommen_datum': 'Inkommet datum saknas (D-14).',
  'DATA:betesmark_ha': 'Betesmarkens areal saknas, är noll eller negativ (D-14, D-17).',
  R1: 'Gården är inte stödberättigad: ogiltigt eller okänt gårdsnummer, eller registrerad den 1 januari 2027 eller senare.',
  R7: 'Ersatt av en senare ansökan för samma gård.',
  R2: 'Inkommen utanför 1 mars – 10 maj 2027.',
  R3: 'Färre än 5 djurenheter.',
  R5: 'För få djur för arealen (under 0,2 djurenheter per ha): stöd betalas bara för DE / 0,2 ha.',
  R6: 'Sänkt av taket på 80 000 kr per sökande.',
  R9: 'Belopp under 500 kr betalas inte ut.',
};

const LATE = /^R2:-(\d+)%$/;

export function explain(kod) {
  if (TEXTS[kod]) return TEXTS[kod];
  const late = LATE.exec(kod);
  if (late) {
    const n = Number(late[1]);
    return `Sen: ${n} arbetsdag${n === 1 ? '' : 'ar'} efter 15 april, så beloppet sänks med ${n} %.`;
  }
  if (kod === 'R2:-%') return 'Sen: inkommen efter 15 april, så beloppet sänks med 1 % per arbetsdag.';
  return kod;
}

// "R5;R2:-3%" -> ["R5", "R2:-3%"]
export function splitOrsak(orsak) {
  return orsak ? orsak.split(';') : [];
}
