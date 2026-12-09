# Spec #9: API

> Everything here is fictional. This file is part of the
> [build specification](../spec.md), which holds the precedence rules,
> the departures from the plan, the dependency direction and the open points shared by all issues.
>
> **Issue:** [#9](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/9) · **Depends on:** #8
> **Sections:** 6. They keep their numbers from the single-file spec,
> so a reference such as "3.4" points to one place in the whole specification.

## Files

`NEW` = to create, `CHG` = to change.

```
fiktivt-betestod-2027-openapi/openapi.yaml             CHG #9
fiktivt-betestod-2027-backend/
  app/main.py                                          CHG #9   (lifespan, routes, CORS)
  app/api_models.py                                    NEW #9
  app/store.py                                         NEW #9
```

---

## 6. API

### 6.1 Order of work

1. Change `openapi.yaml` (6.3–6.4), including the examples from 6.7.
2. Generalise the contract test, which goes red.
3. Add `api_models.py`, `store.py` and the routes, until it is green.
4. Write the API tests (6.8).

### 6.2 Store and startup (`app/store.py`)

- `Store` holds the `Dataset` and the `Resultat`, plus these indexes:
  - `per_id: dict[str, AnsokanVy]`, where `AnsokanVy` = ansokan, gard | None, sokande | None, djur list, Berakning and Utbetalning | None;
  - a precomputed `statistik`.
- `Store.lista(beslut, lan, orsak, limit, offset) -> (total, rows)` follows the filter rules in 6.3.
- `build_store()` reads `DATABASE_URL` if set (`database.read_dataset`), otherwise the CSVs in
  `DATA_DIR` (environment variable; default `<repo>/data`). It then runs `berakna_alla`.
  The API always recomputes in memory. It never reads `beslut` from the database, so the
  API and the database can only differ if the input data differs.
- `main.py` uses a FastAPI `lifespan` that calls `build_store()` and keeps it in `app.state.store`.
  If startup fails, the process exits, so Render shows a failed deploy.
- `get_store(request) -> Store` is the route dependency.

  **Pitfall:** `TestClient(app)` without `with` does **not** run the lifespan. Tests MUST
  override `get_store`. The existing `/health` and `/hello` tests don't use the store and
  keep working.

### 6.3 Endpoints

| Operation | Request | 200 response | Errors |
|---|---|---|---|
| `GET /health` (`health`) | — | unchanged | — |
| `GET /hello` (`hello`) | — | unchanged | — |
| `POST /berakna` (`berakna`) | body `BerakningRequest` | `BerakningResponse` | 422 |
| `GET /beslut` (`listBeslut`) | query: `beslut` (BeslutTyp), `lan` (Lan), `orsak` (string), `limit` (1–200, default 50), `offset` (≥ 0, default 0) | `BeslutLista` | 422 |
| `GET /ansokan/{ansokan_id}` (`getAnsokan`) | path `ansokan_id` (string) | `AnsokanDetalj` | 404 `{"detail": "ansokan not found"}` |
| `GET /statistik` (`getStatistik`) | — | `Statistik` | — |

Rules for `GET /beslut`:

- Items are ordered by `ansokan_id`.
- `total` counts every match before `limit` and `offset` are applied.
- **`orsak` filter:** an item matches parameter `p` if any code `c` in its `koder` has
  `c == p` or `c.startswith(p + ":")`. So `R2` matches `R2` and `R2:-3%`, and `DATA` matches both DATA codes.
- **`lan` filter:** the county of the farm (`gard.lan`).

### 6.4 Schemas (components in `openapi.yaml`)

`?` = optional; `|null` = may be null. All listed fields are `required` unless marked `?`.

**`BerakningRequest`**

| Field | Type | Notes |
|---|---|---|
| `ansokan.ansokan_id?` | string, max 20 | Default `"A-0000"` |
| `ansokan.gardsnummer` | string, max 50 | May be malformed (→ `R1`) |
| `ansokan.inkommen_datum` | date \| null | `null` → `DATA:inkommen_datum` |
| `ansokan.betesmark_ha` | number \| null, −1e6…1e6 | Negative, 0 or `null` → `DATA:betesmark_ha` |
| `gard` | object \| null | `null` = farm not registered → `R1` |
| `gard.registrerad_datum` | date | |
| `gard.eko_fran`, `gard.eko_till` | date \| null | |
| `djur` | array of `{djurslag: Djurslag, antal: integer ≥ 0}`, max 10 items | May be empty; duplicates are summed |

The API builds the engine's `Gard` from `gard` with `gardsnummer = ansokan.gardsnummer`,
`sokande_id = "S-0000"` and `lan = ""`.

**`Trace`**

`avslag_steg`, `forseningsdagar`, `de_totalt`, `stodberattigad_areal_ha`, `belopp_utan_r5`,
`grundbelopp`, `eko`, `belopp_fore_tak_kr`. Every field may be `null` (as in [2.4](08-engine.md#24-output-records)).
`Decimal` values are JSON **numbers**.

**`BerakningResponse`**

| Field | Type |
|---|---|
| `ansokan_id` | string |
| `beslut` | `BeslutTyp` |
| `belopp_kr` | integer |
| `orsak` | string |
| `koder` | string[] |
| `utbetalning` | `{utbetald_datum: date, belopp_kr: integer}` \| null |
| `berakning` | `Trace` |

**`BeslutRad`**

| Field | Type |
|---|---|
| `ansokan_id` | string |
| `gardsnummer` | string |
| `sokande_id` | string \| null |
| `namn` | string \| null |
| `lan` | `Lan` \| null |
| `beslut` | `BeslutTyp` |
| `belopp_kr` | integer |
| `orsak` | string |

`BeslutLista` = `{total, limit, offset, items: BeslutRad[]}`.

**`AnsokanDetalj`**

| Field | Type |
|---|---|
| `ansokan` | `{ansokan_id, gardsnummer, inkommen_datum \| null, betesmark_ha \| null}` |
| `gard` | `{gardsnummer, sokande_id, lan, registrerad_datum, eko_fran \| null, eko_till \| null}` \| null |
| `sokande` | `{sokande_id, namn, lan}` \| null |
| `djur` | `{djurslag, antal}[]` |
| `beslut` | `{beslut, belopp_kr, orsak, koder}` |
| `utbetalning` | `{utbetald_datum, belopp_kr}` \| null |
| `berakning` | `Trace` |

**`Statistik`**

| Field | Type | Rules |
|---|---|---|
| `antal_ansokningar` | integer | |
| `per_beslut` | `{beslut, antal, belopp_kr}[]` | Always 3 rows, in the order BEVILJAD, DELVIS, AVSLAG |
| `antal_utbetalningar` | integer | |
| `totalt_utbetalt_kr` | integer | |
| `per_lan` | `{lan \| null, antal, beviljade, belopp_kr}[]` | `beviljade` = BEVILJAD + DELVIS. Sorted by `belopp_kr` descending, then `lan` ascending, `null` last. Sorting by money avoids the Å/Ä/Ö code-point order. |
| `per_orsak` | `{kod, antal}[]` | `R2:-N%` is grouped as `R2:-%`. Sorted by `antal` descending, then `kod` ascending. |

`Djurslag`, `BeslutTyp` and `Lan` (the 21 counties) are enums in the spec.

### 6.5 Number conversion at the boundary

- **In:** `betesmark_ha` is declared `float | None` with `allow_inf_nan=False` and converted with
  `Decimal(str(x))`, the shortest round-trip text. So `20.25` → `Decimal("20.25")` and
  `83.33` → `Decimal("83.33")`; a test checks both.
- **Out:** trace decimals go through `float()` for JSON. They are for display only and are never
  read back into the calculation. Money is always an integer.

### 6.6 CORS

`allow_methods=["GET", "POST"]` and `allow_headers=["Content-Type"]`. The origin regex is unchanged.
A test sends a preflight request (`OPTIONS /berakna`, `Origin: http://localhost:8081`,
`Access-Control-Request-Method: POST`, `Access-Control-Request-Headers: content-type`) and
expects the origin to be allowed. An unknown origin is still refused.

### 6.7 Contract test and the fixed test data set

**Fixture:** `tests/fixtures/minimal/` holds the four input CSVs (plus header-only `beslut.csv`
and `utbetalning.csv`). It is read with `csv_files.read_dataset`, so the reader is tested too.

| Table | Rows |
|---|---|
| `sokande` | `S-0001, Agnes Backlund, Kalmar` · `S-0002, Hugo Ekstrand, Skåne` · `S-0003, Vera Sjöholm, Gotland` |
| `gard` | `FG-10001, S-0001, Kalmar, 2012-05-14, , ` · `FG-10002, S-0002, Skåne, 2015-03-01, , ` |
| `ansokan` | `A-0001, FG-10001, 2027-04-02, 30` · `A-0002, FG-10002, 2027-04-20, 30` · `A-0003, FG-1234, 2027-04-02, 30` |
| `djur` | Each application: `NOT_OVER_6M 20` and `FAR_GET 10` |

Results, which are the spec examples:

| | A-0001 | A-0002 | A-0003 |
|---|---|---|---|
| beslut | BEVILJAD | DELVIS | AVSLAG |
| belopp_kr | 36000 | 34920 | 0 |
| orsak | `""` | `R2:-3%` | `R1` |
| forseningsdagar | 0 | 3 | null |
| utbetalning | 2027-12-20, 36000 | 2027-12-20, 34920 | null |

`GET /statistik` example:

| Field | Value |
|---|---|
| `antal_ansokningar` | 3 |
| `per_beslut` | `[BEVILJAD 1 36000, DELVIS 1 34920, AVSLAG 1 0]` |
| `antal_utbetalningar` | 2 |
| `totalt_utbetalt_kr` | 70920 |
| `per_lan` | `[Kalmar 1/1/36000, Skåne 1/1/34920, null 1/0/0]` |
| `per_orsak` | `[R1 1, R2:-% 1]` |

The `POST /berakna` example request is the worked example (`gard.registrerad_datum` = 2012-05-14),
and its response is the [3.3](08-engine.md#33-worked-trace-the-first-test) trace.
`GET /ansokan/{ansokan_id}` has the path-parameter example `A-0002`.

**Generalised contract test** (`tests/test_openapi_contract.py`):

1. The set of (path, method) pairs in the app equals the set in the spec (as today).
2. For each operation:
   - substitute `in: path` parameters from their `example`;
   - add `in: query` parameters that have an `example`;
   - send `requestBody…example` as JSON if there is one;
   - run against `TestClient(app)` with `get_store` overridden by the fixture store;
   - expect status 200, and a body equal to the 200 `example`.
3. Every operation has a 200 example. The `422` and `404` responses listed in 6.3 are declared in the spec.

### 6.8 API tests (`tests/test_api.py`, using the fixture store)

| Test | Checks |
|---|---|
| `POST /berakna`, business-invalid input | Area −5 → `DATA:betesmark_ha`; `gard: null` → `R1`; `inkommen_datum: null` → `DATA:inkommen_datum` |
| `POST /berakna`, structurally invalid input | Unknown `djurslag`, `antal: -1`, `antal: 1.5`, date `2027-02-30` → 422 |
| `POST /berakna`, Decimal precision | `20.25` with organic, received 04-29 → 25151 (the rounding trap, end to end) |
| `GET /beslut` filters | `orsak=R2` → [A-0002]; `orsak=DATA` → []; `beslut=AVSLAG` → [A-0003]; `lan=Kalmar` → [A-0001]; `limit=1&offset=1` → [A-0002] with `total` 3; `lan=Narnia` → 422 |
| `GET /ansokan/A-9999` | 404 |
| CORS | The preflight tests from 6.6 |

---

## Tests

This issue's rows of the test inventory ([section 11](../spec.md#11-test-inventory)).

| File | Covers | Needs DB | Issue |
|---|---|---|---|
| `test_main.py` | `/health`, `/hello`, CORS (+ POST preflight) | no | existing / #9 |
| `test_openapi_contract.py` | Spec ⇔ app, examples (6.7) | no | #9 |
| `test_api.py` | 6.8 | no | #9 |
