// The calculation trace (`berakning`, spec 2.4 / 6.4). Null fields are shown as "–".
import { ha, kr, num, yesNo } from '../format';
import KeyValueTable from './KeyValueTable';

export default function TraceTable({ berakning }) {
  const b = berakning ?? {};
  return (
    <KeyValueTable
      rows={[
        ['Rejected at step', b.avslag_steg ?? '–'],
        ['Livestock units (DE, R3)', num(b.de_totalt)],
        ['Eligible area (R5)', ha(b.stodberattigad_areal_ha)],
        ['R4 amount without R5', kr(b.belopp_utan_r5)],
        ['Base amount (R4)', kr(b.grundbelopp)],
        ['Organic (R8)', yesNo(b.eko)],
        ['Late working days (R2)', b.forseningsdagar ?? '–'],
        ['Amount before cap (R6)', kr(b.belopp_fore_tak_kr)],
      ]}
    />
  );
}
