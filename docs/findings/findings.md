# Findings: where things were hard

> Everything here is fictional. This log collects the difficulties we ran into, so we can
> discuss them at the demo and improve the brief, the rules and the way we work.
>
> Two categories:
> 1. **Rules**: places where rules R1–R9 were unclear, incomplete or contradictory.
> 2. **Project and Claude Code**: difficulties in the overall project and in working with Claude Code.
>
> Format: one row per finding, with an ID (`F-R-nn` for rules, `F-P-nn` for project),
> what was hard, and how it was resolved. Rule findings link to the rule (`R1`–`R9`) and
> the decision (`D-nn`) in [decision-log.md](../decision-log.md) that resolved them.

## 1. Difficulties in the rules

Every `D-nn` in the decision log exists because the source left a question open.
These are the ones that caused real difficulty.

| ID | Rule | Difficulty | Resolution |
|---|---|---|---|
| F-R-01 | R1 | "Valid farm number" had no definition, and "before 1 January 2027" could be read as strict or inclusive. | D-01 (exact format `FG-12345`), D-02 (strict). |
| F-R-02 | R2 | "Late working day" needed a calendar: which days count, from when, and whether public holidays (Ascension Day, 6 May) are excluded. Applications before 1 March weren't covered at all. | D-03, D-04. |
| F-R-03 | R3 | The DE factor for cattle under 6 months had to be confirmed against the DE table. | D-05. |
| F-R-04 | R4 | The boundaries at 50 ha and 100 ha were ambiguous, and so was whether more than 100 ha is a rejection or just a limit. | D-06. |
| F-R-05 | R5 | It wasn't clear which area density is measured against, whether area is rounded, or whether R5 "counts" when it doesn't change the amount. | D-07, D-22, D-23. |
| F-R-06 | R6 | The cap is per applicant, but an applicant can have several farms and applications: how do you share out 80,000 kr? What if the cap leaves less than 500 kr? | D-08, D-20. |
| F-R-07 | R7 | "The latest counts" didn't say what happens to older applications, which applications compete, or how to break ties on the same date. | D-09, D-18. |
| F-R-08 | R8 | "Certified for the whole application period" needed concrete date limits and rules for empty dates. | D-10. |
| F-R-09 | R9 | The rules didn't say whether an amount under 500 kr is a rejection or just not paid, or who creates payout rows. | D-11, D-12. |
| F-R-10 | All | The source gives no order of calculation, and the order changes the amount (cap before or after the reduction, rounding, organic supplement). | D-13, D-22. |
| F-R-11 | Data | Invalid input (missing or negative area, 0 ha, missing date, several invalid fields) isn't covered by any rule. | D-14, D-17, D-19. |
| F-R-12 | Decision | `DELVIS` and the format of `orsak` weren't defined, so the decision outcome itself needed rules. | D-15, D-16, D-21. |

<!-- Add new rule findings here: | F-R-nn | Rn | Difficulty | Resolution (D-nn) or OPEN | -->

## 2. Difficulties in the project and in working with Claude Code

| ID | Area | Difficulty | Resolution / lesson |
|---|---|---|---|
| F-P-01 | Tooling | The remote is Forgejo (codefloe.com), so `gh` doesn't work for PRs. | Push a branch and share the compare link (see CLAUDE.md). |
| F-P-02 | Encoding | On Windows PowerShell 5.1, `Get-Content` showed the UTF-8 docs garbled (`stÃ¶d`, `â€“`), because it reads files as ANSI by default. | Read with `-Encoding utf8` or use Claude's Read tool. |
| F-P-03 | Claude Code / teamwork | **Major.** The agents tend to do more than we ask for unless the prompt and instructions are tightly framed. Working alone this is usually manageable, but in a group everyone's prompts run against the same shared instructions, so any vagueness there (CLAUDE.md, rules, spec) shows up as scope creep. | Keep the Claude-related files (CLAUDE.md, plan, spec) explicit and unambiguous. Write concise prompts with a clear scope. Follow a rigid method: plan in detail first, get the plan approved, then build. Detailed planning is key. |
| F-P-04 | Claude Code / accuracy | When Claude was asked to create this findings document, it filled section 2 with findings of its own that the team hadn't reported, presenting made-up or unconfirmed entries as team findings. | Review everything Claude writes before accepting it. Tell it explicitly to record only what the team reports, and to leave sections empty instead of filling them itself. |

<!-- Add new project findings here: | F-P-nn | Area | Difficulty | Resolution / lesson or OPEN | -->
