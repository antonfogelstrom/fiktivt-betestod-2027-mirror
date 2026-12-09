# fiktivt-betestod-2027

Experimentdag 2027. Everything here is fictional.

| Folder | What |
|---|---|
| `fiktivt-betestod-2027-openapi/` | API contract (`openapi.yaml`), spec first |
| `fiktivt-betestod-2027-backend/` | FastAPI, managed with uv |
| `fiktivt-betestod-2027-frontend/` | Expo app, deployed as a web static site |
| `render.yaml` | Render Blueprint for both services and Postgres |

## Run locally

Backend (http://localhost:8000):

```bash
cd fiktivt-betestod-2027-backend
uv run pytest                                   # tests, incl. the OpenAPI contract test
uv run uvicorn app.main:app --reload --port 8000
```

Frontend (calls http://localhost:8000 unless `EXPO_PUBLIC_API_URL` is set):

```bash
cd fiktivt-betestod-2027-frontend
npm install
npm run web                                     # Expo dev server; press w to open the browser
```
