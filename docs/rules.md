# Fiktivt betesstöd 2027: rules

> Everything here is fictional. No real agency code, SQL, requirements or data is used.
>
> Source: the workshop page "Experimentdag med Fiktiva verket och Claude Code", step 3.
> The text below is a **paraphrase**, not a verbatim copy. Interpretations the source
> leaves open are in [decision-log.md](decision-log.md) and referenced as `D-nn`.

## Rules

| Rule | Content | Decisions |
|---|---|---|
| **R1** Eligibility | The farm has a valid farm number (format `FG-12345`) and was registered before 1 January 2027. | D-01, D-02 |
| **R2** Application window | 1 March–15 April 2027. Applications up to 10 May are reduced by 1% per late working day. Later applications are rejected. | D-03, D-04 |
| **R3** Livestock | At least 5 livestock units (DE), otherwise rejected. | D-05, D-19 |
| **R4** Payment | 1,200 kr/ha up to 50 ha, 600 kr/ha for 50–100 ha, nothing above 100 ha. | D-06 |
| **R5** Density | At least 0.2 DE/ha. Below that, support is calculated only on the area the animals cover (DE / 0.2). | D-07, D-17, D-22, D-23 |
| **R6** Cap | At most 80,000 kr per applicant per year. | D-08, D-20 |
| **R7** One application per farm | One application per farm per year. If several arrive, the latest counts. | D-09, D-18 |
| **R8** Organic supplement | +15% if the farm is certified organic for the whole application period. | D-10 |
| **R9** Payout | By 20 December 2027. Amounts under 500 kr are not paid. | D-11, D-12, D-20 |

## Livestock units (DE)

| `djurslag` | DE per animal | Status |
|---|---|---|
| `NOT_OVER_6M` (cattle over 6 months) | 1.0 | Source |
| `FAR_GET` (sheep and goats) | 0.15 | Source |
| `NOT_UNDER_6M` (cattle under 6 months) | 0.4 | Source, see D-05 |

## Order of calculation

The order affects the amount, see D-13.

1. **Rejection checks**, in this order. The first hit gives `AVSLAG`:
   invalid data (D-14, D-17, D-19) → R1 → R7 (superseded application) → R2 (too early/too late) → R3.
   R7 compares only the applications that passed the data check and R1. Among those, the
   latest counts even if it is then rejected under R2 or R3 (D-18).
2. **Eligible area** (R5): `min(betesmark_ha, DE / 0.2)`, computed as `min(betesmark_ha, 5 × DE)`
   (D-22). R5 counts only when the step 3 amount for the eligible area is lower than for
   `betesmark_ha` (D-23).
3. **Base amount** (R4): the rate tiers applied to the eligible area.
4. **Organic supplement** (R8): × 1.15.
5. **Late reduction** (R2): × (1 − 0.01 × late working days).
6. **Rounding** to whole kronor, halves round up. This is the only rounding (D-22).
7. **Cap** (R6): shared out per applicant, see D-08.
8. **Minimum amount** (R9): under 500 kr gives `AVSLAG`, see D-11.

Steps 7 and 8 run together, one application at a time in the D-08 order. An application that
ends under 500 kr is rejected under R9 and uses none of the applicant's 80,000 kr, so the next
application can still use that room (D-20).

## Worked example (first test case)

- 30 ha of pasture, application received 2 April 2027, not organic.
- Animals: 20 cattle over 6 months + 10 sheep/goats = 20 + 1.5 = **21.5 DE**.
- Density 21.5 / 30 = 0.72 DE/ha ≥ 0.2. R5 does not apply (21.5 / 0.2 = 107.5 ha > 30 ha).
- 30 × 1,200 = **36,000 kr**, `BEVILJAD`.
