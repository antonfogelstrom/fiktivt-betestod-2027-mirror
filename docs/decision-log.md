# Decision log: interpretations of the rules

The source (workshop page, steps 3–4) leaves these questions open. Each entry is an
interpretation: the question, the team's decision and its status. `CONFIRMED` means agreed
and binding for code, tests and data. `PROPOSED` means not yet agreed: nothing may depend on
it until it is confirmed (CLAUDE.md rule 2). Code and tests cite entries by ID (`D-nn`).
Worked examples for D-17 onwards follow the table.

Relevant 2027 dates: Easter Sunday 28 March, 1 May is a Saturday,
Ascension Day is **Thursday 6 May**. 15 April is a Thursday and 10 May a Monday.

| ID | Rule | Question | Decision | Status |
|---|---|---|---|---|
| D-01 | R1 | What is a valid farm number? | Exactly `^FG-\d{5}$`. A farm number missing from `gard` → rejected under R1. | CONFIRMED |
| D-02 | R1 | Is "before 1 January 2027" strict? | Yes: `registrerad_datum <= 2026-12-31`. | CONFIRMED |
| D-03 | R2 | How are late working days counted? | Mon–Fri excluding Swedish public holidays, counted from 16 April up to and including `inkommen_datum`. 16 April = 1 day (1%). 10 May is accepted = 16 days (16%, the maximum). 6 May does not count. | CONFIRMED |
| D-04 | R2 | Application before 1 March? | Rejected under R2 (outside the window). | CONFIRMED |
| D-05 | R3 | DE factor for `NOT_UNDER_6M`? | 0.4 per animal, as stated in the source's DE table. | CONFIRMED |
| D-06 | R4 | Boundaries at 50 ha and 100 ha? | Hectares 0–50 pay 1,200 kr, >50–100 pay 600 kr, >100 pay 0 kr. Over 100 ha is **not** a rejection and not `DELVIS` (it's the rule, not a reduction). Max = 60,000 + 30,000 = 90,000 kr before the cap. | CONFIRMED |
| D-07 | R5 | Which area is density measured against? | `betesmark_ha`. Eligible area = `min(ha, DE/0.2)`. Area is not rounded. | CONFIRMED |
| D-08 | R6 | Cap with several farms/applications per applicant? | Approved applications are sorted by `inkommen_datum`, then `ansokan_id`, and filled in that order until 80,000 kr is reached. Later ones are reduced or get 0 kr. | CONFIRMED |
| D-09 | R7 | What happens to older duplicates? | Latest `inkommen_datum` counts; on the same date, highest `ansokan_id`. Older ones get `AVSLAG` with reason `R7` (they stay in `beslut`). | CONFIRMED |
| D-10 | R8 | "Whole application period" = ? | `eko_fran <= 2027-03-01` and (`eko_till` empty or `>= 2027-04-15`). Empty `eko_fran` = not organic. | CONFIRMED |
| D-11 | R9 | Amount under 500 kr? | `AVSLAG`, `belopp_kr = 0`, reason `R9`. No payout row. | CONFIRMED |
| D-12 | R9 | Who fills `utbetalning`? | The developer track. One row per decision with `belopp_kr >= 500` and `utbetald_datum = 2027-12-20`. | CONFIRMED |
| D-13 | All | Order of calculation? | See "Order of calculation" in [rules.md](rules.md). The cap (R6) comes last before R9. | CONFIRMED |
| D-14 | Data | Invalid values (negative/missing area, missing date)? | `AVSLAG` with reason `DATA:<field>`. 0 animals is checked as R3 (0 DE < 5) if the application is otherwise valid. | CONFIRMED |
| D-15 | Decision | What does `DELVIS` mean? | Amount > 0 but lower than it would be without R5, the R2 reduction or R6. Otherwise `BEVILJAD`. | CONFIRMED |
| D-16 | Decision | Format of `orsak`? | Rule codes separated by `;`, e.g. `R5;R2:-3%;R6`. Empty for a full `BEVILJAD`. | CONFIRMED |
| D-17 | R5/D-14 | Pasture area of 0 ha? | Invalid data: `AVSLAG`, reason `DATA:betesmark_ha`. `betesmark_ha` must be > 0. | CONFIRMED |
| D-18 | R7 | Which applications compete to be "the latest"? | Only applications that passed the data check (D-14) and R1. Among those, the latest counts (D-09), **even if it is then rejected under R2 or R3**; the older ones get `R7`. An application without a date or with an invalid farm number never supersedes another. | CONFIRMED |
| D-19 | D-14 | Several invalid fields? Invalid animal rows? | All DATA codes are listed, in field order: `DATA:inkommen_datum;DATA:betesmark_ha`. Unknown `djurslag` and a negative or non-integer `antal` are refused at the boundary (database CHECK, API 422) and never reach the calculation. Rows with the same `djurslag` are added together. | CONFIRMED |
| D-20 | R6/R9 | The cap leaves under 500 kr? Applications under 500 kr in the cap order? | An application whose amount after the cap is under 500 kr gets `AVSLAG`, 0 kr, and a reason ending in `R9` (e.g. `R6;R9`). **It uses none of the applicant's 80,000 kr**, so the next application in the cap order (D-08) can still use that room. | CONFIRMED |
| D-21 | D-16 | Which codes go into `orsak`? | Only rules that rejected the application or lowered the amount, in the order of calculation: `R5`, `R2:-N%`, `R6`, `R9`. A rejection in step 1 gives only its own code (`DATA:<field>`, `R1`, `R7`, `R2`, `R3`). An `R9` rejection keeps the earlier codes (e.g. `R2:-16%;R9`). `R8` and the 100 ha ceiling (D-06) are never listed. | CONFIRMED |
| D-22 | All | How are numbers handled? | Exact decimal arithmetic. Eligible area = `min(betesmark_ha, 5 × DE)` (the same as DE / 0.2). There is one rounding, in step 6, to whole kronor with halves rounded up (25,150.5 → 25,151). | CONFIRMED |
| D-23 | R5/D-15 | Does R5 count when it doesn't change the amount? | No. R5 counts (in `orsak` and for `DELVIS`) only when the R4 amount for the eligible area is lower than the R4 amount for `betesmark_ha`. Example: 150 ha with 24 DE gives 120 ha eligible; both are above 100 ha, so the amount is unchanged and R5 is not listed. | CONFIRMED |

## Worked examples (D-17–D-23)

The `TC-…` IDs are the tester track's cases (issue #11). Unless an example says otherwise, it
starts from the base case: applicant `S-0001`, farm `FG-10001` registered 2020-01-01, not
organic, application `A-0001` received 2027-04-02, 30 ha, 20 `NOT_OVER_6M` + 10 `FAR_GET`
= 21.5 DE. The base case gives `BEVILJAD`, 36,000 kr.

### D-17: 0 ha is invalid data

TC-D14-03: the base case with `betesmark_ha = 0` gives `AVSLAG`, 0 kr, `DATA:betesmark_ha`.
Without D-17 it would run on to 0 kr and be rejected under `R9`, which names the wrong cause.

### D-18: which applications compete under R7

- TC-R7-03: farm `FG-10001` has `A-0001` (received 2027-04-02) and `A-0002` (received
  2027-05-12). Both pass the data check and R1, so both compete. `A-0002` is the latest, so
  `A-0001` gets `AVSLAG`, `R7`. `A-0002` is then too late: `AVSLAG`, `R2`. Neither is paid.
- TC-R7-04: the same farm, but `A-0002` has no `inkommen_datum`. It fails the data check
  (`DATA:inkommen_datum`) and does not compete, so `A-0001` counts: `BEVILJAD`, 36,000 kr.

### D-19: several data errors, and animal rows

- TC-D14-04: the base case with both `inkommen_datum` and `betesmark_ha` empty gives `AVSLAG`,
  0 kr, `DATA:inkommen_datum;DATA:betesmark_ha`.
- Two `djur` rows on one application, 3 `NOT_OVER_6M` and 2 `NOT_OVER_6M`, count as
  5 × 1.0 = 5.0 DE, so R3 passes.
- A `djur` row with an unknown `djurslag` (such as `HAST`) or with `antal = -1` is refused by
  the database CHECK and by the API (422). The calculation never sees it.

### D-20: the cap and the 500 kr minimum

- TC-R6-02: applicant `S-0001` has two farms. `A-0001` (83.33 ha, 40 DE, received 2027-04-01)
  comes first in the cap order and gets 79,998 kr. `A-0002` (the base case) has 2 kr of room
  left. 2 kr is under 500 kr, so `AVSLAG`, 0 kr, `R6;R9`.
- TC-R6-05: three farms, one applicant, in cap order. A (82 ha, 40 DE, received 2027-04-01)
  gets 79,200 kr, `BEVILJAD`. B (0.30 ha, 5 DE, received 2027-04-02) comes to 360 kr:
  `AVSLAG`, `R9`, and it uses **no** room. C (the base case, received 2027-04-03) gets the
  800 kr that is left: `DELVIS`, `R6`. If B had used room, C would get 440 kr and be rejected
  under R9 too.

### D-21: what goes into `orsak`

- TC-D16-01: 150 ha, 18 DE, received 2027-04-20 (3 late working days). The eligible area of
  90 ha gives 84,000 kr instead of 90,000 (R5). × 0.97 = 81,480, and the cap lowers it to
  80,000: `DELVIS`, `R5;R2:-3%;R6`.
- TC-R9-03: 0.45 ha, 5 DE, received 2027-05-10: 540 × 0.84 = 453.6, rounded to 454, which is
  under 500 kr. `AVSLAG`, `R2:-16%;R9`: the R2 code is kept.
- TC-R8-01: organic from 2027-03-01 with no end date: 36,000 × 1.15 = 41,400 kr, `BEVILJAD`,
  empty `orsak`. R8 is never listed.
- TC-D14-05: farm number `FG-1234` and an empty area: `AVSLAG`, `DATA:betesmark_ha` only. The
  data check rejects it first, so R1 is never reached and is not listed.

### D-22: exact decimals, one rounding

- TC-RND-01: 20.25 ha, 5 DE, organic with no end date, received 2027-04-29 (10 late working
  days). The eligible area `min(20.25, 5 × 5)` = 20.25 ha gives 24,300 kr. × 1.15 × 0.90 =
  25,150.5, rounded half up to **25,151** kr: `DELVIS`, `R2:-10%`. Two common bugs give
  25,150 instead: binary floating point (25,150.4999…) and Python's `round()`, which rounds
  halves to even.
- TC-R9-04: 0.49 ha, 5 DE, received 2027-05-07 (15 late working days): 588 × 0.85 = 499.8,
  rounded to 500. Rounding (step 6) comes before R9 (step 8), so 500 kr is paid: `DELVIS`,
  `R2:-15%`.

### D-23: R5 counts only when it lowers the amount

- TC-R5-03: 150 ha, 24 DE, so 120 ha is eligible. Both 150 ha and 120 ha are over 100 ha, so
  R4 gives 90,000 kr either way and R5 does not count. The cap lowers it to 80,000:
  `DELVIS`, `R6`.
- TC-R5-04: 120 ha, 18 DE, so 90 ha is eligible: 84,000 kr instead of 90,000, so R5 counts.
  The cap lowers it to 80,000: `DELVIS`, `R5;R6`.
