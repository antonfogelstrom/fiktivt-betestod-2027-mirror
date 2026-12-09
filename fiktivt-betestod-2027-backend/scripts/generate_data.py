"""Generate the fictional 2027 test data (Phase 1).

Everything here is fictional: names, farm numbers and amounts are made up.

Deterministic: all randomness comes from random.Random(2027), so running this
twice gives byte-identical CSVs. Writes the six tables from docs/data-model.md
to data/ at the repo root (UTF-8, comma-separated, header row, ISO dates,
empty field = NULL). beslut and utbetalning are header-only: they are
calculated later (D-12).

Volume: 400 sokande, 550 gard, 600 ansokan.
  - Every farm has one primary application (550). The other 50 are
    30 duplicates for an existing farm and 20 with a malformed farm number.
  - About 85% (510) of applications are correct and reach different outcomes
    under docs/rules.md: normal ones plus rule-boundary cases.
  - About 15% (90) carry deliberate quality problems, counted in PROBLEMS.
  - 8 applicants have several farms that together would pass the R6 cap.

The script prints how many of each problem it created, counted from the
CSVs it just wrote (count_problems), and tests/test_data.py checks that
they match PROBLEMS.

Usage (from fiktivt-betestod-2027-backend/):
    uv run python scripts/generate_data.py
"""

from __future__ import annotations

import csv
import random
import re
from collections import Counter, defaultdict
from datetime import date, timedelta
from fractions import Fraction
from pathlib import Path

SEED = 2027
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

N_SOKANDE = 400
N_GARD = 550
N_ANSOKAN = 600

# Deliberate quality problems (the brief), as counted by count_problems().
PROBLEMS = {
    "duplicate applications for one farm (R7)": 30,
    "malformed farm number (R1, D-01)": 20,
    "late, 16 April-10 May (R2, D-03)": 8,
    "late, after 10 May (R2)": 4,
    "fewer than 5 DE (R3)": 8,
    "low animal density, under 0.2 DE/ha (R5)": 8,
    "missing betesmark_ha (D-14)": 3,
    "missing inkommen_datum (D-14)": 3,
    "negative betesmark_ha (D-14)": 3,
    "zero animals (D-14)": 3,
}
N_CAP_APPLICANTS = 8  # applicants whose farms together would pass 80,000 kr (R6)
N_CORRECT = N_ANSOKAN - sum(PROBLEMS.values())  # 510 = 85%

# DE per animal (rules.md, D-05)
DE = {"NOT_OVER_6M": 1.0, "NOT_UNDER_6M": 0.4, "FAR_GET": 0.15}
DE_EXACT = {"NOT_OVER_6M": Fraction(1), "NOT_UNDER_6M": Fraction(2, 5), "FAR_GET": Fraction(3, 20)}

HEADERS = {
    "sokande": ["sokande_id", "namn", "lan"],
    "gard": ["gardsnummer", "sokande_id", "lan", "registrerad_datum", "eko_fran", "eko_till"],
    "ansokan": ["ansokan_id", "gardsnummer", "inkommen_datum", "betesmark_ha"],
    "djur": ["ansokan_id", "djurslag", "antal"],
    "beslut": ["ansokan_id", "beslut", "belopp_kr", "orsak"],
    "utbetalning": ["ansokan_id", "utbetald_datum", "belopp_kr"],
}

# The 21 counties (data-model.md), weighted towards the big farming counties.
LAN_WEIGHTS = {
    "Stockholm": 2, "Uppsala": 4, "Södermanland": 4, "Östergötland": 8,
    "Jönköping": 7, "Kronoberg": 5, "Kalmar": 8, "Gotland": 6, "Blekinge": 3,
    "Skåne": 10, "Halland": 6, "Västra Götaland": 10, "Värmland": 4, "Örebro": 4,
    "Västmanland": 3, "Dalarna": 3, "Gävleborg": 3, "Västernorrland": 2,
    "Jämtland": 3, "Västerbotten": 2, "Norrbotten": 1,
}

# Fictional name parts; combinations are random and refer to no real person.
FORNAMN = [
    "Agnes", "Albin", "Alva", "Arvid", "Astrid", "Bertil", "Britt", "Disa",
    "Edvin", "Elsa", "Erik", "Freja", "Gösta", "Greta", "Hilma", "Hugo",
    "Ingrid", "Ivar", "Karin", "Lars", "Liv", "Malte", "Märta", "Nils",
    "Olle", "Ragnhild", "Sigrid", "Sven", "Tora", "Valter", "Vera", "Ylva",
]
EFTERNAMN = [
    "Ängqvist", "Backlund", "Bergdahl", "Björkholm", "Ekstrand", "Fältmark",
    "Granlöf", "Hagström", "Hedborg", "Holmgård", "Kärrby", "Liljevall",
    "Lindqvist", "Lövgren", "Mossberg", "Norrbäck", "Ståhlberg", "Sjöholm",
    "Tallroth", "Vallgren", "Videbäck", "Åkerlund",
]

STANDARD_HERD = [("NOT_OVER_6M", 25)]  # 25 DE: dense enough up to 125 ha
BIG_HERD = [("NOT_OVER_6M", 40)]  # 40 DE: dense enough up to 200 ha
D = date

# Correct applications at rule boundaries: valid data, different outcomes.
# (registrerad, eko_fran, eko_till, inkommen, ha, djur)
BOUNDARY_CASES = [
    (D(2012, 5, 14), None, None, D(2027, 4, 2), 30, [("NOT_OVER_6M", 20), ("FAR_GET", 10)]),  # worked example
    (None, None, None, None, 50, BIG_HERD),            # R4 / D-06 tier boundary
    (None, None, None, None, 50.1, BIG_HERD),          # R4: 0.1 ha at 600 kr
    (None, None, None, None, 75, BIG_HERD),            # R4: second tier
    (None, None, None, None, 100, BIG_HERD),           # R4: top of second tier (single farm, capped)
    (None, None, None, None, 140, BIG_HERD),           # R4: nothing above 100 ha (single farm, capped)
    (None, D(2027, 3, 1), None, None, 20, STANDARD_HERD),            # R8 / D-10: organic
    (None, D(2027, 3, 2), None, None, 20, STANDARD_HERD),            # R8: starts too late
    (None, D(2020, 1, 1), D(2027, 4, 15), None, 20, STANDARD_HERD),  # R8: organic
    (None, D(2020, 1, 1), D(2027, 4, 14), None, 20, STANDARD_HERD),  # R8: ends too early
    (D(2026, 12, 31), None, None, None, 20, STANDARD_HERD),          # R1 / D-02: accepted
    (D(2027, 1, 1), None, None, None, 20, STANDARD_HERD),            # R1 / D-02: registered too late
    (None, None, None, D(2027, 2, 28), 20, STANDARD_HERD),           # R2 / D-04: before the window
    (None, None, None, D(2027, 3, 1), 20, STANDARD_HERD),            # R2: first day
    (None, None, None, D(2027, 4, 15), 20, STANDARD_HERD),           # R2: last full day
    (None, None, None, None, 20, [("NOT_UNDER_6M", 8), ("FAR_GET", 12)]),  # R3: exactly 5.0 DE
    (None, None, None, None, 25, [("NOT_OVER_6M", 5)]),              # R5: exactly 0.2 DE/ha
    (None, None, None, None, 0.4, STANDARD_HERD),      # R9: 480 kr
    (None, None, None, None, 0.42, STANDARD_HERD),     # R9: 504 kr
    (None, None, None, None, 0.5, STANDARD_HERD),      # R9: 600 kr
    (None, None, None, None, 25, [("NOT_UNDER_6M", 15)]),  # D-05: young cattle only
]

# Problem farms: one application each, owned by its own applicant.
PROBLEM_FARMS = (["late"] * PROBLEMS["late, 16 April-10 May (R2, D-03)"]
                 + ["very_late"] * PROBLEMS["late, after 10 May (R2)"]
                 + ["under_5_de"] * PROBLEMS["fewer than 5 DE (R3)"]
                 + ["low_density"] * PROBLEMS["low animal density, under 0.2 DE/ha (R5)"]
                 + ["missing_ha"] * PROBLEMS["missing betesmark_ha (D-14)"]
                 + ["missing_date"] * PROBLEMS["missing inkommen_datum (D-14)"]
                 + ["negative_ha"] * PROBLEMS["negative betesmark_ha (D-14)"]
                 + ["zero_animals"] * PROBLEMS["zero animals (D-14)"])
CAP_FARMS_PER_APPLICANT = [3, 3, 3, 2, 2, 2, 2, 2]  # 19 farms, 8 applicants
MALFORMED = [  # typos of a real farm number
    lambda nr: nr[:-1],                    # FG-1234
    lambda nr: nr.lower(),                 # fg-12345
    lambda nr: nr.replace("-", ""),        # FG12345
    lambda nr: nr[:5] + "A" + nr[6:],      # FG-12A45
    lambda nr: nr + "7",                   # FG-123457
    lambda nr: nr.replace("-", " "),       # FG 12345
]
NORMAL_AREA_BUDGET_HA = 55  # per applicant: stays under 80,000 kr even if organic


def fmt_ha(ha: float | None) -> str:
    if ha is None:
        return ""
    return f"{ha:.2f}".rstrip("0").rstrip(".")


def fmt_date(d: date | None) -> str:
    return "" if d is None else d.isoformat()


class Generator:
    def __init__(self, seed: int = SEED) -> None:
        self.rng = random.Random(seed)
        self.sokande: list[dict] = []
        self.gard: list[dict] = []
        self.ansokan: list[dict] = []  # ansokan_id is assigned in finish()
        self.used_gardsnummer: set[str] = set()

    # --- builders ---------------------------------------------------------

    def applicant(self) -> dict:
        s = {
            "sokande_id": f"S-{len(self.sokande) + 1:04d}",
            "namn": f"{self.rng.choice(FORNAMN)} {self.rng.choice(EFTERNAMN)}",
            "lan": self.rng.choices(list(LAN_WEIGHTS), weights=list(LAN_WEIGHTS.values()))[0],
        }
        self.sokande.append(s)
        return s

    def farm(self, sokande: dict, registrerad: date | None = None,
             eko_fran: date | None = None, eko_till: date | None = None) -> str:
        while True:
            nr = f"FG-{self.rng.randint(10000, 99999)}"  # D-01 format
            if nr not in self.used_gardsnummer:
                break
        self.used_gardsnummer.add(nr)
        self.gard.append({
            "gardsnummer": nr,
            "sokande_id": sokande["sokande_id"],
            # Most farms are in the applicant's own county.
            "lan": sokande["lan"] if self.rng.random() < 0.9 else self.rng.choice(list(LAN_WEIGHTS)),
            "registrerad_datum": registrerad or date(1990, 1, 1) + timedelta(days=self.rng.randint(0, 13117)),
            "eko_fran": eko_fran,
            "eko_till": eko_till,
        })
        return nr

    def application(self, gardsnummer: str, inkommen: date | None, ha: float | None,
                    djur: list[tuple[str, int]]) -> dict:
        a = {"gardsnummer": gardsnummer, "inkommen_datum": inkommen, "betesmark_ha": ha, "djur": djur}
        self.ansokan.append(a)
        return a

    # --- random values ----------------------------------------------------

    def window_date(self) -> date:
        return date(2027, 3, 1) + timedelta(days=self.rng.randint(0, 45))  # 1 Mar-15 Apr (R2)

    def area(self, low: float, high: float) -> float:
        return round(self.rng.uniform(low, high), 1)

    def animals(self, ha: float) -> list[tuple[str, int]]:
        """At least 5 DE and at least 0.2 DE/ha (R3, R5)."""
        ranges = {"NOT_OVER_6M": (3, 60), "NOT_UNDER_6M": (2, 40), "FAR_GET": (5, 120)}
        while True:
            kinds = sorted(self.rng.sample(list(DE), self.rng.randint(1, 3)), key=list(DE).index)
            rows = [(k, self.rng.randint(*ranges[k])) for k in kinds]
            de = sum(DE_EXACT[k] * n for k, n in rows)
            if de >= 5 and de >= Fraction(1, 5) * Fraction(str(ha)):
                return rows

    def organic(self) -> tuple[date | None, date | None]:
        if self.rng.random() >= 0.2:
            return None, None
        fran = date(2015, 1, 1) + timedelta(days=self.rng.randint(0, 4000))
        till = date(2026, 1, 1) + timedelta(days=self.rng.randint(0, 300)) if self.rng.random() < 0.15 else None
        return fran, till

    # --- the data set -----------------------------------------------------

    def build(self) -> None:
        n_normal_applicants = N_SOKANDE - len(BOUNDARY_CASES) - len(PROBLEM_FARMS) - N_CAP_APPLICANTS
        n_normal_farms = (N_GARD - len(BOUNDARY_CASES) - len(PROBLEM_FARMS) - sum(CAP_FARMS_PER_APPLICANT))
        farms_per = [1] * n_normal_applicants
        for _ in range(n_normal_farms - n_normal_applicants):  # spread the extra farms, at most 3 each
            i = self.rng.choice([i for i, n in enumerate(farms_per) if n < 3])
            farms_per[i] += 1

        roles = ([("normal", n) for n in farms_per] + [("boundary", c) for c in BOUNDARY_CASES]
                 + [("problem", p) for p in PROBLEM_FARMS] + [("cap", n) for n in CAP_FARMS_PER_APPLICANT])
        self.rng.shuffle(roles)  # mixed order of sokande_id

        normal_apps = []
        for role, spec in roles:
            s = self.applicant()
            if role == "normal":
                max_ha = NORMAL_AREA_BUDGET_HA / spec
                for _ in range(spec):
                    nr = self.farm(s, None, *self.organic())
                    ha = self.area(3, max_ha)
                    normal_apps.append(self.application(nr, self.window_date(), ha, self.animals(ha)))
            elif role == "boundary":
                registrerad, eko_fran, eko_till, inkommen, ha, djur = spec
                nr = self.farm(s, registrerad, eko_fran, eko_till)
                self.application(nr, inkommen or self.window_date(), ha, djur)
            elif role == "cap":  # each farm under 80,000 kr alone, together over (R6, D-08)
                for _ in range(spec):
                    nr = self.farm(s)
                    ha = self.area(45, 70)
                    self.application(nr, self.window_date(), ha, [("NOT_OVER_6M", self.rng.randint(20, 40))])
            else:
                self.problem_farm(s, spec)

        # R7 / D-09: duplicates for 30 normal farms, half on the same date
        n_dup = PROBLEMS["duplicate applications for one farm (R7)"]
        for i, orig in enumerate(self.rng.sample(normal_apps, n_dup)):
            if i % 2 == 0:
                inkommen = orig["inkommen_datum"]
            else:
                while (inkommen := self.window_date()) == orig["inkommen_datum"]:
                    pass
            ha = max(3.0, round(orig["betesmark_ha"] + self.rng.uniform(-2, 2), 1))
            self.application(orig["gardsnummer"], inkommen, ha, self.animals(ha))

        # R1 / D-01: malformed farm numbers, typos of real ones
        for i in range(PROBLEMS["malformed farm number (R1, D-01)"]):
            bad = MALFORMED[i % len(MALFORMED)](self.rng.choice(self.gard)["gardsnummer"])
            ha = self.area(3, 40)
            self.application(bad, self.window_date(), ha, self.animals(ha))

    def problem_farm(self, s: dict, kind: str) -> None:
        nr = self.farm(s)
        ha = self.area(5, 40)
        inkommen = self.window_date()
        djur = self.animals(ha)
        if kind == "late":  # R2 / D-03, including 16 April, 6 May (holiday) and 10 May
            fixed = [date(2027, 4, 16), date(2027, 5, 6), date(2027, 5, 10)]
            n = sum(1 for a in self.ansokan if a.get("kind") == "late")
            inkommen = fixed[n] if n < len(fixed) else date(2027, 4, 16) + timedelta(days=self.rng.randint(0, 24))
        elif kind == "very_late":  # R2: after 10 May, including 11 May
            n = sum(1 for a in self.ansokan if a.get("kind") == "very_late")
            inkommen = date(2027, 5, 11) if n == 0 else date(2027, 5, 12) + timedelta(days=self.rng.randint(0, 34))
        elif kind == "under_5_de":  # R3: 1-4.95 DE
            ha = self.area(3, 20)
            while True:
                djur = [(k, n) for k, n in [("NOT_OVER_6M", self.rng.randint(0, 4)),
                                            ("FAR_GET", self.rng.randint(0, 6))] if n]
                if 1 <= sum(DE_EXACT[k] * n for k, n in djur) < 5:
                    break
        elif kind == "low_density":  # R5: at least 5 DE but under 0.2 DE/ha
            ha = self.area(40, 55)
            djur = [("NOT_OVER_6M", self.rng.randint(5, 7))]
        elif kind == "missing_ha":
            ha = None
        elif kind == "missing_date":
            inkommen = None
        elif kind == "negative_ha":
            ha = -self.area(1, 40)
        elif kind == "zero_animals":
            djur = [("NOT_OVER_6M", 0)]
        self.application(nr, inkommen, ha, djur)["kind"] = kind

    # --- output -----------------------------------------------------------

    def finish(self) -> dict[str, list[list[str]]]:
        """Shuffle applications, assign ansokan_id and return CSV rows per table."""
        apps = self.ansokan[:]
        self.rng.shuffle(apps)
        ansokan_rows, djur_rows = [], []
        for i, a in enumerate(apps, start=1):
            aid = f"A-{i:04d}"
            ansokan_rows.append([aid, a["gardsnummer"], fmt_date(a["inkommen_datum"]), fmt_ha(a["betesmark_ha"])])
            djur_rows += [[aid, kind, str(n)] for kind, n in a["djur"]]
        return {
            "sokande": [[s["sokande_id"], s["namn"], s["lan"]] for s in self.sokande],
            "gard": [[g["gardsnummer"], g["sokande_id"], g["lan"], fmt_date(g["registrerad_datum"]),
                      fmt_date(g["eko_fran"]), fmt_date(g["eko_till"])] for g in self.gard],
            "ansokan": ansokan_rows,
            "djur": djur_rows,
            "beslut": [],
            "utbetalning": [],
        }


# --- Counting the problems from the CSVs (also used by the tests) -----------


def read(table: str, data_dir: Path = DATA_DIR) -> list[dict]:
    with open(data_dir / f"{table}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def count_problems(data_dir: Path = DATA_DIR) -> dict[str, int]:
    """Count each deliberate problem in the written CSVs, plus correct applications."""
    gard = {g["gardsnummer"]: g for g in read("gard", data_dir)}
    ansokan = read("ansokan", data_dir)
    de: dict[str, Fraction] = defaultdict(Fraction)
    for d in read("djur", data_dir):
        de[d["ansokan_id"]] += DE_EXACT[d["djurslag"]] * int(d["antal"])

    flagged: dict[str, set[str]] = {k: set() for k in PROBLEMS}
    for a in ansokan:
        aid, ha, inkommen = a["ansokan_id"], a["betesmark_ha"], a["inkommen_datum"]
        if not re.fullmatch(r"FG-\d{5}", a["gardsnummer"]):
            flagged["malformed farm number (R1, D-01)"].add(aid)
        if not ha:
            flagged["missing betesmark_ha (D-14)"].add(aid)
        elif Fraction(ha) < 0:
            flagged["negative betesmark_ha (D-14)"].add(aid)
        if not inkommen:
            flagged["missing inkommen_datum (D-14)"].add(aid)
        elif "2027-04-15" < inkommen <= "2027-05-10":
            flagged["late, 16 April-10 May (R2, D-03)"].add(aid)
        elif inkommen > "2027-05-10":
            flagged["late, after 10 May (R2)"].add(aid)
        if de[aid] == 0:
            flagged["zero animals (D-14)"].add(aid)
        elif de[aid] < 5:
            flagged["fewer than 5 DE (R3)"].add(aid)
        elif ha and Fraction(ha) > 0 and de[aid] / Fraction(ha) < Fraction(1, 5):
            flagged["low animal density, under 0.2 DE/ha (R5)"].add(aid)

    per_farm = Counter(a["gardsnummer"] for a in ansokan if a["gardsnummer"] in gard)
    counts = {k: len(v) for k, v in flagged.items()}
    counts["duplicate applications for one farm (R7)"] = sum(n - 1 for n in per_farm.values())

    single = [ids for k, ids in flagged.items() if k != "duplicate applications for one farm (R7)"]
    union = set().union(*single)
    counts["(overlapping problems)"] = sum(len(s) for s in single) - len(union)  # 0 = each problem alone
    counts["correct applications"] = (len(ansokan) - len(union)
                                      - counts["duplicate applications for one farm (R7)"])

    # R6: applicants with several farms; cap applicants have 45-70 ha per farm and over 80 ha in total
    ha_per_farm = {}
    for a in ansokan:
        if a["gardsnummer"] in gard and a["betesmark_ha"]:
            ha_per_farm[a["gardsnummer"]] = max(ha_per_farm.get(a["gardsnummer"], 0), float(a["betesmark_ha"]))
    farms_of: dict[str, list[float]] = defaultdict(list)
    for nr, ha in ha_per_farm.items():
        farms_of[gard[nr]["sokande_id"]].append(ha)
    counts["applicants whose farms together pass the cap (R6)"] = sum(
        1 for has in farms_of.values() if len(has) > 1 and sum(has) > 80 and max(has) <= 70)
    return counts


def generate(out_dir: Path = DATA_DIR, seed: int = SEED) -> dict[str, int]:
    """Write the six CSVs to out_dir; return row counts per table."""
    g = Generator(seed)
    g.build()
    tables = g.finish()
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with open(out_dir / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(HEADERS[name])
            w.writerows(rows)
    return {name: len(rows) for name, rows in tables.items()}


if __name__ == "__main__":
    print("Rows per table:")
    for table, n in generate().items():
        print(f"  {table}: {n}")
    print("Deliberate quality problems:")
    for problem, n in count_problems().items():
        print(f"  {problem}: {n}")
