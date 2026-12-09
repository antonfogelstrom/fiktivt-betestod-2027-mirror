# Data model

Seven tables, stored in PostgreSQL. Six of them also exist as CSVs in `data/` (UTF-8,
comma-separated, header row): the test-data generator writes them, the workshop asks for
them, and they seed the database. The seventh, `berakning`, is engine output only and has
no CSV in `data/`. Dates are ISO (`YYYY-MM-DD`). Table and field names stay Swedish, as in
the source.
The source gives fields and relationships. **The types and constraints below are our own
assumptions.** `db/schema.sql` implements this model. Until issue #7 is merged, it lacks the
`berakning` table and every constraint below except `djur.djurslag`, `beslut.beslut` and the
two `utbetalning` CHECKs.

```
sokande 1──n gard 1──n ansokan 1──n djur
                          │
                          1──1 beslut 1──0..1 utbetalning
                          │
                          1──1 berakning
```

`berakning.sokande_id` also refers to `sokande`.

## sokande (applicant)

| Field | Type | Note |
|---|---|---|
| `sokande_id` | text, PK | Format `S-0001` |
| `namn` | text | Fictional |
| `lan` | text | One of Sweden's 21 counties (see below) |

Constraints:

- `lan`: `CHECK (lan IN (…))` with the 21 counties [below](#counties-21), spelled exactly as there.

## gard (farm)

| Field | Type | Note |
|---|---|---|
| `gardsnummer` | text, PK | Format `FG-12345` (D-01) |
| `sokande_id` | text, FK → sokande | |
| `lan` | text | The farm's county |
| `registrerad_datum` | date | R1, D-02 |
| `eko_fran` | date, nullable | Empty = not organic |
| `eko_till` | date, nullable | Empty with `eko_fran` set = ongoing (D-10) |

Constraints:

- `gardsnummer`: `CHECK (gardsnummer ~ '^FG-[0-9]{5}$')` (D-01, ASCII digits only). A
  malformed farm number can therefore only appear in `ansokan`.
- `lan`: the same county CHECK as `sokande.lan`.
- `CONSTRAINT gard_eko_till_utan_fran CHECK (eko_till IS NULL OR eko_fran IS NOT NULL)`: an
  end date needs a start date.
- `eko_till` earlier than `eko_fran` is allowed on purpose (a data-quality anomaly for BI).
  D-10 never counts such a farm as organic.

## ansokan (application)

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, PK | Format `A-0001` |
| `gardsnummer` | text | Not a hard FK: test data contains malformed farm numbers |
| `inkommen_datum` | date, nullable | R2 |
| `betesmark_ha` | numeric, nullable | Can be negative, 0 or missing in the test data |

No CHECK constraints, on purpose: invalid application data must be storable, so that the
engine can reject it with `DATA:<field>` (D-14, D-17, D-19).

## djur (animals)

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, FK → ansokan | |
| `djurslag` | `NOT_OVER_6M` \| `NOT_UNDER_6M` \| `FAR_GET` | DE factors in [rules.md](rules.md) |
| `antal` | integer | `>= 0` |

Constraints:

- `djurslag`: `CHECK (djurslag IN ('NOT_OVER_6M', 'NOT_UNDER_6M', 'FAR_GET'))` (D-19).
- `antal`: `CHECK (antal >= 0)` (D-19).
- Several rows with the same `djurslag` on one application are allowed. They are added
  together (D-19).

## beslut (decision)

Empty (header only) until the engine has run.

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, PK/FK → ansokan | 1–1 |
| `beslut` | `BEVILJAD` \| `DELVIS` \| `AVSLAG` | D-15 |
| `belopp_kr` | integer | 0 when rejected, otherwise `>= 500` (D-11, D-20) |
| `orsak` | text, not null, default `''` | Rule codes (D-16, D-21); `''` for a full `BEVILJAD` |

Constraints:

- `beslut`: `CHECK (beslut IN ('BEVILJAD', 'DELVIS', 'AVSLAG'))` (D-15).
- `belopp_kr`: `CHECK (belopp_kr = 0 OR belopp_kr >= 500)` (R9, D-11).
- `orsak`: `NOT NULL DEFAULT ''`.
- `CONSTRAINT beslut_avslag_noll CHECK ((beslut = 'AVSLAG') = (belopp_kr = 0))`: rejected
  exactly when the amount is 0 (D-11, D-15).
- `CONSTRAINT beslut_beviljad_tom CHECK ((beslut = 'BEVILJAD') = (orsak = ''))`: the reason is
  empty exactly for a full `BEVILJAD` (D-16, D-21).
- `CONSTRAINT beslut_orsak_format CHECK (orsak = '' OR (orsak || ';') ~ '^(DATA:inkommen_datum;(DATA:betesmark_ha;)?|DATA:betesmark_ha;|R1;|R7;|R2;|R3;|(R5;)?(R2:-([1-9]|1[0-6])%;)?(R6;)?(R9;)?)$')`
  (D-14, D-19, D-21). In words, `orsak` is one of:
  - `''`;
  - a step 1 rejection: `DATA:inkommen_datum`, `DATA:betesmark_ha`,
    `DATA:inkommen_datum;DATA:betesmark_ha`, `R1`, `R7`, `R2` or `R3`;
  - for an application that passed step 1: one or more of `R5`, `R2:-N%` (N = 1–16), `R6`
    and `R9`, each at most once and in this order, joined with `;`.

## utbetalning (payout)

Empty (header only) until the engine has run.

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, FK → beslut | 0..1 per decision |
| `utbetald_datum` | date | `<= 2027-12-20` (D-12) |
| `belopp_kr` | integer | `>= 500` |

Constraints:

- `utbetald_datum`: `CHECK (utbetald_datum <= '2027-12-20')` (R9, D-12).
- `belopp_kr`: `CHECK (belopp_kr >= 500)` (R9, D-11).

## berakning (calculation trace)

No CSV in `data/`. Empty until the engine has run; then one row per `ansokan`. It holds the
intermediate values behind each decision, so BI can put a kr value on the effect of each
rule. The decision itself (`beslut`, `belopp_kr`, `orsak`) is only in `beslut`. A field is
`NULL` when the application was rejected before the step that sets it. "Step" means the order
of calculation in [rules.md](rules.md). The fields are listed in the table's column order.

| Field | Type | Note | `NULL` when |
|---|---|---|---|
| `ansokan_id` | text, PK/FK → ansokan | 1–1 | never |
| `sokande_id` | text, FK → sokande, nullable | `gard.sokande_id` of the farm with the application's `gardsnummer`, whatever the decision | no farm has that `gardsnummer` |
| `avslag_steg` | text, nullable | The check that rejected the application: `DATA`, `R1`, `R7`, `R2`, `R3` or `R9` | not rejected |
| `forseningsdagar` | integer, nullable | Late working days (R2, D-03); 0 inside the window | rejected at `DATA`, `R1`, `R7` or `R2` |
| `de_totalt` | numeric, nullable | Σ DE factor × `antal` (R3, D-05, D-19); 0 without animals | rejected at `DATA`, `R1`, `R7` or `R2` |
| `stodberattigad_areal_ha` | numeric, nullable | Eligible area `min(betesmark_ha, 5 × de_totalt)` (R5, D-07, D-22). Not rounded | rejected in step 1 |
| `belopp_utan_r5` | numeric, nullable | The R4 tiers applied to `betesmark_ha`: the base amount if R5 did not exist. R5 counts exactly when `grundbelopp < belopp_utan_r5` (D-23) | rejected in step 1 |
| `grundbelopp` | numeric, nullable | The R4 tiers applied to `stodberattigad_areal_ha`: the step 3 base amount. Not rounded | rejected in step 1 |
| `eko` | boolean, nullable | R8 applies (D-10) | rejected in step 1 |
| `belopp_fore_tak_kr` | integer, nullable | The application's own amount after rounding (step 6), before the cap (R6) | rejected in step 1 |

"Rejected in step 1" means `avslag_steg` is `DATA`, `R1`, `R7`, `R2` or `R3`. An application
rejected under R9 has every field filled.

Constraints:

- `avslag_steg`: `CHECK (avslag_steg IN ('DATA', 'R1', 'R7', 'R2', 'R3', 'R9'))`.
- `forseningsdagar`: `CHECK (forseningsdagar BETWEEN 0 AND 16)` (D-03).
- `belopp_fore_tak_kr`: `CHECK (belopp_fore_tak_kr >= 0)`.

## Counties (21)

Stockholm, Uppsala, Södermanland, Östergötland, Jönköping, Kronoberg, Kalmar,
Gotland, Blekinge, Skåne, Halland, Västra Götaland, Värmland, Örebro,
Västmanland, Dalarna, Gävleborg, Västernorrland, Jämtland, Västerbotten, Norrbotten.
