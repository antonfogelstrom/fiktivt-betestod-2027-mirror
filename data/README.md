# Test data: Fiktivt betesstöd 2027

Everything here is fictional. **This file is generated: do not edit it by hand.** To change the
data, change `fiktivt-betestod-2027-backend/scripts/generate_data.py`, run
`uv run python scripts/generate_data.py` in `fiktivt-betestod-2027-backend/` and commit the result.

## Files

One CSV for each of the six tables in [docs/data-model.md](../docs/data-model.md), made by a
deterministic generator (seed 2027): 400 `sokande`, 550 `gard`, 600 `ansokan` and
1175 `djur` rows. `beslut.csv` and `utbetalning.csv` hold only a header until the engine has
run. The seventh table, `berakning`, has no CSV. `scripts/load_data.py` loads the CSVs into
PostgreSQL.

- UTF-8, comma-separated, one header row.
- Dates are ISO (`YYYY-MM-DD`). Decimals use a point (`20.25`).
- An empty field means no value (NULL).

**Excel with Swedish settings** expects semicolons and decimal commas. Opened with a
double-click, each row ends up in one cell and decimals can turn into dates. Import the file
instead: Data → From Text/CSV, file origin UTF-8, delimiter Comma.

## Answer key

Every deliberate case in the data, in the generator's order:

- `B`: valid data at a rule boundary.
- `P`: deliberate quality problems. Their row counts are the ones the generator prints.
- `C`: applicants whose farms together pass the 80,000 kr cap.
- `N`: the cases added for D-17–D-23 ([spec 07, 5.1](../plan/spec/07-test-data.md#51-new-cases-in-generatoradd_edge_cases)).

**Rows** counts the case's records in the table named. **Found by** is the BI data-quality
check ([12-bi.md, 9.2](../plan/spec/12-bi.md#92-data-quality-checks)) that must find every one
of them, or `engine` when only the calculation shows the case. A record can belong to more than
one case: N3, for example, is also one of the late applications in P03. A case may also show up
in checks other than the one named.

| ID | Case | Rules | Rows | Found by |
|---|---|---|---|---|
| B01 | Worked example in rules.md: 30 ha, 21.5 DE | R3, R4 | 1 ansokan | engine |
| B02 | 50 ha: top of the first rate tier | R4, D-06 | 1 ansokan | engine |
| B03 | 50.1 ha: 0.1 ha at 600 kr/ha | R4, D-06 | 1 ansokan | engine |
| B04 | 75 ha: second rate tier | R4, D-06 | 1 ansokan | engine |
| B05 | 100 ha: top of the second tier, one farm over the cap | R4, R6, D-06 | 1 ansokan | engine |
| B06 | 140 ha: nothing above 100 ha, one farm over the cap | R4, R6, D-06 | 1 ansokan | engine |
| B07 | Organic from 1 March 2027 | R8, D-10 | 1 ansokan | engine |
| B08 | Organic from 2 March 2027: starts too late | R8, D-10 | 1 ansokan | engine |
| B09 | Organic until 15 April 2027 | R8, D-10 | 1 ansokan | engine |
| B10 | Organic until 14 April 2027: ends too early | R8, D-10 | 1 ansokan | engine |
| B11 | Farm registered 31 December 2026: accepted | R1, D-02 | 1 ansokan | engine |
| B12 | Farm registered 1 January 2027: too late | R1, D-02 | 1 gard | DQ-06 |
| B13 | Received 28 February 2027: before the window | R2, D-04 | 1 ansokan | DQ-07 |
| B14 | Received 1 March 2027: first day of the window | R2, D-04 | 1 ansokan | engine |
| B15 | Received 15 April 2027: last day without a reduction | R2, D-03 | 1 ansokan | engine |
| B16 | Exactly 5.0 DE: 8 NOT_UNDER_6M + 12 FAR_GET | R3, D-05 | 1 ansokan | engine |
| B17 | Exactly 0.2 DE/ha: 25 ha, 5 DE | R5 | 1 ansokan | engine |
| B18 | 0.4 ha: 480 kr, under the minimum | R9, D-11 | 1 ansokan | engine |
| B19 | 0.42 ha: 504 kr | R9, D-11 | 1 ansokan | engine |
| B20 | 0.5 ha: 600 kr | R9, D-11 | 1 ansokan | engine |
| B21 | Young cattle only: 15 NOT_UNDER_6M on 25 ha (6 DE) | D-05 | 1 ansokan | engine |
| P01 | duplicate applications for one farm | R7 | 30 ansokan | DQ-09 |
| P02 | malformed farm number | R1, D-01 | 20 ansokan | DQ-04 |
| P03 | late, 16 April-10 May | R2, D-03 | 8 ansokan | DQ-08 |
| P04 | late, after 10 May | R2 | 4 ansokan | DQ-07 |
| P05 | fewer than 5 DE | R3 | 8 ansokan | DQ-11 |
| P06 | low animal density, under 0.2 DE/ha | R5 | 8 ansokan | DQ-12 |
| P07 | missing betesmark_ha | D-14 | 3 ansokan | DQ-02 |
| P08 | missing inkommen_datum | D-14 | 3 ansokan | DQ-01 |
| P09 | zero or negative betesmark_ha | D-14, D-17 | 3 ansokan | DQ-03 |
| P10 | zero animals | D-14 | 3 ansokan | DQ-10 |
| C01 | Applicant whose farms are each under 80,000 kr but together over | R6, D-08 | 19 ansokan | engine |
| N1 | Zero area | D-17 | 1 ansokan | DQ-03 |
| N2 | Cap with an under-500 application in the middle (same applicant, 3 farms) | D-08, D-20 | 3 ansokan | engine |
| N3 | Rounding trap | D-22 | 1 ansokan | DQ-08 |
| N4 | Rounding before R9 | D-13, R9 | 1 ansokan | DQ-08 |
| N5 | Later application too late (same farm) | D-18 | 2 ansokan | DQ-09 |
| N6 | Later application without a date (same farm) | D-18 | 2 ansokan | DQ-09 |
| N7 | Density limit that doesn't change the amount | D-23 | 1 ansokan | DQ-12 |
| N8 | Two rows of one animal type | D-19 | 1 ansokan | DQ-19 |
| N9 | Area outlier | data quality | 1 ansokan | DQ-17 |
| N10 | Organic end date before start date | data quality, D-10 | 1 gard | DQ-13 |
| N11 | Applicant without farms | data quality | 1 sokande | DQ-15 |
