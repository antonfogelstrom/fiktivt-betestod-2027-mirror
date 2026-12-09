# Memory: progress log

Read this first when you pick the work back up. Plan: [roadmap.md](roadmap.md).
Newest entry on top.

## 2026-12-09: Spec split per issue

`plan/spec.md` is now a short index: issue table, 0.2 precedence, 0.3 departures, dependency
direction, the pytest rule, and open point 12.2. Each open issue has its own file in `plan/spec/`
(`06-decisions.md` … `13-deploy.md`). Each file starts with the files the issue owns and ends with its test files.
Section numbers are unchanged, so "spec 3.4" still points to one place (`08-engine.md`).
Open point 12.1 is now in `10-frontend.md` and 12.3 in `13-deploy.md`. `plan/plan.md` §1 links to `spec/06-decisions.md`.
Not committed.

**Stale, kept as written:** spec 7.1 and 12.1 come from before #14 (night-pasture UI merged) and
#15 (CLAUDE.md: design system as a style guide only, rebuilt with RN primitives).

## 2026-12-09: Milestone "Decisions final, build spec written" (`plan/spec.md`)

**Decision:** the team adopted every recommendation (D-17–D-23, C-1–C-6). This was stated in `task.md`;
issue #6 has no comments. The final decision-log wording is in spec §0.1, ready to paste into
`docs/decision-log.md` (that is issue #6 itself; not done yet).

**Repo state at the time** (I'm on branch `dev_magiclee`, which is the same as `main` @ `c35a890`):
- Phase 1 is merged (#4):
  - `scripts/generate_data.py`, `scripts/load_data.py`, `db/schema.sql`, `tests/test_data.py`;
  - `render.yaml` runs `load_data.py` before uvicorn.
- The plan is on main (#5) at `plan/plan.md`.
- Open branch `frontend-ui-refresh` ("My"): a custom night-pasture theme, *not* the design system.

**Written:**
- `plan/spec.md` (untracked): the normative build spec.
- `plan/plan.md` (modified, uncommitted): status lines point to the spec.

**Key spec choices that differ from the plan (spec §0.3):**
- Scripts live in `scripts/` (`run_engine.py`, `bi_report.py`), not `app/cli.py`.
- Render start command: `load_data.py && run_engine.py --source db && uvicorn`.
- The API recomputes in memory from the input tables; it never reads `beslut`.

**Spec facts worth remembering:**
- Schema: `test_schema_columns_match_csv_headers` reads the first word of each line. So column
  definitions stay on one line, and table constraints start with `CONSTRAINT` (that test must skip them).
- Adding generator cases (N1–N11) reshuffles every `ansokan_id`, so never hardcode seed IDs.
- API test fixture: `tests/fixtures/minimal/` with A-0001 36000 BEVILJAD, A-0002 34920 DELVIS `R2:-3%`,
  A-0003 R1 (`FG-1234`). The OpenAPI examples equal these outputs.
- Decimal at the API: in = `float` → `Decimal(str(x))`; out = `float()` for display; money is always `int`.
- `TestClient(app)` without `with` skips the lifespan, so tests must override `get_store`.
- `GARDSNUMMER_RE` uses `[0-9]`, not `\d` (which matches Unicode digits).

**Open (spec §12):**
1. Design system vs custom theme vs CLAUDE.md rule 1. This blocks the visuals of #10.
2. Issue texts #7, #8 and #12 still say `app.cli`.
3. The Render Postgres major version.

**Next:** issue #6 (paste spec §0.1 into decision-log, `berakning` in data-model) on its own branch, then #7 / #8 / #11.

## 2026-12-09: Issues A–H created on CodeFloe

The token now has issue scope. Work items are open as issues on CodeFloe, and their cross-references are resolved:

| Item | Issue | Branch |
|---|---|---|
| A: Decision log D-17–D-23 + `berakning` table | #6 | `decisions-d17-d23` |
| B: Phase 1, review/merge `phase-1-test-data` + gaps | #7 | `phase-1-test-data` |
| C: Engine `berakna_stod` | #8 | `engine-berakna-stod` |
| D: API (spec first) | #9 | `api-berakna-beslut` |
| E: Frontend (design system) | #10 | `frontend-views` |
| F: Tester track (56 cases) | #11 | `tester-edge-cases` |
| G: BI reports | #12 | `bi-reports` |
| H: Deploy + demo | #13 | `deploy-and-demo` |

Issue numbers start at #6 because #1–#5 are PRs (they share the numbering).
No labels, milestones or assignees were set. Next step: team sign-off on D-17–D-23 (#6).

## 2026-12-09: Issues A–H prepared, blocked on the token (resolved above)

**Repo changes noticed (not made by me):**
- The plan now lives at `plan/plan.md` on branch `dev_magiclee` (commit `a718412`, pushed).
  There is no `plan.md` at the root any more; links in roadmap.md and the entries below that say `plan.md` mean that file.
- `main` @ `7d55232` (#3). CLAUDE.md now says **all UI must use Jordbruksverket's design system v23.4.5**.
- **Phase 1 already exists** on `origin/phase-1-test-data` (Daniel Andersson, `53dddc9`, not merged):
  - `scripts/generate_data.py`, six CSVs, `db/schema.sql`, `scripts/load_data.py`, `tests/test_data.py`;
  - `psycopg[binary]`;
  - `render.yaml` runs the loader before the API on every start.
  - `phase-2-tracks` built Phase 2 (`4f8a3ee`), then reverted it (`e674acf`); its head equals Phase 1.

**Issues:**
- The CodeFloe token in `../pwd.md` has **no issue scope**: `read:issue` gives 403. It has repo push access.
  Opening issues needs `write:issue`.
- Ready to run: `/private/tmp/claude-501/s/954853356667/scratchpad/issues/create_issues.py`
  (`--dry-run` writes `preview.md`). It creates A–H in order with real `#` cross-references.
  The token goes to curl via stdin. Scratch files may be wiped on reboot.
- Issue B was reworded to "review and merge `phase-1-test-data`, then close the gaps":
  D-17 zero area, the D-20 cap cases, the D-22 rounding trap, BI extras, the `data/README.md` answer key, schema CHECKs.
- Issue E now includes the design-system requirement.
- System Python has no CA certificates (`urllib` fails TLS), so use `curl` for HTTPS.

## 2026-12-09: Milestone "Implementation plan drafted" (`plan.md`)

**Done:**
- Wrote `plan.md`, the detailed implementation plan (no code yet). It covers:
  - the decisions to sign off: D-17–D-23 + choices C-1–C-6;
  - the architecture: one pure engine, with CSV, DB, API and tests as callers;
  - eight branches/PRs (A–H) with their order;
  - the generator spec with a planted-anomaly table;
  - the schema constraints;
  - the 14-step engine algorithm;
  - the API endpoints (spec first; CORS needs POST + Content-Type; generalised contract test);
  - the frontend views, the BI checks and analysis, and the `edge_cases.csv` format;
  - 56 hand-computed test cases (section 9.3);
  - risks, the scope cut line, and the definition of done.
- The proposals in `roadmap.md` were superseded. `plan.md` §1 is now the single source for D-17–D-23,
  and `roadmap.md` points to it. Changes from the first draft:
  - **D-19:** bad `djur` rows are stopped at the boundary (DB CHECK / API 422), not in the engine.
  - **D-20:** under-500 kr applications don't use cap room.
  - **D-21:** `R8` is *not* listed in `orsak`.
  - **D-23 (new):** R5 counts only when it lowers the amount.
- Cross-checked all 56 expected values in 9.3 with a throwaway scratch script.
  It is not in the repo and not fully independent (same author).
- Local tools: Python 3.11.9, uv 0.13, Node 24, Docker 29. **No local Postgres** → Docker `postgres:17`.

**Facts worth remembering:**
- `6/0.2 == 30.0` in float, so the R5 boundary doesn't expose float bugs.
- **TC-RND-01** does expose them: 20.25 ha, organic, 10 late days gives 25,150.5, and the correct
  half-up result is 25,151. A float calculation gives `25150.4999…`, and `round()` gives 25,150.
- Contract test today calls every operation with no body and compares with the 200 example,
  so it breaks for POST and path parameters. It needs to be generalised (plan §7.7).
- CORS only allows GET today.

**Waiting on the team / user:**
1. Sign-off on D-17–D-23. D-18 (R7 pool) and D-20 (cap vs R9) change amounts.
2. Approval of the `psycopg[binary]` dependency, the Docker Postgres, and the 7th table `berakning` (C-1).
3. Then branch A (`decisions-d17-d23`), then B, C and F in parallel.

`plan.md`, `roadmap.md`, `memory.md` and `task.md` are untracked; nothing committed.

## 2026-12-09: Milestone "Project understood, roadmap written"

**State of the repo** (main @ `31720cd`, pulled):
- Phase 0 is done: docs (`rules.md`, `data-model.md`, `decision-log.md` with D-01–D-16, all CONFIRMED),
  `render.yaml`, and a hello-betestod smoke test: `openapi.yaml` (`/health`, `/hello`) → FastAPI
  (`fiktivt-betestod-2027-backend/app/main.py`, contract test) → Expo (`App.js` calls `/hello`).
- No `data/` folder, no generator, no `berakna_stod`, no DB code yet. `DATABASE_URL` is set in render.yaml but unused.

**Done in this session:**
- Read all docs and code; wrote `roadmap.md` (phases 1–3, track tasks).
- Checked the 2027 calendar facts in the decision log: 15 April = Thursday, 10 May = Monday,
  Ascension Day = 6 May, so 16 April–10 May = 16 working days (D-03 holds).
- Found gaps in the rules, proposed as D-17–D-22 in `roadmap.md` (zero area, whether a rejected
  later application supersedes older ones, bad `djur` rows, cap pushing under 500 kr, `orsak` format,
  Decimal + half-up rounding). **Not yet in decision-log.md; waiting for team sign-off.**

**Next:**
1. Team decides D-17–D-22 (D-18 is the real judgement call) → add to `docs/decision-log.md`.
2. Phase 1 plan in plan mode: generator (seed 2027), six CSVs; ask before adding a Postgres driver.
3. Developer track: worked-example test first, then `berakna_stod`.

`roadmap.md`, `memory.md` and `task.md` are untracked; nothing committed.
