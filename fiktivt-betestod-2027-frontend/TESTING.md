# Frontend: manual test checklist

Everything here is fictional. There is no Jest (it would be a new dependency), so the frontend
is tested by hand with this list (spec `plan/spec/10-frontend.md`, 7.8).

## How to run

```bash
cd fiktivt-betestod-2027-frontend
npm run web                              # against the local API (http://localhost:8000)
```

Start the backend first (see the README). The UI is in Swedish; button and tab names below are
quoted as shown in the app.

| # | Check | Expected |
|---|---|---|
| 1 | **Kalkylator**: press **Fyll i räkneexemplet**, then **Beräkna** | `BEVILJAD`, 36 000 kr, no reason codes, payout 2027-12-20; trace 21,5 DE, 30 ha |
| 2 | Date received `2027-05-06` | `DELVIS` with `R2:-14%` and the "14 arbetsdagar" text |
| 3 | 40 ha with 6 cattle over 6 months, no other animals | `R5` (eligible area 30 ha) |
| 4 | Pasture `-5` | `AVSLAG`, `DATA:betesmark_ha` (D-14, D-17) |
| 5 | Turn **Gården är registrerad** off | `AVSLAG`, `R1` |
| 6 | Date received `2027-02-30`, or letters in an animal count | 422: the server's message appears under the field; letters in a number field are stopped before sending |
| 7 | **Beslut**: decision, county and reason chips; **Visa fler** | The list and "Visar N av M" follow the filters; Visa fler appends 50 rows and disappears at the end |
| 8 | **Beslut**: tap a row, then **← Tillbaka** | The detail shows applicant, farm, animals, decision, reasons, trace and payout; Tillbaka returns to the same filters and rows |
| 9 | **Statistik** | Totals match `GET /statistik` (`curl $API/statistik`) |
| 10 | Stop the API and reload | "API:et vaknar" after 3 s, then "API:et svarar inte" with **Försök igen**; after starting the API, Försök igen fills the Beslut and Statistik tabs |
| 11 | Narrow (mobile) browser window, about 375 px | Fields wrap, county chips scroll sideways, nothing is cut off |
