# CLAUDE.md: Fiktivt betesstöd 2027

We are a team covering all three workshop tracks: developer, BI and tester.

## Tools
This is a monorepo: everything below lives in this one git repo.
- Backend: Python 3.11 managed with uv (`pyproject.toml` + `uv.lock`, no requirements.txt), FastAPI, PostgreSQL, pytest (TestClient uses `httpx2`, not `httpx`). Lives in `fiktivt-betestod-2027-backend/`.
- Frontend: Expo (React Native), deployed as an Expo web static build. Lives in `fiktivt-betestod-2027-frontend/`. Add packages with `npx expo install`.
- API contract: OpenAPI spec shared by backend and frontend. Lives in `fiktivt-betestod-2027-openapi/openapi.yaml`. Spec first: change `openapi.yaml` before the endpoint; a backend test checks they match.
- Graphic profile: follow Jordbruksverket's design system (v23.4.5) as a visual style guide only: colours, typography, spacing and the look of components. Do **not** install or import its component library: it is built for the web DOM and isn't compatible with React Native. Rebuild the look with React Native primitives (`View`, `Text`, `Pressable`, `StyleSheet`). Reference: [Storybook](https://cdn.jordbruksverket.se/designsystem/23.4.5/package/storybook-static/?path=/docs/v%C3%A4lkommen-till-jordbruksverkets-komponentbibliotek--docs).
- Hosting: Render free tier, defined in `render.yaml` (Blueprint) at the repo root.
- Ask before adding dependencies.

## How we work
- Plan first (plan mode), get the plan approved, then build.
- Commit only when asked. Never push without being asked.
- Pushing and PRs: always create a new branch from the latest `origin/main`, named after
  the work, and push that (`git push -u origin <branch>`). Never push to `main` or reuse
  an existing branch.
- After pushing, open the PR yourself and share its link. The remote is Forgejo
  (codefloe.com), so `gh` doesn't work: call the Forgejo API with the codefloe.com
  credentials that git keeps in the macOS keychain (`git credential fill`). Never print,
  log or store them. Skip the create step if the branch already has an open PR. If the
  API call fails, fall back to sharing the compare link (`…/compare/main...<branch>`)
  with a ready-to-paste title and description.
  ```sh
  API=https://codefloe.com/api/v1/repos/antonfogelstrom/fiktivt-betestod-2027
  auth() { printf 'protocol=https\nhost=codefloe.com\n\n' | git credential fill \
    | awk '/^username=/{u=substr($0,10)} /^password=/{p=substr($0,10)} END{printf "user = \"%s:%s\"\n",u,p}'; }
  # 1. Already an open PR for the branch?
  auth | curl -sS --config - "$API/pulls?state=open&limit=50" \
    | jq -r '.[] | select(.head.ref=="<branch>") | .html_url'
  # 2. Create it. Build pr.json in a temp dir (not the repo) with jq:
  #    {title, body, head: "<branch>", base: "main"}
  auth | curl -sS --config - -X POST -H 'Content-Type: application/json' \
    --data @pr.json "$API/pulls" | jq -r .html_url
  ```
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
