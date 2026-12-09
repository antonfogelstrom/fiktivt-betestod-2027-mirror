// Display formatting. Money is always an integer in kr (spec 6.5).
const krFormat = new Intl.NumberFormat('sv-SE', { maximumFractionDigits: 0 });
const numFormat = new Intl.NumberFormat('sv-SE', { maximumFractionDigits: 2 });

// 36000 -> "36 000 kr" (sv-SE groups with a non-breaking space)
export function kr(n) {
  if (n === null || n === undefined) return '–';
  return `${krFormat.format(n)} kr`;
}

// 30 -> "30 ha", 20.25 -> "20,25 ha"
export function ha(x) {
  if (x === null || x === undefined) return '–';
  return `${numFormat.format(x)} ha`;
}

// A plain number with up to two decimals, Swedish style ("21,5").
export function num(x) {
  if (x === null || x === undefined) return '–';
  return numFormat.format(x);
}

// Dates arrive as ISO "YYYY-MM-DD" and are shown as-is.
export function date(s) {
  return s || '–';
}

export function yesNo(b) {
  if (b === null || b === undefined) return '–';
  return b ? 'Ja' : 'Nej';
}
