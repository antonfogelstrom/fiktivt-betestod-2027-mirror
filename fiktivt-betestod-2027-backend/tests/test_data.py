"""Phase 1 test data: deterministic, well-formed, and covering the edge cases.

No database needed: these check the CSVs in data/ and db/schema.sql.
"""

import csv
import re
from collections import Counter
from pathlib import Path

import pytest

from scripts.generate_data import (
    DATA_DIR, DE, HEADERS, N_ANSOKAN, N_CAP_APPLICANTS, N_CORRECT, N_GARD, N_SOKANDE, PROBLEMS, count_problems,
    generate,
)

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def read(table: str, data_dir: Path = DATA_DIR) -> list[dict]:
    with open(data_dir / f"{table}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def t():
    return {name: read(name) for name in HEADERS}


def test_generator_is_deterministic_and_matches_committed_csvs(tmp_path):
    generate(tmp_path / "a")
    generate(tmp_path / "b")
    for name in HEADERS:
        a = (tmp_path / "a" / f"{name}.csv").read_bytes()
        assert a == (tmp_path / "b" / f"{name}.csv").read_bytes()
        assert a == (DATA_DIR / f"{name}.csv").read_bytes(), f"data/{name}.csv is stale: rerun the generator"


def test_headers(t):
    for name, header in HEADERS.items():
        with open(DATA_DIR / f"{name}.csv", encoding="utf-8") as f:
            assert f.readline().rstrip("\n").split(",") == header


def test_schema_columns_match_csv_headers():
    sql = SCHEMA.read_text(encoding="utf-8")
    for name, header in HEADERS.items():
        body = re.search(rf"CREATE TABLE {name} \((.*?)\n\);", sql, re.S).group(1)
        columns = [line.split()[0] for line in body.strip().splitlines()]
        assert columns == header, name


def test_beslut_and_utbetalning_are_empty_until_the_engine_runs(t):
    assert t["beslut"] == [] and t["utbetalning"] == []


def test_ids_unique_and_well_formed(t):
    for table, key, pattern in [("sokande", "sokande_id", r"S-\d{4}"),
                                ("gard", "gardsnummer", r"FG-\d{5}"),
                                ("ansokan", "ansokan_id", r"A-\d{4}")]:
        ids = [r[key] for r in t[table]]
        assert len(ids) == len(set(ids)), table
        assert all(re.fullmatch(pattern, i) for i in ids), table


def test_foreign_keys(t):
    sokande = {r["sokande_id"] for r in t["sokande"]}
    ansokan = {r["ansokan_id"] for r in t["ansokan"]}
    assert all(g["sokande_id"] in sokande for g in t["gard"])
    assert all(d["ansokan_id"] in ansokan for d in t["djur"])
    assert all(d["djurslag"] in DE for d in t["djur"])


def test_volume(t):
    """The brief: 400 sokande, 550 gard, 600 ansokan."""
    assert (len(t["sokande"]), len(t["gard"]), len(t["ansokan"])) == (400, 550, 600)
    assert (N_SOKANDE, N_GARD, N_ANSOKAN) == (400, 550, 600)


def test_problem_counts_match_the_plan():
    """Each deliberate problem, counted from the CSVs, matches PROBLEMS; no application has two."""
    counts = count_problems()
    assert {k: counts[k] for k in PROBLEMS} == PROBLEMS
    assert counts["(overlapping problems)"] == 0
    assert counts["applicants whose farms together pass the cap (R6)"] == N_CAP_APPLICANTS


def test_about_85_percent_correct():
    assert count_problems()["correct applications"] == N_CORRECT == 510
    assert N_CORRECT / N_ANSOKAN == 0.85


def test_worked_example_is_present(t):
    """rules.md worked example: 30 ha, 21.5 DE, received 2 April 2027."""
    djur = {}
    for d in t["djur"]:
        djur.setdefault(d["ansokan_id"], []).append((d["djurslag"], int(d["antal"])))
    assert any(
        a["betesmark_ha"] == "30" and a["inkommen_datum"] == "2027-04-02"
        and sorted(djur[a["ansokan_id"]]) == [("FAR_GET", 10), ("NOT_OVER_6M", 20)]
        for a in t["ansokan"]
    )


def test_edge_cases_are_present(t):
    apps = t["ansokan"]
    numbers = [a["gardsnummer"] for a in apps]
    dates = {a["inkommen_datum"] for a in apps}
    areas = {a["betesmark_ha"] for a in apps}

    assert any(not re.fullmatch(r"FG-\d{5}", n) for n in numbers)                       # R1/D-01 malformed
    assert {"2026-12-31", "2027-01-01"} <= {g["registrerad_datum"] for g in t["gard"]}  # D-02
    assert {"2027-02-28", "2027-03-01", "2027-04-15", "2027-04-16",
            "2027-05-06", "2027-05-10", "2027-05-11"} <= dates                          # R2/D-03/D-04
    assert {"50", "100", "140"} <= areas                                                # R4/D-06
    assert {"0.4", "0.42", "0.5", ""} <= areas                                          # R9, D-14
    assert any(a.startswith("-") for a in areas)                                        # D-14
    assert "" in dates                                                                  # D-14
    assert any(d["antal"] == "0" for d in t["djur"])                                    # R3/D-14
    assert any(n > 1 for n in Counter(numbers).values())                                # R7/D-09
    assert "2027-03-01" in {g["eko_fran"] for g in t["gard"]}                           # R8/D-10
    assert "2027-04-14" in {g["eko_till"] for g in t["gard"]}                           # R8/D-10
