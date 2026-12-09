# Spec #8: Engine `berakna_stod`, storage and `run_engine.py`

> Everything here is fictional. This file is part of the
> [build specification](../spec.md), which holds the precedence rules,
> the departures from the plan, the dependency direction and the open points shared by all issues.
>
> **Issue:** [#8](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/8) · **Depends on:** #6
> **Sections:** 2, 3, 4.1, 4.4, 4.5. They keep their numbers from the single-file spec,
> so a reference such as "3.4" points to one place in the whole specification.

## Files

`NEW` = to create, `CHG` = to change.

```
.gitignore                                             CHG #8   (+ data/resultat/)
data/
  resultat/                                            git-ignored output of run_engine.py --source csv
fiktivt-betestod-2027-backend/
  app/engine/__init__.py                               NEW #8   (exports)
  app/engine/domain.py                                 NEW #8
  app/engine/rules.py                                  NEW #8
  app/engine/workdays.py                               NEW #8
  app/engine/calculate.py                              NEW #8
  app/storage/__init__.py                              NEW #8
  app/storage/csv_files.py                             NEW #8
  app/storage/database.py                              NEW #8
  scripts/run_engine.py                                NEW #8
```

---

## 2. Domain model

File: `app/engine/domain.py`. All records are `@dataclass(frozen=True, slots=True)`.
Field names are the Swedish names from data-model.md.

### 2.1 Enumerations (`enum.StrEnum`)

| Name | Values |
|---|---|
| `Djurslag` | `NOT_OVER_6M`, `NOT_UNDER_6M`, `FAR_GET` |
| `BeslutTyp` | `BEVILJAD`, `DELVIS`, `AVSLAG` |
| `AvslagSteg` | `DATA`, `R1`, `R7`, `R2`, `R3`, `R9` (the step that rejected an application) |

`LAN`: a tuple of the 21 county names, exactly as in data-model.md and in the order listed there.

### 2.2 Input records

| Record | Fields (type) | Constructor checks (raise `ValueError`) |
|---|---|---|
| `Sokande` | `sokande_id: str`, `namn: str`, `lan: str` | — |
| `Gard` | `gardsnummer: str`, `sokande_id: str`, `lan: str`, `registrerad_datum: date`, `eko_fran: date \| None`, `eko_till: date \| None` | `sokande_id` is not empty |
| `Ansokan` | `ansokan_id: str`, `gardsnummer: str`, `inkommen_datum: date \| None`, `betesmark_ha: Decimal \| None` | `betesmark_ha` is a `Decimal` (never `float`) or `None` |
| `Djur` | `ansokan_id: str`, `djurslag: Djurslag`, `antal: int` | `antal` is an `int` (not `bool`) and `>= 0` (D-19) |

### 2.3 `Dataset`

`Dataset(sokande: tuple[Sokande, ...], gardar: tuple[Gard, ...], ansokningar: tuple[Ansokan, ...], djur: tuple[Djur, ...])`.
These are **structural** problems: they mean a bug or a broken input file, not bad application
data. The constructor raises `ValueError` for:

- duplicate `ansokan_id`;
- duplicate `gardsnummer` in `gardar`;
- a `Djur` whose `ansokan_id` is not in `ansokningar`.

`sokande` may be empty; the engine does not need it, but the API and BI use it.

### 2.4 Output records

**`Berakning`** is the full trace of one application. It is also a row in the `berakning`
table, and the API's `berakning` object.

| Field | Type | Meaning | `None` when |
|---|---|---|---|
| `ansokan_id` | `str` | | never |
| `beslut` | `BeslutTyp` | Final decision | never |
| `belopp_kr` | `int` | Final amount; 0 for `AVSLAG` | never |
| `koder` | `tuple[str, ...]` | Reason codes, in order (3.4) | never (empty tuple for a full `BEVILJAD`) |
| `orsak` | `str` | `";".join(koder)`; `""` if there are none | never |
| `avslag_steg` | `AvslagSteg \| None` | Which step rejected it | not rejected |
| `sokande_id` | `str \| None` | From the farm | the farm was not found |
| `forseningsdagar` | `int \| None` | Late working days, 0–16 | rejected at DATA, R1, R7 or the R2 window |
| `de_totalt` | `Decimal \| None` | Σ factor × `antal` | rejected before step 5 |
| `stodberattigad_areal_ha` | `Decimal \| None` | `min(ha, 5 × DE)` | rejected before step 6 |
| `belopp_utan_r5` | `Decimal \| None` | `tier(betesmark_ha)`: the R4 amount if R5 did not exist | rejected before step 6 |
| `grundbelopp` | `Decimal \| None` | `tier(stodberattigad_areal_ha)` | rejected before step 6 |
| `eko` | `bool \| None` | R8 applies | rejected before step 6 |
| `belopp_fore_tak_kr` | `int \| None` | Own amount after rounding, before R6 | rejected before step 6 |

`Beslut(ansokan_id, beslut, belopp_kr, orsak)` and `Utbetalning(ansokan_id, utbetald_datum, belopp_kr)`
are derived from `Berakning`. `Resultat(berakningar, beslut, utbetalningar)` holds three tuples,
**each sorted by `ansokan_id`**.

### 2.5 Constants (`app/engine/rules.py`)

Every constant has a comment with its rule ID. Money and factors are `Decimal`, built from strings.

| Name | Value | Rule |
|---|---|---|
| `GARDSNUMMER_RE` | `re.compile(r"FG-[0-9]{5}")`, used with `fullmatch` (not `\d`, which also matches non-ASCII digits) | R1, D-01 |
| `REGISTRERAD_SENAST` | 2026-12-31 | R1, D-02 |
| `FONSTER_FORSTA` / `FONSTER_SISTA` | 2027-03-01 / 2027-04-15 | R2, D-04 |
| `SEN_SISTA` | 2027-05-10 | R2, D-03 |
| `SEN_FORSTA` | 2027-04-16 (the first late day) | D-03 |
| `AVDRAG_PER_DAG` | `Decimal("0.01")` | R2 |
| `DE_FAKTOR` | `{NOT_OVER_6M: 1, NOT_UNDER_6M: 0.4, FAR_GET: 0.15}` as Decimals | R3, D-05 |
| `MIN_DE` | `Decimal("5")` | R3 |
| `HA_PER_DE` | `Decimal("5")` (= 1 / 0.2) | R5, D-22 |
| `NIVA_1_HA`, `NIVA_1_KR` | 50, 1200 | R4, D-06 |
| `NIVA_2_HA`, `NIVA_2_KR` | 100, 600 | R4, D-06 |
| `EKO_FAKTOR` | `Decimal("1.15")` | R8 |
| `EKO_FRAN_SENAST` / `EKO_TILL_TIDIGAST` | 2027-03-01 / 2027-04-15 | D-10 |
| `TAK_PER_SOKANDE` | 80000 | R6 |
| `MINSTA_BELOPP` | 500 | R9, D-11 |
| `UTBETALNINGSDAG` | 2027-12-20 | R9, D-12 |

### 2.6 Holidays (`app/engine/workdays.py`)

`HELGDAGAR_2027: frozenset[date]` holds all Swedish public holidays in 2027
(the source of truth for D-03; dates checked):

| Date | Day | Holiday |
|---|---|---|
| 2027-01-01 | Fri | Nyårsdagen |
| 2027-01-06 | Wed | Trettondedag jul |
| 2027-03-26 | Fri | Långfredagen |
| 2027-03-28 | Sun | Påskdagen |
| 2027-03-29 | Mon | Annandag påsk |
| 2027-05-01 | Sat | Första maj |
| 2027-05-06 | Thu | Kristi himmelsfärdsdag |
| 2027-05-16 | Sun | Pingstdagen |
| 2027-06-06 | Sun | Sveriges nationaldag |
| 2027-06-26 | Sat | Midsommardagen |
| 2027-11-06 | Sat | Alla helgons dag |
| 2027-12-25 | Sat | Juldagen |
| 2027-12-26 | Sun | Annandag jul |

`forseningsdagar(inkommen: date) -> int` counts the days `d` with `SEN_FORSTA <= d <= inkommen`,
`d.weekday() < 5` and `d not in HELGDAGAR_2027`. It is 0 when `inkommen <= FONSTER_SISTA`.
It is only defined up to `SEN_SISTA` and raises `ValueError` after that. Only 6 May is a
weekday holiday inside 16 April–10 May.

---

## 3. Engine

### 3.1 Public functions (`app/engine/__init__.py` exports these)

| Function | Contract |
|---|---|
| `berakna_alla(dataset: Dataset) -> Resultat` | Decides **every** application in the data set. Pure: no I/O, no clock, no randomness, no global state. Never raises for bad application data (that becomes `AVSLAG`). |
| `berakna_stod(ansokan: Ansokan, gard: Gard \| None, djur: Iterable[Djur]) -> Berakning` | One application. It MUST be implemented as `berakna_alla` on a one-application data set: `gardar = (gard,)` only if `gard` is given and `gard.gardsnummer == ansokan.gardsnummer`, otherwise empty. Inside, R7 never fires and R6 applies to this application alone. |
| `tier(ha: Decimal) -> Decimal` | `1200 × min(ha, 50) + 600 × min(max(ha − 50, 0), 50)` (R4, D-06). Used by BI tests too. |
| `ar_eko(gard: Gard) -> bool` | `eko_fran is not None and eko_fran <= 2027-03-01 and (eko_till is None or eko_till >= 2027-04-15)` (D-10) |

### 3.2 Algorithm (normative)

Applications are processed in steps. An application **leaves** the pipeline at the first
rejection, which sets `beslut = AVSLAG`, `belopp_kr = 0` and `avslag_steg`.

| Step | Name | Applies to | Logic | Rejection (code, `avslag_steg`) | Trace fields set |
|---|---|---|---|---|---|
| 1 | DATA (D-14, D-17, D-19) | all | `inkommen_datum is None` → `DATA:inkommen_datum`; `betesmark_ha is None or <= 0` → `DATA:betesmark_ha`. Both are listed if both apply. | the DATA codes, `DATA` | — |
| 2 | R1 (D-01, D-02) | passed 1 | The farm number fully matches `GARDSNUMMER_RE`, a `Gard` with that number exists, and `registrerad_datum <= 2026-12-31` | `R1`, `R1` | `sokande_id` (if the farm exists, even when rejected) |
| 3 | R7 (D-09, D-18) | passed 2 | Group by `gardsnummer`. The winner is the maximum of `(inkommen_datum, ansokan_id)`, compared as `(date, str)`. Every other member of the group is rejected. | `R7`, `R7` | — |
| 4 | R2 window (D-03, D-04) | passed 3 | `inkommen_datum < 2027-03-01` or `> 2027-05-10` | `R2`, `R2` | `forseningsdagar` (only when it passes) |
| 5 | R3 (D-05, D-14) | passed 4 | `de = Σ DE_FAKTOR[djurslag] × antal` over this application's `Djur` rows (no rows → 0); `de < 5` | `R3`, `R3` | `de_totalt` (also when rejected) |
| 6 | Amount | passed 5 | `areal = min(ha, 5 × de)`; `utan_r5 = tier(ha)`; `grund = tier(areal)`; R5 counts if `grund < utan_r5` (D-23); `eko = ar_eko(gard)`; `x = grund × (1.15 if eko else 1) × (1 − 0.01 × forseningsdagar)`; `egen = int(x.quantize(Decimal(1), ROUND_HALF_UP))` | — | `stodberattigad_areal_ha`, `belopp_utan_r5`, `grundbelopp`, `eko`, `belopp_fore_tak_kr = egen` |
| 7 | R6 + R9 (D-08, D-11, D-20) | passed 5 | Per `sokande_id`, sort by `(inkommen_datum, ansokan_id)`. `rum = 80000`. For each: `tilldelat = min(egen, rum)`; R6 counts if `tilldelat < egen`. If `tilldelat < 500` → reject and leave `rum` unchanged; otherwise `belopp_kr = tilldelat` and `rum −= tilldelat`. | `…;R9`, `R9` | `belopp_kr` |
| 8 | Decision (D-15, D-21) | all | Build `koder` (3.4). Not rejected: `DELVIS` if any of R5, R2 reduction or R6 counted, else `BEVILJAD` | — | `beslut`, `koder`, `orsak` |
| 9 | Payout (D-12) | `belopp_kr >= 500` | `Utbetalning(ansokan_id, 2027-12-20, belopp_kr)` | — | — |

Notes:

- Step 6 uses `Decimal` throughout. The R2 multiplier is `1 - AVDRAG_PER_DAG * n`, never `(100 - n) / 100` written with floats.
- There is no rounding anywhere except in step 6 (D-22). The area, DE and `grundbelopp` are never rounded.
- `rum` in step 7 never goes below 0. An application reaching step 7 with `rum < 500` is always rejected under R9.

### 3.3 Worked trace (the first test)

Worked example: `A-0001`, farm `FG-10001` registered 2012-05-14, received 2027-04-02, 30 ha,
20 `NOT_OVER_6M` + 10 `FAR_GET`.

| Step | Value |
|---|---|
| 1–3 | pass |
| 4 | in the window; `forseningsdagar = 0` |
| 5 | `de_totalt = 20 × 1 + 10 × 0.15 = 21.5` |
| 6 | `areal = min(30, 107.5) = 30`; `utan_r5 = grund = 36000` (R5 doesn't count); `eko = False`; `egen = 36000` |
| 7 | `tilldelat = 36000` (room 80,000; R6 doesn't count) |
| 8 | `BEVILJAD`, `koder = ()`, `orsak = ""` |
| 9 | `Utbetalning(A-0001, 2027-12-20, 36000)` |

### 3.4 Reason codes (`koder` / `orsak`)

Grammar (also enforced by a database CHECK, [4.2](07-test-data.md#42-schema-changes-dbschemasql)):

```
orsak   = "" | kod *( ";" kod )
kod     = "DATA:inkommen_datum" | "DATA:betesmark_ha"
        | "R1" | "R7" | "R2" | "R3"                 ; step 1–5 rejections
        | "R5" | "R2:-" n "%" | "R6" | "R9"        ; n = 1..16
```

How `koder` is built:

| Outcome | `koder` |
|---|---|
| Rejected in steps 1–5 | Only the rejecting code or codes: `DATA:…` (one or two), `R1`, `R7`, `R2` or `R3` |
| Passed step 5 | In this order, each only if it counted: `R5`, `R2:-{n}%` (n = `forseningsdagar` ≥ 1), `R6`; then `R9` if rejected in step 7 |

### 3.5 Determinism and errors

- The output order is by `ansokan_id`, whatever the input order. A test shuffles the input and gets the same `Resultat`.
- `berakna_alla` raises `ValueError` only for structural problems (2.3), and only through the `Dataset` constructor.
- `berakna_alla` does not change the global `decimal` context; it calls `quantize` with an explicit rounding mode.

### 3.6 Invariants (checked by `tests/test_engine_invariants.py` over the whole seed data)

1. Exactly one `Berakning` per `Ansokan`.
2. `beslut == AVSLAG` ⇔ `belopp_kr == 0` ⇔ `avslag_steg is not None`.
3. `belopp_kr == 0` or `belopp_kr >= 500`.
4. Σ `belopp_kr` per `sokande_id` ≤ 80,000.
5. At most one application per `gardsnummer` has `avslag_steg` outside `{DATA, R1, R7}`.
6. `orsak` matches the grammar; `orsak == ""` ⇔ `beslut == BEVILJAD`.
7. `DELVIS` ⇔ not rejected and `koder` is not empty.
8. Not rejected ⇒ `belopp_kr <= belopp_fore_tak_kr <= 103500` (90,000 × 1.15).
9. Utbetalningar = exactly the applications with `belopp_kr >= 500`, all dated 2027-12-20.
10. Shuffling the input gives an identical `Resultat`.

### 3.7 Order of work (test-first)

Each line is one red → green cycle. Test names cite the IDs.

1. `test_workdays.py`: the D-03 table (15 Apr → 0, 16 → 1, 19 → 2, 29 → 10, 6 May → 14, 7 → 15, 10 → 16); 11 May → `ValueError`.
2. `test_berakna_stod.py::test_worked_example_r4_36000`: the 3.3 trace, field by field.
3. Steps 1–5: one test per rejection path, plus the DATA-before-R1, R7-before-R2 and R2-before-R3 ordering cases.
4. Step 6: `tier` boundaries (50, 50.5, 100, 150); R5 counted or not (D-23); R8 boundary dates; **TC-RND-01** (25,151).
5. Step 7: the cap cases TC-R6-01…05 (plan 9.3), including D-20.
6. `test_engine_invariants.py` (3.6) on `data/`.
7. `scripts/run_engine.py` (4.5).

---

## 4. Storage and scripts: CSV, database and `run_engine.py`

Sections 4.2 and 4.3 (schema changes, `load_data.py`) are in
[07-test-data.md](07-test-data.md#4-storage-and-scripts-schema-and-loader).

### 4.1 CSV conversion (`app/storage/csv_files.py`)

`read_dataset(data_dir: Path) -> Dataset` reads `sokande`, `gard`, `ansokan` and `djur`.
`write_resultat(resultat, out_dir)` writes `beslut.csv`, `utbetalning.csv` and `berakning.csv`.

| CSV text | Python | Note |
|---|---|---|
| `""` (empty) | `None` | for every nullable column |
| `2027-04-02` | `date.fromisoformat` | anything else raises `ValueError` (structural) |
| `20.25`, `-5`, `0` | `Decimal(text)` | `betesmark_ha` only; never through `float` |
| `25` | `int(text)` | `antal`, `belopp_kr` |
| `NOT_OVER_6M` | `Djurslag(text)` | an unknown value raises `ValueError` (D-19) |
| `Decimal` out | `format(d.normalize(), "f")` | `36000`, `21.5`, `30` |
| `bool` out | `true` / `false` | `eko` |

Output files follow the Phase 1 conventions: UTF-8, `\n`, a header row, rows sorted by key.

### 4.4 `app/storage/database.py`

| Function | Behaviour |
|---|---|
| `connect(url: str \| None = None)` | `psycopg.connect(url or os.environ["DATABASE_URL"])` |
| `read_dataset(conn) -> Dataset` | `SELECT` the four input tables `ORDER BY` their key (djur: `ansokan_id, djurslag`). psycopg returns `numeric` as `Decimal` and `date` as `date`, so there is no conversion. |
| `write_resultat(conn, resultat)` | In **one transaction**: `DELETE FROM utbetalning; DELETE FROM berakning; DELETE FROM beslut;`, then `COPY … FROM STDIN` with `copy.write_row(...)` into `beslut`, `utbetalning` and `berakning`, in that order. With binary/text COPY via `write_row`, `""` stays an empty string (not `NULL`), so `orsak` is safe. |

### 4.5 `scripts/run_engine.py`

```
uv run python scripts/run_engine.py --source db     # DATABASE_URL → engine → beslut/utbetalning/berakning
uv run python scripts/run_engine.py --source csv    # data/ → engine → data/resultat/*.csv
            [--data-dir PATH] [--out PATH]          # defaults: <repo>/data and <repo>/data/resultat
```

- `--source` is required: no hidden default that depends on the environment.
- It prints one line per decision type with count and kr, then the total paid,
  e.g. `BEVILJAD 141  4 512 300 kr`.
- The exit code is 0 on success and 1 on any exception (with the message on stderr).
- `.gitignore` gets `data/resultat/`.

---

## Tests

This issue's rows of the test inventory ([section 11](../spec.md#11-test-inventory)).

| File | Covers | Needs DB | Issue |
|---|---|---|---|
| `test_workdays.py` | D-03 table | no | #8 |
| `test_berakna_stod.py` | Steps 1–9, the worked example first | no | #8 |
| `test_engine_invariants.py` | 3.6 on the seed data | no | #8 |
| `test_csv_storage.py` | 4.1 conversions; write → read round trip | no | #8 |
| `test_database.py` | CSV → DB → `read_dataset` equals the CSV `Dataset`; `write_resultat` respects every CHECK | `TEST_DATABASE_URL` | #8 |
