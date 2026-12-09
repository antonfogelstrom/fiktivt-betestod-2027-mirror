# Spec #10: Frontend

> Everything here is fictional. This file is part of the
> [build specification](../spec.md), which holds the precedence rules,
> the departures from the plan, the dependency direction and the open points shared by all issues.
>
> **Issue:** [#10](https://codefloe.com/antonfogelstrom/fiktivt-betestod-2027/issues/10) · **Depends on:** #9 (the spec only, to start)
> **Sections:** 7, and open point 12.1. They keep their numbers from the single-file spec,
> so a reference such as "3.4" points to one place in the whole specification.

## Files

`NEW` = to create, `CHG` = to change.

```
fiktivt-betestod-2027-frontend/
  App.js                                               CHG #10
  src/api.js, src/reasons.js, src/format.js            NEW #10
  src/theme.js                                         NEW #10  (7.1)
  src/screens/CalculatorScreen.js                      NEW #10
  src/screens/DecisionsScreen.js                       NEW #10
  src/screens/StatisticsScreen.js                      NEW #10
  src/components/…                                     NEW #10
```

---

## 7. Frontend

### 7.1 Coordination (do this first)

- Branch `frontend-ui-refresh` (`e565533`) rewrites `App.js` with a header, a footer and a
  custom "night pasture" colour theme. **#10 starts after that branch is merged, or is rebased onto it.**
- CLAUDE.md requires Jordbruksverket's design system v23.4.5, and the night-pasture theme does
  not follow it. The team must pick a direction (see 12.1).
  Until then, every colour, font size and spacing value goes through `src/theme.js`,
  so switching later means editing one file.
- **Design-system spike** (≤ 30 min, before building screens):
  1. Find the package name and what it ships (web components, CSS, tokens).
  2. Find out whether it works with `react-native-web` in an Expo web export.
  3. Report back. Adding the package needs approval (CLAUDE.md), and it is installed with `npx expo install`.

  Fallback: copy the tokens (colours, type scale, spacing) by hand from the Storybook page
  into `src/theme.js`. No package needed.

### 7.2 Structure

| File | Contents |
|---|---|
| `App.js` | Header; tab bar `Calculator` / `Decisions` / `Statistics` (`useState`); the active screen; the API status line (kept from today) |
| `src/api.js` | One function per operation (7.3) |
| `src/format.js` | `kr(n)` → `"36 000 kr"` via `Intl.NumberFormat('sv-SE')`; `ha(x)`; `date(s)` |
| `src/reasons.js` | `explain(kod)` → English text (7.7) |
| `src/screens/*.js` | One file per tab |
| `src/components/` | `DecisionBadge`, `ReasonList`, `TraceTable`, `Chip`, `Bar`, `ErrorBox` |

### 7.3 `src/api.js`

- Functions: `health()`, `berakna(body)`, `listBeslut({beslut, lan, orsak, limit, offset})`,
  `getAnsokan(id)`, `getStatistik()`.
- Each uses `fetch` with an `AbortController` timeout of **75 s** (a free-tier cold start
  takes about a minute).
- They throw `ApiError {status, detail}`. For a 422, `detail` is FastAPI's list of
  `{loc, msg}`, which the form shows next to the fields.
- `API_URL` is handled exactly as today: `process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000'`.

### 7.4 Calculator

**Fields:**

| Field | Default | Request mapping |
|---|---|---|
| Farm number | `FG-10001` | `ansokan.gardsnummer` |
| Farm registered (switch) | on | off → `gard: null` |
| Registration date | `2012-05-14` | `gard.registrerad_datum` |
| Organic from / to | empty | `gard.eko_fran` / `gard.eko_till`, empty → `null` |
| Date received | `2027-04-02` | `ansokan.inkommen_datum`, empty → `null` |
| Pasture (ha) | `30` | `ansokan.betesmark_ha`; a decimal comma is accepted and sent as a dot; empty → `null` |
| Cattle > 6 months / cattle < 6 months / sheep and goats | 20 / 0 / 10 | `djur` (rows with 0 are left out) |

**Behaviour:**

- Buttons: `Calculate`, `Fill worked example` (the defaults above), `Clear`.
- There is no client-side business validation. The server decides, so the D-14 cases stay
  visible in the demo. Only parsing errors (for example letters in a number field) block sending.
- The result card shows:
  - a `DecisionBadge`, whose text is `BEVILJAD` / `DELVIS` / `AVSLAG` (colour is never the only signal);
  - the amount;
  - a `ReasonList` of codes and explanations;
  - a `TraceTable`: livestock units, eligible area, R4 amount, organic yes/no, late working days, amount before cap;
  - the payout date, if any.

### 7.5 Decisions

- Filter row:
  - decision chips: All / BEVILJAD / DELVIS / AVSLAG;
  - a county chip list (21 counties + All), horizontally scrollable;
  - a reason chip list: All / DATA / R1 / R2 / R3 / R5 / R6 / R7 / R9.
- A list of 50 rows with `Load more`. Each row shows the ID, name, county, badge, amount and codes.
- Tapping a row opens a detail view inside the tab, with a `Back` button. It shows the
  applicant, farm, animals, decision, trace and payout from `GET /ansokan/{id}`.

### 7.6 Statistics

- Key figures: applications, payouts, total paid.
- Bars per decision type (count and kr).
- Top reasons (`per_orsak`).
- A county table (`per_lan`): applications, approved, kr.

Bars are `View`s with a percentage width. No chart library.

### 7.7 Reason texts (`src/reasons.js`, paraphrased from rules.md)

| Code | Text |
|---|---|
| `DATA:inkommen_datum` | The date received is missing (D-14). |
| `DATA:betesmark_ha` | The pasture area is missing, zero or negative (D-14, D-17). |
| `R1` | The farm is not eligible: invalid or unknown farm number, or registered on or after 1 January 2027. |
| `R7` | Replaced by a later application for the same farm. |
| `R2` | Received outside 1 March – 10 May 2027. |
| `R2:-N%` | Late: N working days after 15 April, so the amount is reduced by N%. |
| `R3` | Fewer than 5 livestock units. |
| `R5` | Too few animals for the area (under 0.2 livestock units per ha): support is paid for DE / 0.2 ha only. |
| `R6` | Reduced by the 80,000 kr cap per applicant. |
| `R9` | Amounts under 500 kr are not paid. |

### 7.8 Manual test checklist (`fiktivt-betestod-2027-frontend/TESTING.md`)

1. The worked example gives 36,000 kr BEVILJAD.
2. Received 2027-05-06 gives `R2:-14%`.
3. 40 ha with 6 cattle gives `R5`.
4. An area of −5 gives `DATA:betesmark_ha`.
5. Turning "farm registered" off gives `R1`.
6. 422 messages appear next to the fields.
7. The filters and `Load more` work.
8. The detail view and `Back` work.
9. The statistics totals match `GET /statistik`.
10. The cold-start message shows, and Retry works.
11. Everything works in a narrow (mobile) browser window.

---

## 12.1 Open point: graphic profile

Not covered by the decision.

CLAUDE.md (#3) requires Jordbruksverket's design system for all UI.

- `frontend-ui-refresh` uses its own "night pasture" theme instead.
- CLAUDE.md rule 1 says "never use real agency code". Is a public UI component library an exception?

The team must choose: (a) the design system (spike in 7.1), (b) the custom theme, with
CLAUDE.md updated to match, or (c) design-system tokens only. **This blocks the visual part of #10, but not its logic.**
