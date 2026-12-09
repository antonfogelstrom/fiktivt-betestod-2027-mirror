# Implementation specification: Fiktivt betesstöd 2027

> Everything here is fictional. This is the **build specification** for issues
> #6–#13. It refines [plan.md](plan.md) into exact names, types, formulas, file contents and
> tests. The rules themselves stay in [docs/rules.md](../docs/rules.md) and
> [docs/decision-log.md](../docs/decision-log.md).
>
> **Baseline:** `main` @ `c35a890` (Phase 1 merged in #4, plan in #5).
> **Status:** decisions final (2026-12-09). Ready to build, issue by issue.

The specification is split into **one file per issue** in [spec/](spec/). This page holds
what applies to all of them. Section numbers are kept from the single-file version, so a
reference such as "spec 3.4" still points to exactly one place; the table says which file.

## Issues

| Issue | Spec file | Sections | Depends on |
|---|---|---|---|
| [#6](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/6) Decision log D-17–D-23 and the `berakning` table | [06-decisions.md](spec/06-decisions.md) | 0.1 | — |
| [#7](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/7) Test data, schema and loader | [07-test-data.md](spec/07-test-data.md) | 4.2, 4.3, 5 | #6 |
| [#8](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/8) Engine `berakna_stod`, storage and `run_engine.py` | [08-engine.md](spec/08-engine.md) | 2, 3, 4.1, 4.4, 4.5 | #6 |
| [#9](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/9) API | [09-api.md](spec/09-api.md) | 6 | #8 |
| [#10](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/10) Frontend | [10-frontend.md](spec/10-frontend.md) | 7, 12.1 | #9 (the spec only, to start) |
| [#11](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/11) Tester track | [11-tester.md](spec/11-tester.md) | 8 | #6 (data), #8 (to go green) |
| [#12](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/12) BI track | [12-bi.md](spec/12-bi.md) | 9 | #7 (data quality), #8 (analysis), #9 (REC-06) |
| [#13](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/13) Deploy and demo | [13-deploy.md](spec/13-deploy.md) | 10, 12.3 | #7–#12 |

Sections 0, 1, 11 and 12 below apply to every issue. Each issue file starts with the files
it owns (from section 1) and ends with its test files (from section 11).

---

## 0. About this document

Section 0.1, the decision record, is in [06-decisions.md](spec/06-decisions.md#01-decision-record).

### 0.2 Precedence and language

When documents disagree, the first one in this list wins:

1. `docs/rules.md` and `docs/decision-log.md`
2. this specification (this page and the issue files in `spec/`)
3. `plan/plan.md`
4. the issue texts

**MUST** / **MUST NOT** are requirements; **SHOULD** is a strong default that may be broken
only with a reason given in the PR.

### 0.3 Where this spec departs from the plan and the issues

The plan was written before Phase 1 was merged. This spec follows the code as it is now:

| Plan / issue says | This spec | Why |
|---|---|---|
| `app/cli.py` with `generate-data`, `load-db`, `run-engine`, `bi-report` (#7, #8, #12) | Scripts in `fiktivt-betestod-2027-backend/scripts/`: `generate_data.py`, `load_data.py` (both exist), plus new `run_engine.py` and `bi_report.py` | Matches the Phase 1 convention |
| `app/testdata/generator.py` | `scripts/generate_data.py` (exists, extended in section 5) | Already merged |
| The API seeds the database in its own startup (plan 7.5) | Render's start command runs `load_data.py && run_engine.py && uvicorn`. The API only **reads** ([10.1](spec/13-deploy.md#101-startup-sequence-on-render)) | Phase 1 already reloads in the start command |
| `bi/sql/`, `bi/reports/` | Unchanged: `bi/sql/` and `bi/reports/` at the repo root | — |

---

## 1. Target repository layout

Each issue file lists the files it creates (`NEW`) or changes (`CHG`).

Dependency direction (MUST): `app/engine` imports only the standard library. `app/storage`
imports `app/engine` and `psycopg`. `app/store.py` imports both. `app/main.py` imports
`store`, `api_models` and `engine`. Scripts import from `app/`. Nothing imports from `scripts/`
except tests.

---

## 11. Test inventory

Each issue file lists its own test files.

`uv run pytest` MUST pass from a fresh clone with no database; the database tests are skipped.

---

## 12. Open points (not covered by the decision)

1. **Graphic profile:** see [10-frontend.md, 12.1](spec/10-frontend.md#121-open-point-graphic-profile).
   **This blocks the visual part of #10, but not its logic.**
2. **Issue texts.** #7, #8 and #12 still mention `app.cli` / `app/testdata`. This spec replaces
   them with `scripts/` (0.3). The issues can be edited to point here.
3. **Postgres major version** on Render: see [13-deploy.md, 12.3](spec/13-deploy.md#123-open-point-postgres-major-version).
