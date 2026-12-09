# fiktivt-betestod-2027

Experimentdag 2027. Everything here is fictional.

| Folder | What |
|---|---|
| `fiktivt-betestod-2027-openapi/` | API contract (`openapi.yaml`), spec first |
| `fiktivt-betestod-2027-backend/` | FastAPI, managed with uv |
| `fiktivt-betestod-2027-frontend/` | Expo app, deployed as a web static site |
| `data/` | Fictional test data (six CSVs, seed 2027) |
| `render.yaml` | Render Blueprint for both services and Postgres |

## Run locally

Backend (http://localhost:8000):

```bash
cd fiktivt-betestod-2027-backend
uv run pytest                                   # tests, incl. the OpenAPI contract test
uv run uvicorn app.main:app --reload --port 8000
```

At startup the API reads the input data and decides every application with the engine:
from Postgres if `DATABASE_URL` is set, otherwise from the CSVs in `DATA_DIR` (default
`data/`). It never reads the `beslut` table. Endpoints and examples:
[fiktivt-betestod-2027-openapi/openapi.yaml](fiktivt-betestod-2027-openapi/openapi.yaml).

Test data (Phase 1): six CSVs in `data/`, generated with seed 2027 (same output every run):

```bash
cd fiktivt-betestod-2027-backend
uv run python scripts/generate_data.py          # rewrites data/*.csv; commit the result
DATABASE_URL=postgresql://... uv run python scripts/load_data.py   # drop + recreate tables, COPY the CSVs
```

On Render, `load_data.py` runs before the API starts (see `render.yaml`), so the database
is reset to the CSVs on every start. Schema: `fiktivt-betestod-2027-backend/db/schema.sql`.

Frontend (calls http://localhost:8000 unless `EXPO_PUBLIC_API_URL` is set):

```bash
cd fiktivt-betestod-2027-frontend
npm install
npm run web                                     # Expo dev server; press w to open the browser
```

To work on the screens without a backend, run the frontend against built-in fixture data
(the three applications from `plan/spec/09-api.md` 6.7) with mock mode. The real API gives
the same answers for that data set (`tests/fixtures/minimal/`):

```bash
EXPO_PUBLIC_API_MOCK=1 npm run web
```

Manual test checklist: [fiktivt-betestod-2027-frontend/TESTING.md](fiktivt-betestod-2027-frontend/TESTING.md).
