# Frontend: manual test checklist

Everything here is fictional. There is no Jest (it would be a new dependency), so the frontend
is tested by hand with this list (spec `plan/spec/10-frontend.md`, 7.8).

## How to run

```bash
cd fiktivt-betestod-2027-frontend
npm run web                              # against the local API (http://localhost:8000)
EXPO_PUBLIC_API_MOCK=1 npm run web       # against built-in fixture data, no backend needed
```

Mock mode serves the fixed test data set from `plan/spec/09-api.md` 6.7: A-0001 BEVILJAD 36,000 kr,
A-0002 DELVIS 34,920 kr (`R2:-3%`) and A-0003 AVSLAG (`R1`). It is not an engine: `POST /berakna`
only answers the worked example, the `R1` case, the `DATA` cases and invalid dates, and returns a
501 message for anything else. The footer shows `MOCK` while it is on. Render never sets it.

The **Mock** column says whether a check can be done in mock mode; the others need the real API (#9).

| # | Check | Expected | Mock |
|---|---|---|---|
| 1 | Calculator: press **Fill worked example**, then **Calculate** | `BEVILJAD`, 36 000 kr, no reason codes, payout 2027-12-20; trace 21,5 DE, 30 ha | yes |
| 2 | Date received `2027-05-06` | `DELVIS` with `R2:-14%` and the "14 working days" text | no |
| 3 | 40 ha with 6 cattle over 6 months, no other animals | `R5` (eligible area 30 ha) | no |
| 4 | Pasture `-5` | `AVSLAG`, `DATA:betesmark_ha` (D-14, D-17) | yes |
| 5 | Turn **Farm registered** off | `AVSLAG`, `R1` | yes |
| 6 | Date received `2027-02-30`, or letters in an animal count | 422: the server's message appears under the field; letters in a number field are stopped before sending | yes |
| 7 | Decisions: decision, county and reason chips; **Load more** | The list and "Showing N of M" follow the filters; Load more appends 50 rows and disappears at the end | yes (3 rows, so no Load more) |
| 8 | Decisions: tap a row, then **Back** | The detail shows applicant, farm, animals, decision, reasons, trace and payout; Back returns to the same filters and rows | yes |
| 9 | Statistics | Totals match `GET /statistik` (`curl $API/statistik`) | yes (spec 6.7 example) |
| 10 | Stop the API and reload | "Waking up the API" after 3 s, then "API offline" with **Retry**; after starting the API, Retry fills the Decisions and Statistics tabs | no |
| 11 | Narrow (mobile) browser window, about 375 px | Fields wrap, county chips scroll sideways, nothing is cut off | yes |
