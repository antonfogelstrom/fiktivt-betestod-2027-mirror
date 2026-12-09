"""Generate the fictional 2027 test data (Phase 1).

Everything here is fictional: names, farm numbers and amounts are made up.

Deterministic: all randomness comes from random.Random(2027), so running this
twice gives byte-identical CSVs. Writes the six tables from docs/data-model.md
to data/ at the repo root (UTF-8, comma-separated, header row, ISO dates,
empty field = NULL). beslut and utbetalning are header-only until the engine
has run (D-12).

Most applications are "normal". The edge cases in add_edge_cases() each
exercise one rule or decision (R1-R9, D-nn) and are tagged in comments.

Usage (from fiktivt-betestod-2027-backend/):
    uv run python scripts/generate_data.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 2027
REPO_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = REPO_ROOT / "data"

# DE per animal (rules.md, D-05)
DE = {"NOT_OVER_6M": 1.0, "NOT_UNDER_6M": 0.4, "FAR_GET": 0.15}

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

N_APPLICANTS = 130  # normal applicants; edge cases add their own
STANDARD_HERD = [("NOT_OVER_6M", 25)]  # 25 DE: enough for up to 125 ha (R3, R5)
BIG_HERD = [("NOT_OVER_6M", 40)]  # 40 DE: dense enough for 140 ha (R5)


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

    def applicant(self, lan: str | None = None) -> dict:
        s = {
            "sokande_id": f"S-{len(self.sokande) + 1:04d}",
            "namn": f"{self.rng.choice(FORNAMN)} {self.rng.choice(EFTERNAMN)}",
            "lan": lan or self.rng.choices(list(LAN_WEIGHTS), weights=list(LAN_WEIGHTS.values()))[0],
        }
        self.sokande.append(s)
        return s

    def farm(
        self,
        sokande: dict,
        registrerad: date | None = None,
        eko_fran: date | None = None,
        eko_till: date | None = None,
    ) -> str:
        while True:
            nr = f"FG-{self.rng.randint(10000, 99999)}"  # D-01 format
            if nr not in self.used_gardsnummer:
                break
        self.used_gardsnummer.add(nr)
        if registrerad is None:
            registrerad = date(1990, 1, 1) + timedelta(days=self.rng.randint(0, 13117))  # up to 2025-11-30
        self.gard.append({
            "gardsnummer": nr,
            "sokande_id": sokande["sokande_id"],
            # Most farms are in the applicant's own county.
            "lan": sokande["lan"] if self.rng.random() < 0.9 else self.rng.choice(list(LAN_WEIGHTS)),
            "registrerad_datum": registrerad,
            "eko_fran": eko_fran,
            "eko_till": eko_till,
        })
        return nr

    def application(
        self,
        gardsnummer: str,
        inkommen: date | None,
        ha: float | None,
        djur: list[tuple[str, int]],
    ) -> None:
        self.ansokan.append({
            "gardsnummer": gardsnummer,
            "inkommen_datum": inkommen,
            "betesmark_ha": ha,
            "djur": djur,
        })

    # --- normal data ------------------------------------------------------

    def normal_date(self) -> date:
        return date(2027, 3, 1) + timedelta(days=self.rng.randint(0, 45))  # 1 Mar-15 Apr (R2)

    def normal_animals(self, ha: float) -> list[tuple[str, int]]:
        ranges = {"NOT_OVER_6M": (3, 60), "NOT_UNDER_6M": (2, 40), "FAR_GET": (5, 120)}
        while True:
            kinds = sorted(self.rng.sample(list(DE), self.rng.randint(1, 3)), key=list(DE).index)
            rows = [(k, self.rng.randint(*ranges[k])) for k in kinds]
            de = sum(DE[k] * n for k, n in rows)
            if de >= 5 and de / ha >= 0.2:  # R3, R5 satisfied
                return rows

    def add_normal(self) -> None:
        for _ in range(N_APPLICANTS):
            s = self.applicant()
            for _ in range(2 if self.rng.random() < 0.25 else 1):
                eko_fran = eko_till = None
                if self.rng.random() < 0.2:  # organic farm (R8)
                    eko_fran = date(2015, 1, 1) + timedelta(days=self.rng.randint(0, 4000))
                    if self.rng.random() < 0.15:  # certification already ended
                        eko_till = date(2026, 1, 1) + timedelta(days=self.rng.randint(0, 300))
                nr = self.farm(s, eko_fran=eko_fran, eko_till=eko_till)
                if self.rng.random() < 0.95:  # a few farms don't apply this year
                    ha = round(self.rng.uniform(3, 95), 1)
                    self.application(nr, self.normal_date(), ha, self.normal_animals(ha))

    # --- edge cases -------------------------------------------------------

    def edge_farm(self, **kwargs) -> str:
        return self.farm(self.applicant(), **kwargs)

    def add_edge_cases(self) -> None:
        d = date

        # Worked example (rules.md): 30 ha, 20 + 10 x 0.15 = 21.5 DE, 2 April -> 36,000 kr
        self.application(self.edge_farm(registrerad=d(2012, 5, 14)), d(2027, 4, 2), 30,
                         [("NOT_OVER_6M", 20), ("FAR_GET", 10)])

        # R1 / D-01: malformed farm numbers (not in gard)
        for bad in ["FG-1234", "FG-123456", "fg-12345", "FG12345", "FG-12A45"]:
            self.application(bad, self.normal_date(), 20, STANDARD_HERD)
        # R1 / D-01: valid format but unknown farm
        self.application("FG-00001", self.normal_date(), 20, STANDARD_HERD)

        # R1 / D-02: registered on 31 Dec 2026 (OK) and 1 Jan 2027 (too late)
        for reg in [d(2026, 12, 31), d(2027, 1, 1)]:
            self.application(self.edge_farm(registrerad=reg), self.normal_date(), 20, STANDARD_HERD)

        # R2 / D-03 / D-04: window boundaries and late working days
        # (6 May = Ascension Day, 10 May = last accepted day, 16 days = -16%)
        for inkommen in [d(2027, 2, 28), d(2027, 3, 1), d(2027, 4, 15), d(2027, 4, 16),
                         d(2027, 5, 6), d(2027, 5, 7), d(2027, 5, 10), d(2027, 5, 11)]:
            self.application(self.edge_farm(), inkommen, 20, STANDARD_HERD)

        # R3: 4.9 DE (rejected), exactly 5.0 DE (accepted)
        self.application(self.edge_farm(), self.normal_date(), 20, [("NOT_OVER_6M", 4), ("FAR_GET", 6)])
        # 8 x 0.4 + 12 x 0.15 = 5.0 exactly (also a float-rounding trap: use Decimal or round)
        self.application(self.edge_farm(), self.normal_date(), 20, [("NOT_UNDER_6M", 8), ("FAR_GET", 12)])
        # R3 / D-14: zero animals
        self.application(self.edge_farm(), self.normal_date(), 20, [("NOT_OVER_6M", 0)])
        # Only young cattle (D-05): 15 x 0.4 = 6 DE
        self.application(self.edge_farm(), self.normal_date(), 25, [("NOT_UNDER_6M", 15)])

        # R4 / D-06: tier boundaries and above 100 ha
        for ha in [50, 50.1, 100, 140]:
            self.application(self.edge_farm(), self.normal_date(), ha, BIG_HERD)

        # R5 / D-07: 60 ha with 6 DE -> eligible area 30 ha
        self.application(self.edge_farm(), self.normal_date(), 60, [("NOT_OVER_6M", 6)])
        # R5 exactly at 0.2 DE/ha: 25 ha, 5 DE
        self.application(self.edge_farm(), self.normal_date(), 25, [("NOT_OVER_6M", 5)])

        # R6 / D-08: one applicant, three farms at 70 ha (72,000 kr each) -> cap 80,000
        s = self.applicant()
        for inkommen in [d(2027, 3, 5), d(2027, 3, 20), d(2027, 4, 10)]:
            self.application(self.farm(s), inkommen, 70, BIG_HERD)
        # R6 / D-08: tie on inkommen_datum -> ordered by ansokan_id
        s = self.applicant()
        for _ in range(2):
            self.application(self.farm(s), d(2027, 3, 15), 70, BIG_HERD)

        # R7 / D-09: two applications for one farm, different dates (latest counts)
        nr = self.edge_farm()
        self.application(nr, d(2027, 3, 10), 20, STANDARD_HERD)
        self.application(nr, d(2027, 4, 1), 22, STANDARD_HERD)
        # R7 / D-09: same date (highest ansokan_id counts)
        nr = self.edge_farm()
        self.application(nr, d(2027, 3, 25), 20, STANDARD_HERD)
        self.application(nr, d(2027, 3, 25), 24, STANDARD_HERD)

        # R8 / D-10: organic boundaries
        for fran, till in [(d(2027, 3, 1), None),            # organic
                           (d(2027, 3, 2), None),            # starts too late
                           (d(2020, 1, 1), d(2027, 4, 15)),  # organic
                           (d(2020, 1, 1), d(2027, 4, 14))]: # ends too early
            self.application(self.edge_farm(eko_fran=fran, eko_till=till), self.normal_date(), 20, STANDARD_HERD)

        # R2 + R8 combined: organic and 5 working days late (DELVIS, D-15)
        self.application(self.edge_farm(eko_fran=d(2019, 6, 1)), d(2027, 4, 22), 40, STANDARD_HERD)

        # R9 / D-11: tiny areas around the 500 kr minimum (480, 504, 600 kr)
        for ha in [0.4, 0.42, 0.5]:
            self.application(self.edge_farm(), self.normal_date(), ha, STANDARD_HERD)

        # D-14: invalid data
        self.application(self.edge_farm(), self.normal_date(), -5, STANDARD_HERD)  # negative area
        self.application(self.edge_farm(), self.normal_date(), None, STANDARD_HERD)  # missing area
        self.application(self.edge_farm(), None, 20, STANDARD_HERD)  # missing date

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


def generate(out_dir: Path = DATA_DIR, seed: int = SEED) -> dict[str, int]:
    """Write the six CSVs to out_dir; return row counts per table."""
    g = Generator(seed)
    g.add_normal()
    g.add_edge_cases()
    tables = g.finish()
    out_dir.mkdir(parents=True, exist_ok=True)
    for name, rows in tables.items():
        with open(out_dir / f"{name}.csv", "w", encoding="utf-8", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(HEADERS[name])
            w.writerows(rows)
    return {name: len(rows) for name, rows in tables.items()}


if __name__ == "__main__":
    for table, n in generate().items():
        print(f"{table}: {n} rows")
