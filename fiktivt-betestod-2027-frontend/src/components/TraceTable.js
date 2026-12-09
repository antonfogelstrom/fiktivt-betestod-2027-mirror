// The calculation trace (`berakning`, spec 2.4 / 6.4). Null fields are shown as "–".
import { ha, kr, num, yesNo } from '../format';
import KeyValueTable from './KeyValueTable';

export default function TraceTable({ berakning }) {
  const b = berakning ?? {};
  return (
    <KeyValueTable
      rows={[
        ['Avslag i steg', b.avslag_steg ?? '–'],
        ['Djurenheter (DE, R3)', num(b.de_totalt)],
        ['Stödberättigad areal (R5)', ha(b.stodberattigad_areal_ha)],
        ['R4-belopp utan R5', kr(b.belopp_utan_r5)],
        ['Grundbelopp (R4)', kr(b.grundbelopp)],
        ['Ekologisk (R8)', yesNo(b.eko)],
        ['Försenade arbetsdagar (R2)', b.forseningsdagar ?? '–'],
        ['Belopp före tak (R6)', kr(b.belopp_fore_tak_kr)],
      ]}
    />
  );
}
