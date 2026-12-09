# Spec #6: Decision log D-17–D-23 and the `berakning` table

> Everything here is fictional. This file is part of the
> [build specification](../spec.md), which holds the precedence rules,
> the departures from the plan, the dependency direction and the open points shared by all issues.
>
> **Issue:** [#6](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/6) · **Depends on:** — (the decisions are final)
> **Sections:** 0.1. They keep their numbers from the single-file spec,
> so a reference such as "3.4" points to one place in the whole specification.

## Files

`NEW` = to create, `CHG` = to change.

```
docs/
  decision-log.md, rules.md, data-model.md             CHG #6
```

---

## 0.1 Decision record

The team adopted **every recommendation** in plan.md section 1 (D-17–D-23 and C-1–C-6).
The rows below are the final wording, written in the table format of `docs/decision-log.md`.
**Issue #6 pastes them in unchanged** before any code that depends on them is merged
(CLAUDE.md rule 2).

| ID | Rule | Question | Decision | Status |
|---|---|---|---|---|
| D-17 | R5/D-14 | Pasture area of 0 ha? | Invalid data: `AVSLAG`, reason `DATA:betesmark_ha`. `betesmark_ha` must be > 0. | CONFIRMED |
| D-18 | R7 | Which applications compete to be "the latest"? | Only applications that passed the data check (D-14) and R1. Among those, the latest counts (D-09), **even if it is then rejected under R2 or R3**; the older ones get `R7`. An application without a date or with an invalid farm number never supersedes another. | CONFIRMED |
| D-19 | D-14 | Several invalid fields? Invalid animal rows? | All DATA codes are listed, in field order: `DATA:inkommen_datum;DATA:betesmark_ha`. Unknown `djurslag` and a negative or non-integer `antal` are refused at the boundary (database CHECK, API 422) and never reach the calculation. Rows with the same `djurslag` are added together. | CONFIRMED |
| D-20 | R6/R9 | The cap leaves under 500 kr? Applications under 500 kr in the cap order? | An application whose amount after the cap is under 500 kr gets `AVSLAG`, 0 kr, and a reason ending in `R9` (e.g. `R6;R9`). **It uses none of the applicant's 80,000 kr**, so the next application in the cap order (D-08) can still use that room. | CONFIRMED |
| D-21 | D-16 | Which codes go into `orsak`? | Only rules that rejected the application or lowered the amount, in the order of calculation: `R5`, `R2:-N%`, `R6`, `R9`. A rejection in step 1 gives only its own code (`DATA:<field>`, `R1`, `R7`, `R2`, `R3`). An `R9` rejection keeps the earlier codes (e.g. `R2:-16%;R9`). `R8` and the 100 ha ceiling (D-06) are never listed. | CONFIRMED |
| D-22 | All | How are numbers handled? | Exact decimal arithmetic. Eligible area = `min(betesmark_ha, 5 × DE)` (the same as DE / 0.2). There is one rounding, in step 6, to whole kronor with halves rounded up (25,150.5 → 25,151). | CONFIRMED |
| D-23 | R5/D-15 | Does R5 count when it doesn't change the amount? | No. R5 counts (in `orsak` and for `DELVIS`) only when the R4 amount for the eligible area is lower than the R4 amount for `betesmark_ha`. Example: 150 ha with 24 DE gives 120 ha eligible; both are above 100 ha, so the amount is unchanged and R5 is not listed. | CONFIRMED |

| ID | Choice | Final |
|---|---|---|
| C-1 | Store intermediate amounts for BI | Yes: a 7th table `berakning` ([section 4.2](07-test-data.md#42-schema-changes-dbschemasql)) |
| C-2 | Postgres driver | `psycopg[binary]`, already added in Phase 1 (#4) |
| C-3 | JSON-schema validation in the contract test | No new dependency; examples are compared against a fixed test data set ([6.7](09-api.md#67-contract-test-and-the-fixed-test-data-set)) |
| C-4 | UI language | English labels, Swedish domain values |
| C-5 | Frontend navigation | No library; tabs switched with state |
| C-6 | Local Postgres | Docker, using the same major version as Render ([10.2](13-deploy.md#102-renderyaml-changes)) |

Also in this issue: `docs/data-model.md` gets the `berakning` table and the new constraints
from [4.2](07-test-data.md#42-schema-changes-dbschemasql).
