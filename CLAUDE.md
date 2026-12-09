# CLAUDE.md: Fiktivt betesstöd 2027

We are a team covering all three workshop tracks: developer, BI and tester.

## Tools
- Backend: Python 3.11, FastAPI, PostgreSQL, pytest. Lives in `backend/`.
- Frontend: Expo (React Native), deployed as an Expo web static build. Lives in `frontend/`.
- Hosting: Render free tier, defined in `render.yaml` (Blueprint).
- Ask before adding dependencies.

## How we work
- Plan first (plan mode), get the plan approved, then build.
- Commit only when asked. Never push without being asked.
- English for docs, comments and answers. Table and field names stay Swedish.

## Today's goals
1. Phase 0: CLAUDE.md, rules, data model, decision log, render.yaml.
2. Phase 1: test data (seed 2027, six CSVs in `data/`, loaded into Postgres).
3. Phase 2: tracks. Developer: `berakna_stod` + API. BI: data-quality report + analysis. Tester: ambiguities, Given/When/Then cases, edge-case CSV.
4. Phase 3: connect everything, deploy, prepare the demo.

## The world
- Rules R1–R9, livestock units and order of calculation: [docs/rules.md](docs/rules.md)
- Tables and fields: [docs/data-model.md](docs/data-model.md)
- Interpretations (`D-nn`): [docs/decision-log.md](docs/decision-log.md)

## Rules
1. **Everything is fictional.** Never use real agency code, SQL, requirements or data.
2. **Ask before building** when something is unclear. New interpretations go into the decision log before they're coded.
3. **Tests first.** The worked example (30 ha, 21.5 DE → 36,000 kr) is the first test.
4. **Cite rule IDs** (`R1`–`R9`, `D-nn`) in code, tests and `orsak`.
