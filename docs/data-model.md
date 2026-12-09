# Data model

Six tables, stored in PostgreSQL. The test-data generator also writes them as CSVs to
`data/` (UTF-8, comma-separated, header row), which the workshop asks for and which
seed the database. Dates are ISO (`YYYY-MM-DD`). Table and field names stay Swedish,
as in the source.
The source gives fields and relationships. **The types below are our own assumptions.**

```
sokande 1──n gard 1──n ansokan 1──n djur
                          │
                          1──1 beslut 1──0..1 utbetalning
```

## sokande (applicant)

| Field | Type | Note |
|---|---|---|
| `sokande_id` | text, PK | Format `S-0001` |
| `namn` | text | Fictional |
| `lan` | text | One of Sweden's 21 counties (see below) |

## gard (farm)

| Field | Type | Note |
|---|---|---|
| `gardsnummer` | text, PK | Format `FG-12345` (D-01) |
| `sokande_id` | text, FK → sokande | |
| `lan` | text | The farm's county |
| `registrerad_datum` | date | R1, D-02 |
| `eko_fran` | date, nullable | Empty = not organic |
| `eko_till` | date, nullable | Empty with `eko_fran` set = ongoing (D-10) |

## ansokan (application)

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, PK | Format `A-0001` (assumption) |
| `gardsnummer` | text | Not a hard FK: test data contains malformed farm numbers |
| `inkommen_datum` | date, nullable | R2 |
| `betesmark_ha` | numeric, nullable | Can be negative or missing in the test data |

## djur (animals)

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, FK → ansokan | |
| `djurslag` | `NOT_OVER_6M` \| `NOT_UNDER_6M` \| `FAR_GET` | DE factors in [rules.md](rules.md) |
| `antal` | integer | |

## beslut (decision)

Empty (header only) until the engine has run.

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, PK/FK → ansokan | 1–1 |
| `beslut` | `BEVILJAD` \| `DELVIS` \| `AVSLAG` | D-15 |
| `belopp_kr` | integer | 0 when rejected |
| `orsak` | text | Rule codes, D-16 |

## utbetalning (payout)

Empty (header only) until the engine has run.

| Field | Type | Note |
|---|---|---|
| `ansokan_id` | text, FK → beslut | 0..1 per decision |
| `utbetald_datum` | date | `<= 2027-12-20` (D-12) |
| `belopp_kr` | integer | `>= 500` |

## Counties (21)

Stockholm, Uppsala, Södermanland, Östergötland, Jönköping, Kronoberg, Kalmar,
Gotland, Blekinge, Skåne, Halland, Västra Götaland, Värmland, Örebro,
Västmanland, Dalarna, Gävleborg, Västernorrland, Jämtland, Västerbotten, Norrbotten.
