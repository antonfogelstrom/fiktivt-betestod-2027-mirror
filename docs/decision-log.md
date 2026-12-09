# Decision log: interpretations of the rules

The source (workshop page, steps 3–4) leaves these questions open. Each entry is an
**ASSUMPTION** until the team confirms it, then it changes to **CONFIRMED**.
Code and tests cite the ID (e.g. `# D-04`).

Relevant 2027 dates: Easter Sunday 28 March, 1 May is a Saturday,
Ascension Day is **Thursday 6 May**. 15 April is a Thursday and 10 May a Monday.

| ID | Rule | Question | Decision | Status |
|---|---|---|---|---|
| D-01 | R1 | What is a valid farm number? | Exactly `^FG-\d{5}$`. A farm number missing from `gard` → rejected under R1. | ASSUMPTION |
| D-02 | R1 | Is "before 1 January 2027" strict? | Yes: `registrerad_datum <= 2026-12-31`. | ASSUMPTION |
| D-03 | R2 | How are late working days counted? | Mon–Fri excluding Swedish public holidays, counted from 16 April up to and including `inkommen_datum`. 16 April = 1 day (1%). 10 May is accepted = 16 days (16%, the maximum). 6 May does not count. | ASSUMPTION |
| D-04 | R2 | Application before 1 March? | Rejected under R2 (outside the window). | ASSUMPTION |
| D-05 | R3 | DE factor for `NOT_UNDER_6M`? | 0.4 per animal. Not in the source. | ASSUMPTION: **needs confirming** |
| D-06 | R4 | Boundaries at 50 ha and 100 ha? | Hectares 0–50 pay 1,200 kr, >50–100 pay 600 kr, >100 pay 0 kr. Over 100 ha is **not** a rejection and not `DELVIS` (it's the rule, not a reduction). Max = 60,000 + 30,000 = 90,000 kr before the cap. | ASSUMPTION |
| D-07 | R5 | Which area is density measured against? | `betesmark_ha`. Eligible area = `min(ha, DE/0.2)`. Area is not rounded. | ASSUMPTION |
| D-08 | R6 | Cap with several farms/applications per applicant? | Approved applications are sorted by `inkommen_datum`, then `ansokan_id`, and filled in that order until 80,000 kr is reached. Later ones are reduced or get 0 kr. | ASSUMPTION |
| D-09 | R7 | What happens to older duplicates? | Latest `inkommen_datum` counts; on the same date, highest `ansokan_id`. Older ones get `AVSLAG` with reason `R7` (they stay in `beslut`). | ASSUMPTION |
| D-10 | R8 | "Whole application period" = ? | `eko_fran <= 2027-03-01` and (`eko_till` empty or `>= 2027-04-15`). Empty `eko_fran` = not organic. | ASSUMPTION |
| D-11 | R9 | Amount under 500 kr? | `AVSLAG`, `belopp_kr = 0`, reason `R9`. No payout row. | ASSUMPTION |
| D-12 | R9 | Who fills `utbetalning`? | The developer track. One row per decision with `belopp_kr >= 500` and `utbetald_datum = 2027-12-20`. | ASSUMPTION |
| D-13 | All | Order of calculation? | See "Order of calculation" in [rules.md](rules.md). The cap (R6) comes last before R9. | ASSUMPTION |
| D-14 | Data | Invalid values (negative/missing area, missing date)? | `AVSLAG` with reason `DATA:<field>`. 0 animals is checked as R3 (0 DE < 5) if the application is otherwise valid. | ASSUMPTION |
| D-15 | Decision | What does `DELVIS` mean? | Amount > 0 but lower than it would be without R5, the R2 reduction or R6. Otherwise `BEVILJAD`. | ASSUMPTION |
| D-16 | Decision | Format of `orsak`? | Rule codes separated by `;`, e.g. `R5;R2:-3%;R6`. Empty for a full `BEVILJAD`. | ASSUMPTION |
