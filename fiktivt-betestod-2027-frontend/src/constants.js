// Domain values stay Swedish; UI labels are English (CLAUDE.md).

// The 21 counties, spelled and ordered as in docs/data-model.md.
export const LAN = [
  'Stockholm',
  'Uppsala',
  'Södermanland',
  'Östergötland',
  'Jönköping',
  'Kronoberg',
  'Kalmar',
  'Gotland',
  'Blekinge',
  'Skåne',
  'Halland',
  'Västra Götaland',
  'Värmland',
  'Örebro',
  'Västmanland',
  'Dalarna',
  'Gävleborg',
  'Västernorrland',
  'Jämtland',
  'Västerbotten',
  'Norrbotten',
];

export const BESLUT = ['BEVILJAD', 'DELVIS', 'AVSLAG'];

// `djurslag` with livestock units per animal (docs/rules.md, D-05).
export const DJURSLAG = [
  { kod: 'NOT_OVER_6M', label: 'Cattle over 6 months', de: 1.0 },
  { kod: 'NOT_UNDER_6M', label: 'Cattle under 6 months', de: 0.4 },
  { kod: 'FAR_GET', label: 'Sheep and goats', de: 0.15 },
];

export function djurLabel(kod) {
  return DJURSLAG.find((d) => d.kod === kod)?.label ?? kod;
}

// Filter values for GET /beslut?orsak= (prefix match, spec 6.3).
export const ORSAK_FILTER = ['DATA', 'R1', 'R2', 'R3', 'R5', 'R6', 'R7', 'R9'];

export const PAGE_SIZE = 50;
