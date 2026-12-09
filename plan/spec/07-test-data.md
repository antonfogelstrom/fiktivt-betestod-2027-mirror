# Spec #7: Test data, schema and loader

> Everything here is fictional. This file is part of the
> [build specification](../spec.md), which holds the precedence rules,
> the departures from the plan, the dependency direction and the open points shared by all issues.
>
> **Issue:** [#7](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/7) · **Depends on:** #6
> **Sections:** 4.2, 4.3, 5. They keep their numbers from the single-file spec,
> so a reference such as "3.4" points to one place in the whole specification.

## Files

`NEW` = to create, `CHG` = to change.

```
data/
  sokande.csv … utbetalning.csv                        CHG #7   (regenerated)
  README.md                                            NEW #7   (generated answer key, 5.2)
fiktivt-betestod-2027-backend/
  db/schema.sql                                        CHG #7   (constraints, berakning)
  scripts/generate_data.py                             CHG #7
  scripts/load_data.py                                 CHG #7   (unchanged logic; see 4.3)
```

---

## 4. Storage and scripts: schema and loader

Sections 4.1, 4.4 and 4.5 (CSV conversion, `database.py`, `run_engine.py`) are in
[08-engine.md](08-engine.md#4-storage-and-scripts-csv-database-and-run_enginepy).

### 4.2 Schema changes (`db/schema.sql`)

`tests/test_data.py::test_schema_columns_match_csv_headers` takes the first word of every line
inside `CREATE TABLE`. Therefore:

- every column definition MUST stay on **one line**;
- table-level constraints go on their own lines starting with `CONSTRAINT`;
- the test is changed to skip lines that start with `CONSTRAINT`.

| Table | Change |
|---|---|
| (top) | `DROP TABLE IF EXISTS berakning, utbetalning, beslut, djur, ansokan, gard, sokande CASCADE;` |
| `sokande` | `lan` gets `CHECK (lan IN (…21 counties…))` |
| `gard` | `gardsnummer` gets `CHECK (gardsnummer ~ '^FG-[0-9]{5}$')` (D-01); `lan` gets the county CHECK; new line `CONSTRAINT gard_eko_till_utan_fran CHECK (eko_till IS NULL OR eko_fran IS NOT NULL)` |
| `ansokan` | **No change.** It stays loose on purpose (D-14 data lives here). |
| `djur` | `antal integer NOT NULL CHECK (antal >= 0)` (D-19) |
| `beslut` | `belopp_kr integer NOT NULL CHECK (belopp_kr = 0 OR belopp_kr >= 500)`; `orsak text NOT NULL DEFAULT ''`; `CONSTRAINT beslut_avslag_noll CHECK ((beslut = 'AVSLAG') = (belopp_kr = 0))`; `CONSTRAINT beslut_orsak_format CHECK (orsak ~ '<grammar from 3.4 as a POSIX regex>')` (grammar: [3.4](08-engine.md#34-reason-codes-koder--orsak)); `CONSTRAINT beslut_beviljad_tom CHECK ((beslut = 'BEVILJAD') = (orsak = ''))` |
| `utbetalning` | No change (its CHECKs exist) |
| `berakning` (NEW, C-1) | the columns below |

| `berakning` column | Type | Constraint |
|---|---|---|
| `ansokan_id` | `text` | `PRIMARY KEY REFERENCES ansokan` |
| `sokande_id` | `text` | `REFERENCES sokande` (nullable) |
| `avslag_steg` | `text` | `CHECK (avslag_steg IN ('DATA','R1','R7','R2','R3','R9'))` (nullable) |
| `forseningsdagar` | `integer` | `CHECK (forseningsdagar BETWEEN 0 AND 16)` |
| `de_totalt` | `numeric` | |
| `stodberattigad_areal_ha` | `numeric` | |
| `belopp_utan_r5` | `numeric` | |
| `grundbelopp` | `numeric` | |
| `eko` | `boolean` | |
| `belopp_fore_tak_kr` | `integer` | `CHECK (belopp_fore_tak_kr >= 0)` |

`berakning` has no CSV in `data/`, so it is not in `HEADERS`, and `load_data.py` only creates it
empty. The decision itself stays in `beslut` (no duplicate columns). `docs/data-model.md` gets
this table and the new constraints (issue #6).

The 21-county CHECK is a real constraint on the generated data. The generator already uses
exactly those names, which a test checks.

### 4.3 `scripts/load_data.py`

No change in logic. It still loads the six CSVs in FK order, by explicit name, so
`data/edge_cases.csv` and `data/README.md` are ignored. `schema.sql` now also creates the
empty `berakning` table.

---

## 5. Test data changes

> **As built (issue #7, 2026-12-09).** This section was written against the #4 generator.
> Before #7 was built, #19 replaced that generator with one that holds the Phase 1 brief:
> exactly 400 `sokande`, 550 `gard` and 600 `ansokan`, 90 counted problems (`PROBLEMS`) and
> 510 correct applications (85%). The team decided:
>
> - **N1–N11 are absorbed, not appended.** They take the place of normal and random problem
>   cases, so the volumes and every `PROBLEMS` count stay the same. A new case with a problem
>   counts towards it. N3 and N4 are among the 8 late applications. N5's 05-12 application is
>   among the 4 after 10 May, and N6's undated one among the 3 missing dates. N7 and N9 are
>   among the 8 with low density. N5's and N6's second applications are among the 30
>   duplicates. N2 is one of the 8 cap applicants.
> - **Zero area:** the problem "negative betesmark_ha" is now "zero or negative
>   betesmark_ha (D-14, D-17)": 3 = 2 negative + N1, which matches DQ-03.
>
> Names: there is no `add_edge_cases()` or `edge_farm()`. The new cases are the `NEW_CASES`
> table in `scripts/generate_data.py`, each on its own applicant, and `normal_date()` is
> `window_date()`. Besides N1–N11, the answer key lists the boundary cases (`B01`–`B21`), the
> problem categories (`P01`–`P10`) and the cap applicants (`C01`). N1–N11 are checked in their
> own test, `test_new_cases_are_present`.
>
> Since #19, these rows of 5.4 are no longer fixed cases in the seed data: the malformed
> numbers and `FG-00001` (now 20 random typos of real farm numbers, so no valid number is
> missing from `gard`), 4.9 DE, the 20 ha `STANDARD_HERD` applications received 04-16, 05-06,
> 05-07 and 05-10 (those dates now carry random areas and herds, and 05-07 is N4), the 3 × 70 ha
> and 2 × 70 ha applicants (now random cap applicants with 45–70 ha per farm), the 03-10/04-01
> and 03-25 duplicates (now random), organic 40 ha received 04-22, and 60 ha with 6 DE.
> `data/README.md` is the authoritative list of the cases in the data.

### 5.1 New cases in `Generator.add_edge_cases()`

They are appended **after** the existing cases. Adding them changes the random sequence and the
shuffle, so **every CSV is regenerated and `ansokan_id`s change**. No test or report may hardcode
a seed `ansokan_id`; find cases by their attributes. Each new case uses a fresh applicant via
`edge_farm()` unless the row says "same applicant" or "same farm".

| # | Case | Call (in generator terms) | Expected result | Rules |
|---|---|---|---|---|
| N1 | Zero area | 20 → **0** ha, `normal_date()`, `STANDARD_HERD` | AVSLAG, `DATA:betesmark_ha` | D-17 |
| N2 | Cap with an under-500 application in the middle (same applicant, 3 farms) | 82 ha `BIG_HERD` on 03-05; 0.3 ha `STANDARD_HERD` on 03-06; 30 ha `STANDARD_HERD` on 03-07 | 79,200 BEVILJAD; 0 AVSLAG `R9`; **800** DELVIS `R6` | D-08, D-20 |
| N3 | Rounding trap | `eko_fran=2020-01-01`, received 2027-04-29, 20.25 ha, `[("NOT_OVER_6M", 5)]` | DELVIS **25,151**, `R2:-10%` | D-22 |
| N4 | Rounding before R9 | 2027-05-07, 0.49 ha, `[("NOT_OVER_6M", 5)]` | DELVIS 500, `R2:-15%` | D-13, R9 |
| N5 | Later application too late (same farm) | 04-02, 20 ha; and 05-12, 20 ha, both `STANDARD_HERD` | AVSLAG `R7`; AVSLAG `R2` | D-18 |
| N6 | Later application without a date (same farm) | 04-02, 20 ha; and no date, 20 ha | BEVILJAD 24,000; AVSLAG `DATA:inkommen_datum` | D-18 |
| N7 | Density limit that doesn't change the amount | 150 ha, `[("NOT_OVER_6M", 24)]` | DELVIS 80,000, `R6` (no `R5`) | D-23 |
| N8 | Two rows of one animal type | 20 ha, `[("NOT_OVER_6M", 10), ("NOT_OVER_6M", 15)]` | BEVILJAD 24,000 | D-19 |
| N9 | Area outlier | 2,500 ha, `BIG_HERD` | DELVIS 80,000, `R6` | data quality |
| N10 | Organic end date before start date | `eko_fran=2026-06-01`, `eko_till=2025-01-01`, 20 ha | BEVILJAD 24,000 (not organic) | data quality, D-10 |
| N11 | Applicant without farms | `self.applicant()` only | — | data quality |

Note: N10 breaks the new `gard_eko_till_utan_fran` constraint? It does not: `eko_fran` is set.
It is deliberately inconsistent (`eko_till < eko_fran`) and is found by BI check [DQ-13](12-bi.md#92-data-quality-checks).
The constraint only forbids `eko_till` without `eko_fran`.

### 5.2 Generated answer key (`data/README.md`)

- Every `add_edge_cases()` block registers itself with
  `self.tag(id, beskrivning, regel, dq)`, where `dq` is the BI check that must find it
  (`DQ-nn`), or `"engine"` if only the engine sees it.
- `generate()` also writes `data/README.md`:
  1. a short intro (what the files are, the CSV conventions, a warning about Excel with Swedish settings);
  2. a table `| ID | Case | Rules | Rows | Found by |`, one row per tag, in tag order.
- A new `build(seed) -> tuple[tables, manifest]` holds the logic. `generate()` keeps its
  signature and return value, so existing tests keep working.
- The determinism test also compares `data/README.md`.

### 5.3 Test changes (`tests/test_data.py`)

| Test | Change |
|---|---|
| `test_generator_is_deterministic_and_matches_committed_csvs` | Also compares `README.md` |
| `test_schema_columns_match_csv_headers` | Skips lines starting with `CONSTRAINT` |
| `test_edge_cases_are_present` | Adds N1–N11 (by attributes) |
| NEW `test_counties_are_the_21` | Every `lan` value is in `LAN` |
| NEW `test_manifest_counts_match_data` | Each manifest row count matches a query on the CSVs |

### 5.4 Expected outcomes of the existing seed cases (reference for #8, #11, #12)

Cross-checked with a throwaway script. Each case has its own applicant unless noted.
**20 ha `STANDARD_HERD`** (25 DE) is worth 24,000 kr before adjustments.

| Seed case | Expected |
|---|---|
| Worked example | BEVILJAD 36,000 |
| 5 malformed farm numbers, `FG-00001` | AVSLAG `R1` |
| Registered 2026-12-31 / 2027-01-01 | BEVILJAD 24,000 / AVSLAG `R1` |
| Received 02-28 / 03-01 / 04-15 | AVSLAG `R2` / BEVILJAD 24,000 / BEVILJAD 24,000 |
| Received 04-16 / 05-06 / 05-07 / 05-10 | DELVIS 23,760 `R2:-1%` / 20,640 `R2:-14%` / 20,400 `R2:-15%` / 20,160 `R2:-16%` |
| Received 05-11 | AVSLAG `R2` |
| 4.9 DE / 5.0 DE (8 × 0.4 + 12 × 0.15) | AVSLAG `R3` / BEVILJAD 24,000 |
| Zero animals | AVSLAG `R3` |
| 15 young cattle, 25 ha (6 DE) | BEVILJAD 30,000 |
| 50 / 50.1 / 100 / 140 ha with `BIG_HERD` | BEVILJAD 60,000 / BEVILJAD 60,060 / DELVIS 80,000 `R6` / DELVIS 80,000 `R6` |
| 60 ha, 6 DE / 25 ha, 5 DE | DELVIS 36,000 `R5` / BEVILJAD 30,000 |
| One applicant, 3 × 70 ha (03-05, 03-20, 04-10) | BEVILJAD 72,000; DELVIS 8,000 `R6`; AVSLAG `R6;R9` |
| One applicant, 2 × 70 ha on the same date | The lower `ansokan_id` gets BEVILJAD 72,000; the other DELVIS 8,000 `R6` |
| One farm, 03-10 (20 ha) and 04-01 (22 ha) | AVSLAG `R7`; BEVILJAD 26,400 |
| One farm, 2 applications on 03-25 | The lower `ansokan_id` gets AVSLAG `R7`; the higher BEVILJAD (24,000 for 20 ha, 28,800 for 24 ha) |
| Organic boundaries (20 ha) | 03-01 start: 27,600 · 03-02 start: 24,000 · ends 04-15: 27,600 · ends 04-14: 24,000; all BEVILJAD |
| Organic, 40 ha, received 04-22 | DELVIS 52,440, `R2:-5%` |
| 0.4 / 0.42 / 0.5 ha | AVSLAG `R9` / BEVILJAD 504 / BEVILJAD 600 |
| Area −5 / missing / date missing | AVSLAG `DATA:betesmark_ha` / `DATA:betesmark_ha` / `DATA:inkommen_datum` |

Normal applications are generated inside the window with R3 and R5 satisfied. Their outcome is
`BEVILJAD`, unless the organic supplement or two farms push an applicant over the cap (→ `R6`).

---

## Tests

This issue's rows of the test inventory ([section 11](../spec.md#11-test-inventory)).

| File | Covers | Needs DB | Issue |
|---|---|---|---|
| `test_data.py` | Generator, CSVs, schema columns, answer key (5.3) | no | #7 |
