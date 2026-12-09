# Implementation plan: Fiktivt betesstöd 2027

> Everything here is fictional. This plan turns [roadmap.md](roadmap.md) into concrete,
> reviewable steps. Rules: [docs/rules.md](docs/rules.md). Data model:
> [docs/data-model.md](docs/data-model.md). Interpretations: [docs/decision-log.md](docs/decision-log.md).
> Progress log: [memory.md](memory.md).
>
> **Status: section 1 decided on 2026-12-09: every recommendation was adopted.**
> The build specification is [spec.md](spec.md); where the two differ, spec.md wins.

## Contents

0. [Starting point and principles](#0-starting-point-and-principles)
1. [Decisions needed before building](#1-decisions-needed-before-building)
2. [Architecture](#2-architecture)
3. [Work breakdown, order and branches](#3-work-breakdown-order-and-branches)
4. [Step A: decision log](#4-step-a-decision-log)
5. [Step B: test data and Postgres (Phase 1)](#5-step-b-test-data-and-postgres-phase-1)
6. [Step C: the engine `berakna_stod` (developer track)](#6-step-c-the-engine-berakna_stod-developer-track)
7. [Step D: API, spec first (developer track)](#7-step-d-api-spec-first-developer-track)
8. [Step E: frontend (developer track)](#8-step-e-frontend-developer-track)
9. [Step F: tester track](#9-step-f-tester-track)
10. [Step G: BI track](#10-step-g-bi-track)
11. [Step H: connect, deploy, demo (Phase 3)](#11-step-h-connect-deploy-demo-phase-3)
12. [Dependencies and tools to approve](#12-dependencies-and-tools-to-approve)
13. [Risks and mitigations](#13-risks-and-mitigations)
14. [Scope cut line](#14-scope-cut-line)
15. [Definition of done](#15-definition-of-done)

---

## 0. Starting point and principles

**What exists (main @ `31720cd`):** docs (R1–R9, data model, D-01–D-16), `render.yaml`
(API + static site + free Postgres), and a hello-betestod smoke test
(`openapi.yaml` → FastAPI `/health` + `/hello` with a contract test → Expo `App.js`).
There is no `data/`, no generator, no engine, no database code.

**Local tools found:** Python 3.11.9, uv 0.13, Node 24, npm 12, Docker 29.
No local Postgres install, so local Postgres runs in Docker.

**Principles that shape every step:**

1. **One engine, many callers.** A single pure-Python engine (no I/O) decides every
   application. The CLI, the API, the edge-case tests and the database job all call it.
   That way there is only one implementation of the rules.
2. **Interfaces are frozen early.** Four contracts let the three tracks work in parallel:
   the table schema (data-model.md + `schema.sql`), the engine's output fields, `openapi.yaml`,
   and the `edge_cases.csv` format. Changing one of them needs a doc change first.
3. **Exact arithmetic.** `Decimal` everywhere, with one rounding step (half up). Never `float`,
   never Python's `round()` (it rounds half to even).
4. **Traceability.** Every rejection, reduction, test name and doc line cites `R1`–`R9` / `D-nn`.
5. **Expected values are computed independently.** The tester track computes expected amounts
   by hand from the rules, not by running the engine.
6. **Naming.** Domain identifiers stay Swedish (tables, fields, enum values, `berakna_stod`,
   `orsak`). Technical structure is English (modules, CLI commands, docs, comments).

---

## 1. Decisions needed before building

> **Decided (2026-12-09):** the team adopted every recommendation below. Final wording: [spec/06-decisions.md, section 0.1](spec/06-decisions.md#01-decision-record).

### 1a. New interpretations (go into the decision log as D-17–D-23)

D-01–D-16 are confirmed, but reading them against the order of calculation leaves gaps.
Each row has a recommendation. **D-18 and D-20 change amounts, so they need the team's view.**

| ID | Rule | Question | Recommendation | Alternative |
|---|---|---|---|---|
| D-17 | D-14, R5 | `betesmark_ha = 0`? | Invalid data: `AVSLAG`, `DATA:betesmark_ha`. Area must be > 0. | Let it run: 0 ha → 0 kr → `AVSLAG` `R9` (a misleading reason). |
| D-18 | R7, D-09 | Which applications compete under R7? | **The ones that passed the DATA and R1 checks** (the order of calculation puts R7 after them). A missing date can't be "latest", and an invalid farm number can't be grouped. A later application that is then rejected under R2/R3 **still supersedes** the older one: "the latest counts" read literally. | Only an application that passes every check up to R3 supersedes. This is kinder to the applicant but makes R7 depend on later steps. |
| D-19 | D-14 | Several invalid fields; bad animal rows? | List **all** DATA codes in field order (`DATA:inkommen_datum;DATA:betesmark_ha`). Structural errors (unknown `djurslag`, negative or non-integer `antal`, unparseable dates) are stopped at the boundary: a DB `CHECK` and API `422`. They never reach the engine. Several rows with the same `djurslag` are summed. | First DATA error only. |
| D-20 | R6, R9, D-08 | The cap leaves less than 500 kr, or an application is under 500 kr before the cap? | `AVSLAG`, `belopp_kr = 0`, reason `…;R9` (for example `R6;R9`). **An application that ends up under 500 kr does not use cap room.** The cap counts only money actually paid. | Every application in the cap order uses room, even if it is then rejected under R9. |
| D-21 | D-16 | What goes into `orsak`? | Only rules that **rejected or lowered** the amount, in the order of calculation: `R5`, `R2:-N%`, `R6`, `R9`. A rejection in step 1 gives just its code (`DATA:<field>`, `R1`, `R7`, `R2`, `R3`). An R9 rejection keeps the earlier codes (`R2:-16%;R9`). `R8` and the 100 ha ceiling (D-06) are **not** listed, so a full `BEVILJAD` stays empty, as D-16 says. | List `R8` as information. This would break "empty for a full BEVILJAD". |
| D-22 | All | Number handling | `Decimal` throughout. Eligible area = `min(ha, 5 × DE)` (the same as `DE / 0.2`, but exact). Round once, at step 6, `ROUND_HALF_UP`. Hectares are never rounded (D-07). | — |
| D-23 | R5, D-15 | Does R5 count when it doesn't change the amount? | **No.** R5 counts (for `orsak` and `DELVIS`) only when `tier(eligible area) < tier(betesmark_ha)`. Example: 150 ha with 24 DE gives 120 ha eligible; both are over 100 ha, so the amount is unchanged. This follows D-15's "lower than it would be without". | List R5 whenever the density is under 0.2. |

Also: finish the decision log's cut-off intro sentence ("Each entry is an…").

### 1b. Other choices

| # | Choice | Recommendation |
|---|---|---|
| C-1 | Store intermediate amounts for BI? | **Yes.** Add a 7th table `berakning` (one row per `ansokan`) with DE, eligible area, amount without R5, late days, amount before the cap, and so on. Without it BI can count reasons but can't put a kr value on the effect of R2, R5, R6 or R8. It is a data-model extension, documented in data-model.md first. |
| C-2 | Add a Postgres driver | **`psycopg[binary]`** (psycopg 3) as a runtime dependency. Needed for loading, reading and writing the database. No ORM. |
| C-3 | JSON-schema validation in the contract test | **No new dependency.** Compare responses with the spec's examples against a fixed test data set (section 7). |
| C-4 | UI language | **English labels, Swedish domain values** (`BEVILJAD`, field names), matching the current `App.js`. |
| C-5 | Frontend navigation | **No library.** Three views switched with state in `App.js`. No new npm packages. |
| C-6 | Local Postgres | **Docker** `postgres:17`, one `docker run` line in the README. Pin the same major version in `render.yaml` (`postgresMajorVersion`). |

---

## 2. Architecture

```
            data/*.csv  (seed 2027, committed)          data/edge_cases.csv (tester)
                │                                              │
   generate-data│                 load-db                      │ pytest (parametrised)
                ▼        ┌────────────────────┐                ▼
         CSV reader ────▶│      Dataset       │◀──── DB reader (psycopg)
                         │ (sokande, gard,    │
                         │  ansokan, djur)    │
                         └─────────┬──────────┘
                                   ▼
                      engine: berakna_alla(dataset)          ← pure, no I/O
                      berakna_stod(ansokan, gard, djur)      ← same code path, one application
                                   │
                 ┌─────────────────┼────────────────────┐
                 ▼                 ▼                    ▼
        beslut / utbetalning   in-memory Store      data/resultat/*.csv
        / berakning → Postgres  → FastAPI routes      (offline use, BI/test)
                 │                 │
                 ▼                 ▼
         BI SQL views +      Expo web app: Calculator · Decisions · Statistics
         reports (bi/)
```

### Backend layout (`fiktivt-betestod-2027-backend/`)

```
app/
  main.py                FastAPI app and routes (existing; extended)
  api_models.py          Pydantic request/response models, mirroring openapi.yaml
  engine/
    __init__.py          exports berakna_alla, berakna_stod
    rules.py             every constant, each tagged with its rule ID (rates, DE factors,
                         window dates, cap, minimum, payout date, farm-number regex)
    workdays.py          2027 Swedish public holidays + late working days (D-03)
    domain.py            dataclasses: Sokande, Gard, Ansokan, Djur, Beslut, Utbetalning,
                         Berakning (trace), Dataset, Resultat
    calculate.py         the order of calculation (section 6)
  storage/
    csv_files.py         read/write the CSVs → Dataset / from Resultat
    database.py          schema, COPY load, read Dataset, write Resultat (one transaction)
    store.py             in-memory Dataset + Resultat served by the API
  testdata/
    generator.py         seeded test-data generator
  cli.py                 generate-data | load-db | run-engine | bi-report
db/
  schema.sql             DDL for the 6 (+1) tables
scripts/                 (none; everything goes through app/cli.py)
tests/                   see sections 5–7
```

The CLI runs with `uv run python -m app.cli <command>` (argparse, standard library only).

---

## 3. Work breakdown, order and branches

Every item is its own branch and PR (CLAUDE.md: new branch, push only when asked,
share a Forgejo compare link). Size: S ≈ under 1 h, M ≈ 1–2 h, L ≈ 2–4 h.

| # | Branch | Track | Content | Size | Depends on |
|---|---|---|---|---|---|
| A | `decisions-d17-d23` | all | Decision log D-17–D-23, intro fix, data-model `berakning` table (C-1) | S | sign-off on section 1 |
| B | `test-data-generator` | dev | Generator, `data/*.csv`, `schema.sql`, `load-db`, psycopg | M | A |
| C | `engine-berakna-stod` | dev | Engine, unit tests (test-first), `run-engine` for CSVs | L | A |
| F | `tester-edge-cases` | test | Given/When/Then, `edge_cases.csv`, parametrised test, coverage matrix | M | A (data), C (to go green) |
| D | `api-berakna-beslut` | dev | `openapi.yaml` first, endpoints, Store, CORS, contract test | M | C |
| E | `frontend-views` | dev | Calculator, decision list and detail, statistics | M | D (spec only, to start) |
| G | `bi-reports` | BI | Data-quality views and report, then analysis views and report | M+M | B (DQ), C (analysis) |
| H | `deploy-and-demo` | all | Startup seeding, `render.yaml`, smoke test on Render, demo script | M | B–G |

```
A ──┬──▶ B ──────────────┬──▶ G(data quality) ──▶ G(analysis)
    ├──▶ C ──┬──▶ D ──▶ E │                          ▲
    │        └────────────┴──────────────────────────┘
    └──▶ F (cases written now; goes green once C is merged)
                                   all ──▶ H
```

Parallel work after A: one person on B, one on C, the tester on F, BI on G
(against the schema and CSVs as soon as B lands).

---

## 4. Step A: decision log

1. Append D-17–D-23 to `docs/decision-log.md`, with status `CONFIRMED` once the team agrees
   (otherwise `PROPOSED`), each with a worked example.
2. Fix the cut-off intro sentence.
3. `docs/rules.md`: the order of calculation gets two notes: R7 competes only among
   applications that passed DATA and R1 (D-18), and R9 does not use cap room (D-20).
4. `docs/data-model.md`: add `berakning` (C-1) and the CHECK constraints listed in 5.4.
5. Update `roadmap.md` and `memory.md`.

**Done when:** every case in section 9.3 can be decided by reading the docs alone.

---

## 5. Step B: test data and Postgres (Phase 1)

### 5.1 CSV conventions (`data/`)

- Files: `sokande.csv`, `gard.csv`, `ansokan.csv`, `djur.csv`, `beslut.csv`, `utbetalning.csv`
  (the last two have a header only, per data-model.md).
- UTF-8 without BOM, comma-separated, header row, `\n` line endings, ISO dates,
  `.` as decimal point, at most 2 decimals for hectares, empty field = NULL.
- Rows sorted by primary key and columns in data-model order, so files diff cleanly.
- `data/README.md` describes the files and lists every planted anomaly with its count.
  This is the answer key BI checks its report against. It also warns that Excel with
  Swedish settings expects `;` and decimal commas, so use the database or import the files explicitly.

### 5.2 Generator (`app/testdata/generator.py`)

- `random.Random(2027)`, standard library only. Python is pinned to 3.11, so the random sequence is stable.
- **Two layers:**
  1. **Normal population**, about 75% clean approvals, so the analysis has a realistic base.
     ~150 `sokande`, ~195 `gard` (most applicants have 1 farm, some 2–3), ~240 `ansokan`,
     ~550 `djur` rows (1–3 species per application). Counties are weighted toward farming
     regions. Areas follow a skewed distribution of 2–150 ha. Herd sizes fit the area,
     so most densities are 0.3–1.5 DE/ha. About 20% are organic.
  2. **Planted anomalies**, built on purpose and listed in `data/README.md`:

| Anomaly | Rule | Count |
|---|---|---|
| Malformed farm number: `FG-1234`, `FG-123456`, `fg-12345`, `FG12345`, empty | R1, D-01 | 5 |
| Well-formed farm number that is not in `gard` | R1 | 3 |
| Farm registered on 2027-01-01 or later | R1, D-02 | 3 |
| Farm registered on exactly 2026-12-31 (allowed) | D-02 | 1 |
| Duplicate applications for the same farm, different dates | R7, D-09 | 6 farms |
| Duplicate applications for the same farm, same date | R7, D-09 | 2 farms |
| Received before 1 March | R2, D-04 | 3 |
| Received on each of 1 Mar, 15 Apr, 16 Apr, 6 May, 10 May, 11 May | R2, D-03 | 1 each |
| Other late applications (16 Apr–10 May) | R2 | ~15 |
| Received after 10 May | R2 | 4 |
| Missing `inkommen_datum` | D-14 | 3 |
| Missing / negative / zero `betesmark_ha` | D-14, D-17 | 3 / 2 / 1 |
| No `djur` rows at all | R3, D-14 | 3 |
| DE just under 5 / exactly 5 | R3 | 3 / 2 |
| Density under 0.2 DE/ha | R5 | ~10 |
| Area exactly 50 / exactly 100 / over 100 ha | R4, D-06 | 2 / 2 / 5 |
| Organic boundary dates (`eko_fran` 03-01 vs 03-02, `eko_till` 04-15 vs 04-14) | R8, D-10 | 4 |
| `eko_till` before `eko_fran` | data quality | 1 |
| Applicants whose farms together exceed 80,000 kr | R6, D-08 | 5 |
| Tiny areas (< 0.42 ha), so under 500 kr | R9 | 3 |
| Area outlier (e.g. 2,500 ha) | data quality | 1 |
| Applicants without farms; farms without applications | data quality | 3 / ~15 |

- Names are fictional (first names combined with made-up surnames). No real farms, people or numbers.
- `uv run python -m app.cli generate-data --out ../data --seed 2027`

### 5.3 Tests (`tests/test_generator.py`)

- Generating twice into a temporary folder gives byte-identical files.
- The generated files equal the committed `data/` files, which catches accidental drift.
- Every anomaly count in `data/README.md` matches the data (the generator returns its manifest).
- Referential integrity holds where the model requires it (`gard.sokande_id`, `djur.ansokan_id`).

### 5.4 Schema (`db/schema.sql`)

The schema is strict where data-model.md is strict, and loose where it says the test data is dirty:

| Table | Constraints |
|---|---|
| `sokande` | PK `sokande_id`; `lan` CHECK in the 21 counties |
| `gard` | PK `gardsnummer` CHECK `~ '^FG-\d{5}$'`; FK `sokande_id`; `registrerad_datum NOT NULL`; `eko_*` nullable |
| `ansokan` | PK `ansokan_id`; `gardsnummer text` nullable, **no FK, no CHECK**; `inkommen_datum`, `betesmark_ha numeric(9,2)` nullable with **no CHECK** (D-14 data lives here) |
| `djur` | FK `ansokan_id`; `djurslag` CHECK in 3 values; `antal integer NOT NULL CHECK (antal >= 0)` (D-19) |
| `beslut` | PK/FK `ansokan_id`; `beslut` CHECK in 3 values; CHECK `(beslut = 'AVSLAG') = (belopp_kr = 0)`; CHECK `belopp_kr = 0 OR belopp_kr >= 500`; `orsak text NOT NULL DEFAULT ''` |
| `utbetalning` | PK/FK `ansokan_id` → `beslut`; CHECK `utbetald_datum <= '2027-12-20'`; CHECK `belopp_kr >= 500` |
| `berakning` (C-1) | PK/FK `ansokan_id`; intermediate values from 6.4, all nullable (rejected applications stop early) |

### 5.5 Loader

- `uv run python -m app.cli load-db`: reads `DATABASE_URL`, runs `schema.sql`
  (drop and recreate), then `COPY … FROM STDIN (FORMAT csv, HEADER)` for each file, in FK order,
  in one transaction.
- Files are loaded by explicit name, so extra files in `data/` (for example `edge_cases.csv`) are ignored.
- Local Postgres: `docker run --name betesstod-pg -e POSTGRES_PASSWORD=… -p 5432:5432 -d postgres:17`;
  `DATABASE_URL` is exported in the shell (no `.env` loader dependency).
- `tests/test_database.py`: CSV → DB → Dataset gives the same result as CSV → Dataset.
  It is skipped unless `TEST_DATABASE_URL` is set, so `uv run pytest` still works without Docker.

**Done when:** the CSVs are committed and regenerate identically, `load-db` works against Docker
Postgres, and every test is green.

---

## 6. Step C: the engine `berakna_stod` (developer track)

### 6.1 Test-first order (`tests/test_berakna_stod.py`)

1. **The worked example** (30 ha, 20 `NOT_OVER_6M` + 10 `FAR_GET` = 21.5 DE, 2027-04-02, not organic
   → `BEVILJAD`, 36,000 kr, empty `orsak`). It is written and fails before any engine code exists.
2. `tests/test_workdays.py`: 15 Apr → 0, 16 Apr → 1, 19 Apr → 2, 6 May → 14, 7 May → 15, 10 May → 16.
3. One test group per rule, in the order of calculation, then the cross-rule cases.
   Test names carry the rule: `test_r2_d03_ascension_day_not_counted`.
   The case list in 9.3 is the source; unit tests cover the logic, and `edge_cases.csv` is the full set.

### 6.2 Public interface

- `berakna_alla(dataset: Dataset) -> Resultat`: the batch run. R7 and R6 need all applications.
  `Resultat` has `beslut`, `utbetalningar` and `berakningar` (one trace per application).
- `berakna_stod(ansokan, gard | None, djur) -> Berakning`: one application. Implemented as
  `berakna_alla` on a one-application dataset, so there is a single code path. R7 never fires
  and R6 applies to that application alone. This is what `POST /berakna` uses.

### 6.3 Algorithm (the order of calculation from rules.md, made explicit)

1. **Index** farms by `gardsnummer` and animals by `ansokan_id`.
2. **DATA (D-14, D-17, D-19):** `inkommen_datum` missing → `DATA:inkommen_datum`; `betesmark_ha`
   missing or ≤ 0 → `DATA:betesmark_ha`. All hits are listed, in field order → `AVSLAG`.
3. **R1 (D-01, D-02):** the farm number matches `^FG-\d{5}$`, the farm exists, and
   `registrerad_datum <= 2026-12-31`. Otherwise → `AVSLAG` `R1`.
4. **R7 (D-09, D-18):** group the remaining applications by farm. The winner is the maximum of
   (`inkommen_datum`, `ansokan_id`); the others → `AVSLAG` `R7`. `ansokan_id` has a fixed width,
   so text comparison is safe; this is asserted.
5. **R2 window (D-03, D-04):** before 2027-03-01 or after 2027-05-10 → `AVSLAG` `R2`.
6. **R3 (D-05):** DE = Σ factor × `antal` (Decimal factors 1.0 / 0.4 / 0.15). DE < 5 → `AVSLAG` `R3`.
7. **R5 (D-07, D-23):** eligible area = `min(ha, 5 × DE)`. R5 counts if `tier(eligible) < tier(ha)`.
8. **R4 (D-06):** `tier(a) = 1200 × min(a, 50) + 600 × clamp(a − 50, 0, 50)`.
9. **R8 (D-10):** × 1.15 if `eko_fran <= 2027-03-01` and (`eko_till` empty or `>= 2027-04-15`).
10. **R2 reduction (D-03):** × (1 − 0.01 × late working days). Late days ≥ 1 adds `R2:-N%`.
11. **Rounding (D-22):** to whole kronor, `ROUND_HALF_UP`. This gives the application's own amount.
12. **R6 + R9 per applicant (D-08, D-11, D-20):** group by `gard.sokande_id` and sort by
    (`inkommen_datum`, `ansokan_id`). Room starts at 80,000. For each application,
    allocation = `min(own, room)`, and R6 counts if allocation < own.
    If allocation < 500 → `AVSLAG`, 0 kr, codes + `R9`, and the room is unchanged.
    Otherwise the room shrinks by the allocation.
13. **Decision (D-15, D-21):** if any of R5, R2 or R6 counted → `DELVIS`, else `BEVILJAD`.
    `orsak` = the codes joined with `;`.
14. **Payout (D-12):** one `utbetalning` per decision with `belopp_kr >= 500`,
    `utbetald_datum = 2027-12-20`.

### 6.4 The trace (`Berakning`, also the `berakning` table)

`ansokan_id`, `steg_avslag` (which check rejected, if any), `de_totalt`, `stodberattigad_areal_ha`,
`belopp_utan_r5`, `grundbelopp`, `eko` (bool), `forseningsdagar`, `belopp_fore_tak_kr`,
`belopp_kr`, `beslut`, `orsak`. The API shows it as "how was this calculated";
BI uses it to put a kr value on each rule's effect.

### 6.5 Holidays

`workdays.py` holds the full list of 2027 Swedish public holidays as a constant
(the source of truth for D-03). Only Ascension Day (Thu 6 May) is a weekday inside
16 April–10 May; 1 May falls on a Saturday. A test checks the D-03 table.

### 6.6 CLI

`uv run python -m app.cli run-engine --source csv` writes `data/resultat/{beslut,utbetalning,berakning}.csv`.
These are git-ignored, so BI and testers can work without Postgres.
`--source db` reads Postgres and writes the results back in one transaction (truncate, then insert).

**Done when:** the worked example and every rule test are green, `edge_cases.csv` is green
(once F lands), and the engine module imports nothing from `storage/` or FastAPI.

---

## 7. Step D: API, spec first (developer track)

### 7.1 Order of work

1. Edit `fiktivt-betestod-2027-openapi/openapi.yaml`.
2. Extend the contract test, which goes red.
3. Implement until it is green.

### 7.2 Endpoints

| Method + path | operationId | Purpose | Data source |
|---|---|---|---|
| `GET /health`, `GET /hello` | existing | Unchanged (`/hello` stays as the smoke test) | — |
| `POST /berakna` | `berakna` | Calculator: one application + farm + animals → decision + trace. Stateless, writes nothing. | engine |
| `GET /beslut` | `listBeslut` | Decisions; filters `beslut`, `lan`, `orsak` (code prefix); `limit` (≤ 200), `offset` | Store |
| `GET /ansokan/{ansokan_id}` | `getAnsokan` | One application: farm, animals, decision, payout, trace. `404` if unknown. | Store |
| `GET /statistik` | `getStatistik` | Counts and kr per `beslut`, per county (`gard.lan`), per reason code; total paid | Store |

### 7.3 Request and validation rules

- `POST /berakna` body: `{ ansokan: {ansokan_id?, gardsnummer, inkommen_datum|null, betesmark_ha|null},
  gard: {gardsnummer, sokande_id?, registrerad_datum, eko_fran|null, eko_till|null} | null, djur: [{djurslag, antal}] }`.
- **Business-invalid input is accepted** and decided by the engine: negative or missing area,
  missing date, malformed farm number, `gard: null` (→ `R1`). This keeps D-14 visible in the demo.
- **Structurally invalid input gets `422`**: unknown `djurslag`, `antal` < 0 or not an integer,
  unparseable dates (D-19).
- Hectares are converted to Decimal exactly. A test checks that `20.25` arrives as `Decimal("20.25")`.

### 7.4 Response

`{ beslut, belopp_kr, orsak, berakning: {…trace from 6.4…} }`. Money is an integer in kr;
DE and hectares are JSON numbers.

### 7.5 Store

At startup (FastAPI lifespan): if `DATABASE_URL` is set, make sure the schema and seed exist
(load the CSVs if `ansokan` is empty), read the Dataset from Postgres, run the engine,
write the results back, and keep everything in memory. Otherwise read the CSVs from `DATA_DIR`
(default `../data`) and run the engine. About 1,000 rows, so this takes milliseconds.
Routes get the Store through a FastAPI dependency.

### 7.6 CORS

Today only `GET` is allowed. Add `POST` and allow the `Content-Type` header:
`application/json` is not a CORS-safelisted type, so the browser sends a preflight request.
Add a test for the POST preflight.

### 7.7 Contract test, generalised

- For each operation, build the request from the spec: path-parameter `example`s and
  `requestBody` `example`. Call the app with the Store replaced by a **fixed test data set**
  (the worked example + one `DELVIS` + one `AVSLAG`), and compare with the 200 response `example`.
- The `POST /berakna` example in the spec *is* the worked example: 36,000 kr, `BEVILJAD`.
- New checks: every operation has a 200 example; `404` and `422` are documented where they can occur.

**Done when:** the contract test and API tests are green, and the 422/404 cases are tested.

---

## 8. Step E: frontend (developer track)

- `App.js` becomes a three-tab shell, switched with state (C-5):
  - **Calculator:** a form for one application. "Fill worked example" pre-fills the 36,000 kr case.
    Dates are text inputs in `YYYY-MM-DD`. Animals have three number fields.
    The result card shows the decision, the amount, the `orsak` codes with plain-English
    explanations (`src/reasons.js`, paraphrased from rules.md), and the trace.
  - **Decisions:** a list from `GET /beslut` with decision/county filters and "load more".
    Tapping a row opens the detail from `GET /ansokan/{id}`.
  - **Statistics:** totals from `GET /statistik`. Bars are drawn with plain `View` widths (no chart library).
- `src/api.js` has one function per `operationId`, and keeps the existing `EXPO_PUBLIC_API_URL` handling.
- Cold start: the existing "API can take a minute to wake up" banner, plus a retry button.
- No new npm packages. Testing is manual (a checklist in section 11), because Jest would be a new dependency.

**Done when:** all three views work against the local API and against Render.

---

## 9. Step F: tester track

### 9.1 Deliverables

| File | Content |
|---|---|
| `docs/testing/ambiguities.md` | Every ambiguity found, with its status and the `D-nn` it led to. Section 1a is the start. |
| `docs/testing/test-cases.md` | Given/When/Then for every case in `edge_cases.csv`, grouped by rule, plus a rule-coverage matrix (each `R`/`D` → case IDs). |
| `data/edge_cases.csv` | The executable expectations, computed by hand. |
| `tests/test_edge_cases.py` | Parametrised pytest: one test per `fall_id`. Each case becomes an isolated Dataset and runs through `berakna_alla`. |
| Exploratory test notes | Against the deployed app: inputs, cold start, CORS, odd values. Bugs are listed with steps to reproduce. |

### 9.2 `edge_cases.csv` format

One row per application. Rows with the same `fall_id` form one isolated scenario.

`fall_id, regel, beskrivning, sokande_id, gardsnummer, gard_finns, registrerad_datum, eko_fran, eko_till,
ansokan_id, inkommen_datum, betesmark_ha, not_over_6m, not_under_6m, far_get,
forvantat_beslut, forvantat_belopp_kr, forvantad_orsak`

- `gard_finns` (`true`/`false`) controls whether a `gard` row is created (to test "farm missing").
- Animal counts are columns; 0 means no `djur` row.
- Rows of one farm must repeat the same farm fields. The test harness checks this.
- The payout is checked generally: a payout row exists exactly when `belopp_kr >= 500`,
  with `utbetald_datum` = 2027-12-20.

### 9.3 Starting set of cases (expected values computed by hand and checked)

**Base case** for every row unless it says otherwise: applicant `S-0001`, farm `FG-10001`
registered 2020-01-01, not organic, application `A-0001` received **2027-04-02**, **30 ha**,
**20 `NOT_OVER_6M` + 10 `FAR_GET` = 21.5 DE**. "40 DE" means 40 `NOT_OVER_6M`.

| fall_id | Rule | Given (change from base) | beslut | belopp_kr | orsak |
|---|---|---|---|---|---|
| TC-00 | Worked example | — | BEVILJAD | 36000 | |
| TC-R1-01 | R1, D-01 | farm number `FG-1234` | AVSLAG | 0 | R1 |
| TC-R1-02 | R1, D-01 | farm number `fg-12345` | AVSLAG | 0 | R1 |
| TC-R1-03 | R1, D-01 | `FG-99999`, farm missing | AVSLAG | 0 | R1 |
| TC-R1-04 | D-02 | registered 2026-12-31 | BEVILJAD | 36000 | |
| TC-R1-05 | D-02 | registered 2027-01-01 | AVSLAG | 0 | R1 |
| TC-R2-01 | D-04 | received 2027-02-28 | AVSLAG | 0 | R2 |
| TC-R2-02 | R2 | received 2027-03-01 | BEVILJAD | 36000 | |
| TC-R2-03 | R2 | received 2027-04-15 | BEVILJAD | 36000 | |
| TC-R2-04 | D-03 | 2027-04-16 (1 day) | DELVIS | 35640 | R2:-1% |
| TC-R2-05 | D-03 | 2027-04-19, Monday; weekend skipped (2) | DELVIS | 35280 | R2:-2% |
| TC-R2-06 | D-03 | 2027-05-06, Ascension Day not counted (14) | DELVIS | 30960 | R2:-14% |
| TC-R2-07 | D-03 | 2027-05-07 (15) | DELVIS | 30600 | R2:-15% |
| TC-R2-08 | D-03 | 2027-05-10 (16, the last day) | DELVIS | 30240 | R2:-16% |
| TC-R2-09 | R2 | 2027-05-11 | AVSLAG | 0 | R2 |
| TC-R3-01 | R3 | 20 ha, 5 `NOT_OVER_6M` (5.0 DE) | BEVILJAD | 24000 | |
| TC-R3-02 | R3 | animals: 33 `FAR_GET` (4.95 DE) | AVSLAG | 0 | R3 |
| TC-R3-03 | D-05 | animals: 12 `NOT_UNDER_6M` (4.8 DE) | AVSLAG | 0 | R3 |
| TC-R3-04 | D-05 | 20 ha, 13 `NOT_UNDER_6M` (5.2 DE) | BEVILJAD | 24000 | |
| TC-R3-05 | D-14 | no animals | AVSLAG | 0 | R3 |
| TC-R4-01 | D-06 | 50 ha, 40 DE | BEVILJAD | 60000 | |
| TC-R4-02 | D-06 | 50.5 ha, 40 DE | BEVILJAD | 60300 | |
| TC-R4-03 | D-06 | 80 ha, 40 DE | BEVILJAD | 78000 | |
| TC-R4-04 | D-06, R6 | 150 ha, 40 DE (90,000 before cap) | DELVIS | 80000 | R6 |
| TC-R5-01 | R5, D-07 | 40 ha, 6 DE → 30 ha eligible | DELVIS | 36000 | R5 |
| TC-R5-02 | R5 | 30 ha, 6 DE (exactly 0.2 DE/ha) | BEVILJAD | 36000 | |
| TC-R5-03 | D-23 | 150 ha, 24 DE → 120 ha; same 90,000 | DELVIS | 80000 | R6 |
| TC-R5-04 | R5, R6 | 120 ha, 18 DE → 90 ha, 84,000 | DELVIS | 80000 | R5;R6 |
| TC-R6-01 | D-08 | same applicant, 2 farms: A-0001 80 ha 40 DE on 04-01; A-0002 base on 04-02 | BEVILJAD / DELVIS | 78000 / 2000 | – / R6 |
| TC-R6-02 | D-08, D-20 | as TC-R6-01, but A-0001 is 83.33 ha (79,998) | BEVILJAD / AVSLAG | 79998 / 0 | – / R6;R9 |
| TC-R6-03 | D-08 | as TC-R6-01, but A-0002 received 03-15 (earlier) | DELVIS / BEVILJAD | 44000 / 36000 | R6 / – |
| TC-R6-04 | D-08 | as TC-R6-01, both received 04-01: lower ID first | BEVILJAD / DELVIS | 78000 / 2000 | – / R6 |
| TC-R6-05 | D-20 | 3 farms: A 82 ha 40 DE (04-01, 79,200); B 0.30 ha 5 DE (04-02, 360); C base (04-03) | BEVILJAD / AVSLAG / DELVIS | 79200 / 0 / 800 | – / R9 / R6 |
| TC-R7-01 | D-09 | same farm: A-0001 on 04-01, A-0002 on 04-05 | AVSLAG / BEVILJAD | 0 / 36000 | R7 / – |
| TC-R7-02 | D-09 | same farm, both on 04-02 | AVSLAG / BEVILJAD | 0 / 36000 | R7 / – |
| TC-R7-03 | D-18 | same farm: A-0001 on 04-02; A-0002 on 05-12 (too late) | AVSLAG / AVSLAG | 0 / 0 | R7 / R2 |
| TC-R7-04 | D-18 | same farm: A-0001 on 04-02; A-0002 with no date | BEVILJAD / AVSLAG | 36000 / 0 | – / DATA:inkommen_datum |
| TC-R7-05 | order | same farm: A-0001 on 02-20 (too early); A-0002 on 04-02 | AVSLAG / BEVILJAD | 0 / 36000 | R7 / – |
| TC-R8-01 | D-10 | `eko_fran` 2027-03-01, `eko_till` empty | BEVILJAD | 41400 | |
| TC-R8-02 | D-10 | `eko_fran` 2027-03-02 | BEVILJAD | 36000 | |
| TC-R8-03 | D-10 | organic 2020-01-01 to 2027-04-15 | BEVILJAD | 41400 | |
| TC-R8-04 | D-10 | organic 2020-01-01 to 2027-04-14 | BEVILJAD | 36000 | |
| TC-R8-05 | R8, R2 | organic (ongoing), received 04-20 (3 days) | DELVIS | 40158 | R2:-3% |
| TC-R8-06 | R8, R6 | organic (ongoing), 70 ha, 40 DE (82,800) | DELVIS | 80000 | R6 |
| TC-RND-01 | D-22 | 20.25 ha, 5 DE, organic (ongoing), received 04-29 (10 days): 25,150.5 | DELVIS | 25151 | R2:-10% |
| TC-R9-01 | D-11 | 0.40 ha, 5 DE (480) | AVSLAG | 0 | R9 |
| TC-R9-02 | R9 | 0.42 ha, 5 DE (504) | BEVILJAD | 504 | |
| TC-R9-03 | R9, R2 | 0.45 ha, 5 DE, received 05-10: 453.6 → 454 | AVSLAG | 0 | R2:-16%;R9 |
| TC-R9-04 | D-13 | 0.49 ha, 5 DE, received 05-07: 499.8 → 500 (rounding comes before R9) | DELVIS | 500 | R2:-15% |
| TC-D14-01 | D-14 | area empty | AVSLAG | 0 | DATA:betesmark_ha |
| TC-D14-02 | D-14 | area −5 | AVSLAG | 0 | DATA:betesmark_ha |
| TC-D14-03 | D-17 | area 0 | AVSLAG | 0 | DATA:betesmark_ha |
| TC-D14-04 | D-19 | date and area empty | AVSLAG | 0 | DATA:inkommen_datum;DATA:betesmark_ha |
| TC-D14-05 | order | farm number `FG-1234` and area empty (DATA before R1) | AVSLAG | 0 | DATA:betesmark_ha |
| TC-ORD-01 | order | received 05-12 and 2 DE (R2 before R3) | AVSLAG | 0 | R2 |
| TC-D16-01 | D-16 | 150 ha, 18 DE, received 04-20: 90 ha → 84,000 × 0.97 = 81,480 → cap | DELVIS | 80000 | R5;R2:-3%;R6 |

Cases that depend on a section 1a recommendation: TC-R5-03 (D-23), TC-R6-02 and TC-R6-05 (D-20),
TC-R7-03 and TC-R7-04 (D-18), TC-D14-03 (D-17), TC-D14-04 (D-19). If the team picks the alternative,
only these rows change.

**Why some cases are there:**

- **TC-RND-01** catches two common bugs at once. A float calculation gives
  `25150.499999…`, and Python's `round()` turns `25150.5` into `25150`.
  The correct result is **25,151**.
- **TC-R9-04** catches checking R9 before rounding.
- **TC-R6-05** tells D-20 apart from its alternative: under the alternative, C would get 440 kr and be rejected under R9.

**Done when:** every case is in the CSV and the Given/When/Then document, every `R`/`D` has at least
one case in the coverage matrix, and `test_edge_cases.py` is green against the engine.

---

## 10. Step G: BI track

### 10.1 Data-quality report (needs only the schema and CSVs)

- `bi/sql/01_data_quality.sql` creates views `dq_*`. Each returns the offending rows with
  `kontroll_id`, `tabell`, `nyckel`, `problem` and `regel`. `dq_sammanfattning` counts them.

| Group | Checks |
|---|---|
| Completeness | NULLs per column (`inkommen_datum`, `betesmark_ha`); applications without animals |
| Validity | Farm-number format (D-01); area ≤ 0 (D-14, D-17); dates outside 1 Mar–10 May; registration on or after 2027-01-01 |
| Uniqueness | More than one application per farm (R7) |
| Referential | Application farm number not in `gard`; applicants without farms; farms without applications |
| Consistency | `eko_till < eko_fran`; `gard.lan ≠ sokande.lan` (information only) |
| Plausibility | Area outliers (> 1,000 ha); density > 10 DE/ha; animal-count outliers |

- `uv run python -m app.cli bi-report` runs the views and writes `bi/reports/data-quality.md`:
  a summary table, then examples per check. The report is reconciled against `data/README.md`:
  every planted anomaly must be found.

### 10.2 Analysis (needs the engine output)

- `bi/sql/02_analysis.sql` creates views over `beslut`, `utbetalning` and `berakning`.
- Questions to answer in `bi/reports/analysis.md`:
  1. The split of `BEVILJAD` / `DELVIS` / `AVSLAG`, by count and by kr.
  2. Rejection reasons ranked (split `orsak` with `string_to_table(orsak, ';')`).
  3. Total paid, overall and per county (by the farm's county, `gard.lan`), per hectare and per DE.
  4. What each rule cost in kr: R2 late reductions, R5 density, R6 cap (affected applicants
     and kr cut), R8 organic supplement (kr added). These come from `berakning`.
  5. The distribution of payouts (bands), and how close applications were to the 500 kr limit
     and the 80,000 kr cap.
- **Reconciliation checks:** Σ `utbetalning.belopp_kr` = Σ `beslut.belopp_kr`; every
  `ansokan` has exactly one `beslut`; the BI totals equal `GET /statistik`.

**Done when:** both reports are generated from the database with one command, and the reconciliation checks pass.

---

## 11. Step H: connect, deploy, demo (Phase 3)

### 11.1 Render

- The API seeds itself at startup (7.5), so no pre-deploy command or shell access is needed.
  Free instances don't offer those (to verify).
- `render.yaml` changes:
  - `postgresMajorVersion` pinned to match local Docker.
  - `DATA_DIR` set if needed.
  - Comments updated (`DATABASE_URL` is now used).
- **Check early (risk R-1):** are files outside `rootDir` (`../data`) available at runtime on Render?
  If not, the generator also writes a copy into the backend folder, and the determinism test
  checks that both copies are the same.

### 11.2 Pre-demo checklist

- `uv run pytest` is green, including the contract and edge-case tests.
- The Render deploy is green: `/health` returns ok, and `/statistik` shows non-zero counts.
- The frontend points at the right API URL; the POST preflight works from the deployed site.
- Wake the API about 2 minutes before the demo (free-tier cold start).
- Fallback: run everything locally (README commands) and keep screenshots ready.

### 11.3 Demo script (about 10 minutes)

1. **The problem:** rules R1–R9 and why the order matters (D-13); the decision log as the "why".
2. **Calculator:** fill the worked example → 36,000 kr `BEVILJAD`.
3. Change the date to 2027-05-06 → `DELVIS`, `R2:-14%` (Ascension Day is not a working day).
4. Change to 40 ha with 6 cattle → `R5`. Change the area to −5 → `DATA:betesmark_ha`.
5. **Decisions list:** filter on `AVSLAG` and show `R1`, `R7` and `DATA:` reasons; open one application's trace.
6. **Statistics** and the **BI reports:** the planted anomalies are all found, and the totals reconcile with the API.
7. **Tester:** the case table, the coverage matrix, and `pytest` running `edge_cases.csv` green.
8. **How it was built:** decisions logged before code, tests first, spec first, rule IDs everywhere.

---

## 12. Dependencies and tools to approve

| What | Where | Why | Status |
|---|---|---|---|
| `psycopg[binary]` (v3) | backend runtime | Postgres load, read and write | **Needs approval** |
| Docker image `postgres:17` | local dev only | Local database (no Postgres installed) | Needs approval (not a code dependency) |
| `jsonschema` | backend dev | Schema validation in the contract test | Not proposed (C-3) |
| Navigation, chart or test libraries | frontend | — | Not proposed (C-5) |

Everything else uses the standard library (`csv`, `random`, `decimal`, `datetime`, `argparse`)
or what is already installed (FastAPI, pydantic, pytest, pyyaml, httpx2).

---

## 13. Risks and mitigations

| ID | Risk | Mitigation |
|---|---|---|
| R-1 | Render can't see `../data` from the backend's `rootDir` | Check it on the first deploy (11.1); fall back to a copy inside the backend. |
| R-2 | Rule interpretations keep changing during the day | Section 1 is decided first. Cases that depend on a decision are listed in 9.3, so a reversal is a small change. |
| R-3 | Float or rounding bugs | Decimal only (D-22); TC-RND-01 and TC-R9-04 catch them. |
| R-4 | The contract test becomes brittle as endpoints are added | Examples come from a fixed test data set, and the test stays generic (7.7). |
| R-5 | Free-tier cold start or database expiry during the demo | Warm-up step, local fallback, screenshots. The database expires after 30 days, after the workshop. |
| R-6 | The pydantic Decimal conversion loses precision | An explicit test (7.3). |
| R-7 | The random sequence changes between Python versions | Python is pinned to 3.11, and the generated CSVs are committed and compared in a test. |
| R-8 | Three tracks editing the same files | The four frozen contracts (section 0); one branch per item; small PRs merged in the section 3 order. |
| R-9 | Real-world data creeping in | Fictional names and numbers only; nothing copied from real agency material (CLAUDE.md rule 1). |

---

## 14. Scope cut line

If time runs short, build down this list and stop at the line:

1. Decision log D-17–D-23 (A)
2. Test data + Postgres load (B)
3. Engine, worked example + rule tests (C)
4. `edge_cases.csv` green + Given/When/Then (F)
5. `POST /berakna` + calculator view (D, E)
6. Data-quality report (G)
7. Deployed on Render (H)

**— MVP line —**

8. Decision list and detail views, `/beslut`, `/ansokan/{id}`
9. Analysis report + `berakning` table, `/statistik` + statistics view
10. Exploratory testing notes, demo polish

---

## 15. Definition of done

- Every rule R1–R9 and decision D-01–D-23 has at least one passing test, cited by ID.
- `uv run pytest` is green from a fresh clone without Docker (DB tests skip), and green with `TEST_DATABASE_URL`.
- `generate-data` → `load-db` → `run-engine --source db` → `bi-report` works end to end locally.
- The deployed app gives 36,000 kr `BEVILJAD` for the worked example.
- Docs are in step with the code: rules, data model, decision log, `openapi.yaml`, README run commands.
- Each step is on its own branch, with a compare link and a ready-to-paste PR title and description.
  Nothing is pushed to `main`; nothing is committed without being asked.
