# Spec #13: Deploy and demo

> Everything here is fictional. This file is part of the
> [build specification](../spec.md), which holds the precedence rules,
> the departures from the plan, the dependency direction and the open points shared by all issues.
>
> **Issue:** [#13](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/13) · **Depends on:** #7–#12
> **Sections:** 10, and open point 12.3. They keep their numbers from the single-file spec,
> so a reference such as "3.4" points to one place in the whole specification.

## Files

`NEW` = to create, `CHG` = to change.

```
CLAUDE.md, README.md                                   CHG #13  (commands; README run section)
render.yaml                                            CHG #13
```

---

## 10. Deploy and demo

### 10.1 Startup sequence on Render

```
startCommand: uv run --no-dev python scripts/load_data.py
           && uv run --no-dev python scripts/run_engine.py --source db
           && uv run --no-dev uvicorn app.main:app --host 0.0.0.0 --port $PORT
```

1. `load_data.py` resets the six tables from the CSVs (existing behaviour) and creates an empty `berakning`.
2. `run_engine.py` fills `beslut`, `utbetalning` and `berakning`, so BI can query a fresh database at any time.
3. On startup the API reads the input tables and computes in memory ([6.2](09-api.md#62-store-and-startup-appstorepy)).

The tables reset on every restart. That is intended: the data is generated, and the results can always be recomputed.

### 10.2 `render.yaml` changes

- `startCommand` as in 10.1, with the comment updated.
- `DATABASE_URL` comment: "used by load_data.py, run_engine.py and the API".
- **Postgres version:** read the existing `betesstod-db` version in the Render dashboard and use
  the same major version locally (`docker run … postgres:<major>`). Add `postgresMajorVersion`
  to the Blueprint **only if it equals the existing one**: an existing database's version can't
  be changed by a Blueprint sync.
- Nothing changes in the static site.

### 10.3 Environment variables

| Variable | Where | Used by |
|---|---|---|
| `DATABASE_URL` | Render (from the database); local shell | `load_data.py`, `run_engine.py --source db`, API startup, `bi_report.py` |
| `TEST_DATABASE_URL` | Local shell only | Database tests (they are skipped without it). **Must point to a throw-away database:** the tests drop and recreate the tables. |
| `DATA_DIR` | Optional | API startup without a database (default `<repo>/data`) |
| `CORS_ALLOW_ORIGIN_REGEX` | Render | unchanged |
| `EXPO_PUBLIC_API_URL` | Render static site (build time) | unchanged |

### 10.4 Smoke test after deploy (`docs/demo.md` checklist)

1. `GET /health` → `{"status":"ok"}`.
2. `POST /berakna` with the worked example → `36000`, `BEVILJAD`.
3. `GET /statistik` → `antal_ansokningar` equals the row count of `ansokan.csv`.
4. The deployed frontend's calculator works, which proves the CORS preflight works from the real origin.
5. The Render log shows `loaded N rows` and the `run_engine` summary.

The demo script itself is plan 11.3, unchanged.

---

## 12.3 Open point: Postgres major version

Not covered by the decision. Read the Postgres major version on Render from the dashboard (10.2).
