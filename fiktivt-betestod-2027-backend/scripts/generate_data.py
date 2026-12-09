"""Generate the fictional 2027 test data (Phase 1, extended in issue #7).

Everything here is fictional: names, farm numbers and amounts are made up.

Deterministic: all randomness comes from random.Random(2027), so running this
twice gives byte-identical files. Writes the six tables from docs/data-model.md
to data/ at the repo root (UTF-8, comma-separated, header row, ISO dates,
empty field = NULL). beslut and utbetalning are header-only: they are
calculated later (D-12). The seventh table, berakning, has no CSV.

Volume: 400 sokande, 550 gard, 600 ansokan.
  - Every farm has one primary application (550). The other 50 are
    30 duplicates for an existing farm and 20 with a malformed farm number.
  - About 85% (510) of applications are correct and reach different outcomes
    under docs/rules.md: normal ones plus rule-boundary cases.
  - About 15% (90) carry deliberate quality problems, counted in PROBLEMS.
  - 8 applicants have several farms that together would pass the R6 cap.
  - The cases N1-N11 (plan/spec/07-test-data.md 5.1, decisions D-17-D-23)
    take the place of normal and random problem cases, so the numbers above
    stay as they are. A new case with a problem counts towards PROBLEMS.

It also writes data/README.md, the answer key: every deliberate case, how
many rows it has and the BI check that must find it (build() returns the same
list as a manifest).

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
from typing import NamedTuple

SEED = 2027
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

N_SOKANDE = 400
N_GARD = 550
N_ANSOKAN = 600

# Deliberate quality problems (the brief), as counted by count_problems().
# kind: (description, rules, count, answer-key ID, the BI check that finds it (plan/spec/12-bi.md 9.2))
PROBLEM_KINDS = {
    "duplicate": ("duplicate applications for one farm", "R7", 30, "P01", "DQ-09"),
    "malformed": ("malformed farm number", "R1, D-01", 20, "P02", "DQ-04"),
    "late": ("late, 16 April-10 May", "R2, D-03", 8, "P03", "DQ-08"),
    "very_late": ("late, after 10 May", "R2", 4, "P04", "DQ-07"),
    "under_5_de": ("fewer than 5 DE", "R3", 8, "P05", "DQ-11"),
    "low_density": ("low animal density, under 0.2 DE/ha", "R5", 8, "P06", "DQ-12"),
    "missing_ha": ("missing betesmark_ha", "D-14", 3, "P07", "DQ-02"),
    "missing_date": ("missing inkommen_datum", "D-14", 3, "P08", "DQ-01"),
    "zero_or_negative_ha": ("zero or negative betesmark_ha", "D-14, D-17", 3, "P09", "DQ-03"),
    "zero_animals": ("zero animals", "D-14", 3, "P10", "DQ-10"),
}
PROBLEM = {kind: f"{desc} ({rules})" for kind, (desc, rules, *_) in PROBLEM_KINDS.items()}  # kind -> PROBLEMS key
PROBLEMS = {PROBLEM[kind]: n for kind, (_, _, n, *_) in PROBLEM_KINDS.items()}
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
LAN = list(LAN_WEIGHTS)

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
WINDOW = "window"  # inkommen_datum: a random date in the window (None = no date)
D = date

# Answer-key table of a DQ check's key (plan/spec/12-bi.md 9.2); every other check reads ansokan.
DQ_TABLE = {"DQ-06": "gard", "DQ-13": "gard", "DQ-14": "gard", "DQ-16": "gard", "DQ-15": "sokande"}
KEY = {"sokande": "sokande_id", "gard": "gardsnummer", "ansokan": "ansokan_id"}


class Boundary(NamedTuple):
    """A correct application at a rule boundary: valid data, one applicant and farm."""
    id: str
    beskrivning: str
    regel: str
    dq: str  # the BI check that must find it, or "engine"
    registrerad: date | None  # None = random, well before 2027
    eko_fran: date | None
    eko_till: date | None
    inkommen: date | str | None
    ha: float
    djur: list[tuple[str, int]]


BOUNDARY_CASES = [
    Boundary("B01", "Worked example in rules.md: 30 ha, 21.5 DE", "R3, R4", "engine",
             D(2012, 5, 14), None, None, D(2027, 4, 2), 30, [("NOT_OVER_6M", 20), ("FAR_GET", 10)]),
    Boundary("B02", "50 ha: top of the first rate tier", "R4, D-06", "engine",
             None, None, None, WINDOW, 50, BIG_HERD),
    Boundary("B03", "50.1 ha: 0.1 ha at 600 kr/ha", "R4, D-06", "engine",
             None, None, None, WINDOW, 50.1, BIG_HERD),
    Boundary("B04", "75 ha: second rate tier", "R4, D-06", "engine",
             None, None, None, WINDOW, 75, BIG_HERD),
    Boundary("B05", "100 ha: top of the second tier, one farm over the cap", "R4, R6, D-06", "engine",
             None, None, None, WINDOW, 100, BIG_HERD),
    Boundary("B06", "140 ha: nothing above 100 ha, one farm over the cap", "R4, R6, D-06", "engine",
             None, None, None, WINDOW, 140, BIG_HERD),
    Boundary("B07", "Organic from 1 March 2027", "R8, D-10", "engine",
             None, D(2027, 3, 1), None, WINDOW, 20, STANDARD_HERD),
    Boundary("B08", "Organic from 2 March 2027: starts too late", "R8, D-10", "engine",
             None, D(2027, 3, 2), None, WINDOW, 20, STANDARD_HERD),
    Boundary("B09", "Organic until 15 April 2027", "R8, D-10", "engine",
             None, D(2020, 1, 1), D(2027, 4, 15), WINDOW, 20, STANDARD_HERD),
    Boundary("B10", "Organic until 14 April 2027: ends too early", "R8, D-10", "engine",
             None, D(2020, 1, 1), D(2027, 4, 14), WINDOW, 20, STANDARD_HERD),
    Boundary("B11", "Farm registered 31 December 2026: accepted", "R1, D-02", "engine",
             D(2026, 12, 31), None, None, WINDOW, 20, STANDARD_HERD),
    Boundary("B12", "Farm registered 1 January 2027: too late", "R1, D-02", "DQ-06",
             D(2027, 1, 1), None, None, WINDOW, 20, STANDARD_HERD),
    Boundary("B13", "Received 28 February 2027: before the window", "R2, D-04", "DQ-07",
             None, None, None, D(2027, 2, 28), 20, STANDARD_HERD),
    Boundary("B14", "Received 1 March 2027: first day of the window", "R2, D-04", "engine",
             None, None, None, D(2027, 3, 1), 20, STANDARD_HERD),
    Boundary("B15", "Received 15 April 2027: last day without a reduction", "R2, D-03", "engine",
             None, None, None, D(2027, 4, 15), 20, STANDARD_HERD),
    Boundary("B16", "Exactly 5.0 DE: 8 NOT_UNDER_6M + 12 FAR_GET", "R3, D-05", "engine",
             None, None, None, WINDOW, 20, [("NOT_UNDER_6M", 8), ("FAR_GET", 12)]),
    Boundary("B17", "Exactly 0.2 DE/ha: 25 ha, 5 DE", "R5", "engine",
             None, None, None, WINDOW, 25, [("NOT_OVER_6M", 5)]),
    Boundary("B18", "0.4 ha: 480 kr, under the minimum", "R9, D-11", "engine",
             None, None, None, WINDOW, 0.4, STANDARD_HERD),
    Boundary("B19", "0.42 ha: 504 kr", "R9, D-11", "engine",
             None, None, None, WINDOW, 0.42, STANDARD_HERD),
    Boundary("B20", "0.5 ha: 600 kr", "R9, D-11", "engine",
             None, None, None, WINDOW, 0.5, STANDARD_HERD),
    Boundary("B21", "Young cattle only: 15 NOT_UNDER_6M on 25 ha (6 DE)", "D-05", "engine",
             None, None, None, WINDOW, 25, [("NOT_UNDER_6M", 15)]),
]


class NewCase(NamedTuple):
    """A case from plan/spec/07-test-data.md 5.1, on its own applicant.

    farms: [(eko_fran, eko_till, [(inkommen, ha, djur, problem kinds), ...]), ...].
    A problem kind means the application counts towards that PROBLEMS entry.
    """
    id: str
    beskrivning: str
    regel: str
    dq: str
    farms: list
    cap: bool = False  # one of the N_CAP_APPLICANTS


NEW_CASES = [
    NewCase("N1", "Zero area", "D-17", "DQ-03",
            [(None, None, [(WINDOW, 0, STANDARD_HERD, ("zero_or_negative_ha",))])]),
    NewCase("N2", "Cap with an under-500 application in the middle (same applicant, 3 farms)",
            "D-08, D-20", "engine",
            [(None, None, [(D(2027, 3, 5), 82, BIG_HERD, ())]),
             (None, None, [(D(2027, 3, 6), 0.3, STANDARD_HERD, ())]),
             (None, None, [(D(2027, 3, 7), 30, STANDARD_HERD, ())])], cap=True),
    NewCase("N3", "Rounding trap", "D-22", "DQ-08",
            [(D(2020, 1, 1), None, [(D(2027, 4, 29), 20.25, [("NOT_OVER_6M", 5)], ("late",))])]),
    NewCase("N4", "Rounding before R9", "D-13, R9", "DQ-08",
            [(None, None, [(D(2027, 5, 7), 0.49, [("NOT_OVER_6M", 5)], ("late",))])]),
    NewCase("N5", "Later application too late (same farm)", "D-18", "DQ-09",
            [(None, None, [(D(2027, 4, 2), 20, STANDARD_HERD, ()),
                           (D(2027, 5, 12), 20, STANDARD_HERD, ("duplicate", "very_late"))])]),
    NewCase("N6", "Later application without a date (same farm)", "D-18", "DQ-09",
            [(None, None, [(D(2027, 4, 2), 20, STANDARD_HERD, ()),
                           (None, 20, STANDARD_HERD, ("duplicate", "missing_date"))])]),
    NewCase("N7", "Density limit that doesn't change the amount", "D-23", "DQ-12",
            [(None, None, [(WINDOW, 150, [("NOT_OVER_6M", 24)], ("low_density",))])]),
    NewCase("N8", "Two rows of one animal type", "D-19", "DQ-19",
            [(None, None, [(WINDOW, 20, [("NOT_OVER_6M", 10), ("NOT_OVER_6M", 15)], ())])]),
    NewCase("N9", "Area outlier", "data quality", "DQ-17",
            [(None, None, [(WINDOW, 2500, BIG_HERD, ("low_density",))])]),
    NewCase("N10", "Organic end date before start date", "data quality, D-10", "DQ-13",
            [(D(2026, 6, 1), D(2025, 1, 1), [(WINDOW, 20, STANDARD_HERD, ())])]),
    NewCase("N11", "Applicant without farms", "data quality", "DQ-15", []),
]

# Problems the new cases already supply; random problem cases make up the rest.
COVERED = Counter(kind for case in NEW_CASES for _, _, apps in case.farms
                  for *_, kinds in apps for kind in kinds)
SINGLE_APPLICATION_KINDS = [k for k in PROBLEM_KINDS if k not in ("duplicate", "malformed")]
# Problem farms: one application each, owned by its own applicant.
PROBLEM_FARMS = [kind for kind in SINGLE_APPLICATION_KINDS
                 for _ in range(PROBLEM_KINDS[kind][2] - COVERED[kind])]
N_RANDOM_DUPLICATES = PROBLEM_KINDS["duplicate"][2] - COVERED["duplicate"]
CAP_FARMS_PER_APPLICANT = [3, 3, 2, 2, 2, 2, 2]  # 16 farms, 7 applicants; N2 is the 8th
CAP_TAG = ("C01", "Applicant whose farms are each under 80,000 kr but together over", "R6, D-08", "engine")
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


def r4_kr(ha: Fraction) -> Fraction:
    """R4 base amount for an area (D-06: nothing above 100 ha)."""
    return 1200 * min(ha, 50) + 600 * min(max(ha - 50, 0), 50)


class Generator:
    def __init__(self, seed: int = SEED) -> None:
        self.rng = random.Random(seed)
        self.sokande: list[dict] = []
        self.gard: list[dict] = []
        self.ansokan: list[dict] = []  # ansokan_id is assigned in finish()
        self.used_gardsnummer: set[str] = set()
        self.tags: dict[str, dict] = {}  # the answer key, in tag order

    # --- answer key -------------------------------------------------------

    def tag(self, id: str, beskrivning: str, regel: str, dq: str) -> None:
        self.tags[id] = {"id": id, "beskrivning": beskrivning, "regel": regel, "dq": dq,
                         "tabell": DQ_TABLE.get(dq, "ansokan"), "records": []}

    def mark(self, id: str, record: dict) -> None:
        self.tags[id]["records"].append(record)

    def mark_case(self, id: str, s: dict, farms: list[dict], apps: list[dict]) -> None:
        """Attach a case's records of the table its check reads."""
        table = self.tags[id]["tabell"]
        for record in {"sokande": [s], "gard": farms, "ansokan": apps}[table]:
            self.mark(id, record)

    def manifest(self) -> list[dict]:
        """The answer key: one entry per tag, with the keys of its records (after finish())."""
        out = []
        for t in self.tags.values():
            keys = sorted({r[KEY[t["tabell"]]] for r in t["records"]})
            out.append({k: t[k] for k in ("id", "beskrivning", "regel", "dq", "tabell")}
                       | {"rows": len(keys), "nycklar": keys})
        return out

    # --- builders ---------------------------------------------------------

    def applicant(self) -> dict:
        s = {
            "sokande_id": f"S-{len(self.sokande) + 1:04d}",
            "namn": f"{self.rng.choice(FORNAMN)} {self.rng.choice(EFTERNAMN)}",
            "lan": self.rng.choices(LAN, weights=list(LAN_WEIGHTS.values()))[0],
        }
        self.sokande.append(s)
        return s

    def farm(self, sokande: dict, registrerad: date | None = None,
             eko_fran: date | None = None, eko_till: date | None = None) -> dict:
        while True:
            nr = f"FG-{self.rng.randint(10000, 99999)}"  # D-01 format
            if nr not in self.used_gardsnummer:
                break
        self.used_gardsnummer.add(nr)
        g = {
            "gardsnummer": nr,
            "sokande_id": sokande["sokande_id"],
            # Most farms are in the applicant's own county.
            "lan": sokande["lan"] if self.rng.random() < 0.9 else self.rng.choice(LAN),
            "registrerad_datum": registrerad or date(1990, 1, 1) + timedelta(days=self.rng.randint(0, 13117)),
            "eko_fran": eko_fran,
            "eko_till": eko_till,
        }
        self.gard.append(g)
        return g

    def application(self, gardsnummer: str, inkommen: date | str | None, ha: float | None,
                    djur: list[tuple[str, int]]) -> dict:
        if inkommen == WINDOW:
            inkommen = self.window_date()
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

    def populate(self) -> None:
        for b in BOUNDARY_CASES:
            self.tag(b.id, b.beskrivning, b.regel, b.dq)
        for kind, (desc, rules, _, tag_id, dq) in PROBLEM_KINDS.items():
            self.tag(tag_id, desc, rules, dq)
        self.tag(*CAP_TAG)
        for case in NEW_CASES:
            self.tag(case.id, case.beskrivning, case.regel, case.dq)

        n_normal_applicants = (N_SOKANDE - len(BOUNDARY_CASES) - len(PROBLEM_FARMS)
                               - len(CAP_FARMS_PER_APPLICANT) - len(NEW_CASES))
        n_normal_farms = (N_GARD - len(BOUNDARY_CASES) - len(PROBLEM_FARMS) - sum(CAP_FARMS_PER_APPLICANT)
                          - sum(len(case.farms) for case in NEW_CASES))
        farms_per = [1] * n_normal_applicants
        for _ in range(n_normal_farms - n_normal_applicants):  # spread the extra farms, at most 3 each
            i = self.rng.choice([i for i, n in enumerate(farms_per) if n < 3])
            farms_per[i] += 1

        roles = ([("normal", n) for n in farms_per] + [("boundary", b) for b in BOUNDARY_CASES]
                 + [("problem", p) for p in PROBLEM_FARMS] + [("cap", n) for n in CAP_FARMS_PER_APPLICANT]
                 + [("new", case) for case in NEW_CASES])
        self.rng.shuffle(roles)  # mixed order of sokande_id

        normal_apps = []
        for role, spec in roles:
            s = self.applicant()
            if role == "normal":
                max_ha = NORMAL_AREA_BUDGET_HA / spec
                for _ in range(spec):
                    g = self.farm(s, None, *self.organic())
                    ha = self.area(3, max_ha)
                    normal_apps.append(self.application(g["gardsnummer"], WINDOW, ha, self.animals(ha)))
            elif role == "boundary":
                b = spec
                g = self.farm(s, b.registrerad, b.eko_fran, b.eko_till)
                a = self.application(g["gardsnummer"], b.inkommen, b.ha, b.djur)
                self.mark_case(b.id, s, [g], [a])
            elif role == "cap":  # each farm under 80,000 kr alone, together over (R6, D-08)
                for _ in range(spec):
                    g = self.farm(s)
                    ha = self.area(45, 70)
                    a = self.application(g["gardsnummer"], WINDOW, ha, [("NOT_OVER_6M", self.rng.randint(20, 40))])
                    self.mark(CAP_TAG[0], a)
            elif role == "new":
                self.new_case(s, spec)
            else:
                self.problem_farm(s, spec)

        # R7 / D-09: duplicates for normal farms, half on the same date
        for i, orig in enumerate(self.rng.sample(normal_apps, N_RANDOM_DUPLICATES)):
            if i % 2 == 0:
                inkommen = orig["inkommen_datum"]
            else:
                while (inkommen := self.window_date()) == orig["inkommen_datum"]:
                    pass
            ha = max(3.0, round(orig["betesmark_ha"] + self.rng.uniform(-2, 2), 1))
            self.mark(PROBLEM_KINDS["duplicate"][3], self.application(orig["gardsnummer"], inkommen, ha, self.animals(ha)))

        # R1 / D-01: malformed farm numbers, typos of real ones
        for i in range(PROBLEM_KINDS["malformed"][2]):
            bad = MALFORMED[i % len(MALFORMED)](self.rng.choice(self.gard)["gardsnummer"])
            ha = self.area(3, 40)
            self.mark(PROBLEM_KINDS["malformed"][3], self.application(bad, WINDOW, ha, self.animals(ha)))

        assert (len(self.sokande), len(self.gard), len(self.ansokan)) == (N_SOKANDE, N_GARD, N_ANSOKAN)

    def new_case(self, s: dict, case: NewCase) -> None:
        farms, apps = [], []
        for eko_fran, eko_till, farm_apps in case.farms:
            g = self.farm(s, None, eko_fran, eko_till)
            farms.append(g)
            for inkommen, ha, djur, kinds in farm_apps:
                a = self.application(g["gardsnummer"], inkommen, ha, djur)
                apps.append(a)
                for kind in kinds:
                    self.mark(PROBLEM_KINDS[kind][3], a)
                if case.cap:
                    self.mark(CAP_TAG[0], a)
        self.mark_case(case.id, s, farms, apps)

    def problem_farm(self, s: dict, kind: str) -> None:
        nr = self.farm(s)["gardsnummer"]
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
        elif kind == "zero_or_negative_ha":  # negative here; N1 is the zero one (D-17)
            ha = -self.area(1, 40)
        elif kind == "zero_animals":
            djur = [("NOT_OVER_6M", 0)]
        a = self.application(nr, inkommen, ha, djur)
        a["kind"] = kind
        self.mark(PROBLEM_KINDS[kind][3], a)

    # --- output -----------------------------------------------------------

    def finish(self) -> dict[str, list[list[str]]]:
        """Shuffle applications, assign ansokan_id and return CSV rows per table."""
        apps = self.ansokan[:]
        self.rng.shuffle(apps)
        ansokan_rows, djur_rows = [], []
        for i, a in enumerate(apps, start=1):
            aid = a["ansokan_id"] = f"A-{i:04d}"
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

    flagged: dict[str, set[str]] = {kind: set() for kind in PROBLEM_KINDS}
    for a in ansokan:
        aid, ha, inkommen = a["ansokan_id"], a["betesmark_ha"], a["inkommen_datum"]
        if not re.fullmatch(r"FG-\d{5}", a["gardsnummer"]):
            flagged["malformed"].add(aid)
        if not ha:
            flagged["missing_ha"].add(aid)
        elif Fraction(ha) <= 0:
            flagged["zero_or_negative_ha"].add(aid)
        if not inkommen:
            flagged["missing_date"].add(aid)
        elif "2027-04-15" < inkommen <= "2027-05-10":
            flagged["late"].add(aid)
        elif inkommen > "2027-05-10":
            flagged["very_late"].add(aid)
        if de[aid] == 0:
            flagged["zero_animals"].add(aid)
        elif de[aid] < 5:
            flagged["under_5_de"].add(aid)
        elif ha and Fraction(ha) > 0 and de[aid] / Fraction(ha) < Fraction(1, 5):
            flagged["low_density"].add(aid)

    per_farm = Counter(a["gardsnummer"] for a in ansokan if a["gardsnummer"] in gard)
    counts = {PROBLEM[kind]: len(v) for kind, v in flagged.items()}
    n_duplicates = sum(n - 1 for n in per_farm.values())
    counts[PROBLEM["duplicate"]] = n_duplicates

    single = [ids for kind, ids in flagged.items() if kind != "duplicate"]
    union = set().union(*single)
    counts["(overlapping problems)"] = sum(len(s) for s in single) - len(union)  # 0 = each problem alone
    counts["correct applications"] = len(ansokan) - len(union) - n_duplicates

    # R6: applicants with several farms, each under 80,000 kr alone (R4) and over it together
    ha_per_farm: dict[str, Fraction] = {}
    for a in ansokan:
        if a["gardsnummer"] in gard and a["betesmark_ha"]:
            ha_per_farm[a["gardsnummer"]] = max(ha_per_farm.get(a["gardsnummer"], Fraction(0)),
                                                Fraction(a["betesmark_ha"]))
    farms_of: dict[str, list[Fraction]] = defaultdict(list)
    for nr, ha in ha_per_farm.items():
        farms_of[gard[nr]["sokande_id"]].append(ha)
    counts["applicants whose farms together pass the cap (R6)"] = sum(
        1 for has in farms_of.values()
        if len(has) > 1 and all(r4_kr(h) < 80000 for h in has) and sum(map(r4_kr, has)) > 80000)
    return counts


# --- Output -----------------------------------------------------------------


def build(seed: int = SEED) -> tuple[dict[str, list[list[str]]], list[dict]]:
    """The CSV rows per table, and the answer key (one dict per case, in tag order).

    Each answer-key entry: id, beskrivning, regel, dq ("DQ-nn" or "engine"),
    tabell (the table of its keys), rows and nycklar (the keys of its records).
    """
    g = Generator(seed)
    g.populate()
    tables = g.finish()
    return tables, g.manifest()


README_INTRO = """\
# Test data: Fiktivt betesstöd 2027

Everything here is fictional. **This file is generated: do not edit it by hand.** To change the
data, change `fiktivt-betestod-2027-backend/scripts/generate_data.py`, run
`uv run python scripts/generate_data.py` in `fiktivt-betestod-2027-backend/` and commit the result.

## Files

One CSV for each of the six tables in [docs/data-model.md](../docs/data-model.md), made by a
deterministic generator (seed 2027): {sokande} `sokande`, {gard} `gard`, {ansokan} `ansokan` and
{djur} `djur` rows. `beslut.csv` and `utbetalning.csv` hold only a header until the engine has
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
"""


def answer_key(tables: dict[str, list[list[str]]], manifest: list[dict]) -> str:
    rows = "".join(f"| {t['id']} | {t['beskrivning']} | {t['regel']} | {t['rows']} {t['tabell']} | {t['dq']} |\n"
                   for t in manifest)
    return README_INTRO.format(**{name: len(tables[name]) for name in ("sokande", "gard", "ansokan", "djur")}) + rows


def generate(out_dir: Path = DATA_DIR, seed: int = SEED) -> dict[str, int]:
    """Write the six CSVs and README.md (the answer key) to out_dir; return row counts per table."""
    tables, manifest = build(seed)
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with open(out_dir / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(HEADERS[name])
            w.writerows(rows)
    with open(out_dir / "README.md", "w", encoding="utf-8", newline="\n") as f:
        f.write(answer_key(tables, manifest))
    return {name: len(rows) for name, rows in tables.items()}


if __name__ == "__main__":
    print("Rows per table:")
    for table, n in generate().items():
        print(f"  {table}: {n}")
    print("Deliberate quality problems:")
    for problem, n in count_problems().items():
        print(f"  {problem}: {n}")
    print(f"Answer key: {len(build()[1])} cases in data/README.md")
