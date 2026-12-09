"""Phase 1 test data: deterministic, well-formed, and covering the edge cases.

No database needed: these check the CSVs and the answer key in data/, db/schema.sql
and docs/data-model.md.
"""

import csv
import re
from collections import Counter, defaultdict
from fractions import Fraction
from pathlib import Path

import pytest

from scripts.generate_data import (
    DATA_DIR, DE, HEADERS, LAN, N_ANSOKAN, N_CAP_APPLICANTS, N_CORRECT, N_GARD, N_SOKANDE, PROBLEM_KINDS, PROBLEMS,
    build, count_problems, generate,
)

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"
DATA_MODEL = Path(__file__).resolve().parents[2] / "docs" / "data-model.md"


def read(table: str, data_dir: Path = DATA_DIR) -> list[dict]:
    with open(data_dir / f"{table}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


@pytest.fixture(scope="module")
def t():
    return {name: read(name) for name in HEADERS}


def schema_columns(name: str) -> list[str]:
    """Column names of a table in db/schema.sql, skipping table-level CONSTRAINT lines."""
    sql = SCHEMA.read_text(encoding="utf-8")
    body = re.search(rf"CREATE TABLE {name} \((.*?)\n\);", sql, re.S).group(1)
    return [line.split()[0] for line in body.strip().splitlines() if not line.strip().startswith("CONSTRAINT")]


def data_model_section(heading: str) -> str:
    """The text of one '## ' section of docs/data-model.md."""
    text = DATA_MODEL.read_text(encoding="utf-8")
    return re.search(rf"^## {re.escape(heading)}\n(.*?)(?=^## |\Z)", text, re.S | re.M).group(1)


@pytest.fixture(scope="module")
def apps(t):
    """Each application with its sorted djur rows and its farm (None for an unknown farm number)."""
    gard = {g["gardsnummer"]: g for g in t["gard"]}
    djur = defaultdict(list)
    for d in t["djur"]:
        djur[d["ansokan_id"]].append((d["djurslag"], int(d["antal"])))
    return [a | {"djur": sorted(djur[a["ansokan_id"]]), "gard": gard.get(a["gardsnummer"])} for a in t["ansokan"]]


def test_generator_is_deterministic_and_matches_committed_csvs(tmp_path):
    generate(tmp_path / "a")
    generate(tmp_path / "b")
    for name in [f"{table}.csv" for table in HEADERS] + ["README.md"]:
        a = (tmp_path / "a" / name).read_bytes()
        assert a == (tmp_path / "b" / name).read_bytes()
        assert a == (DATA_DIR / name).read_bytes(), f"data/{name} is stale: rerun the generator"


def test_headers(t):
    for name, header in HEADERS.items():
        with open(DATA_DIR / f"{name}.csv", encoding="utf-8") as f:
            assert f.readline().rstrip("\n").split(",") == header


def test_schema_columns_match_csv_headers():
    for name, header in HEADERS.items():
        assert schema_columns(name) == header, name


def test_berakning_columns_match_data_model():
    """berakning has no CSV; its columns follow the table in data-model.md, in order."""
    documented = re.findall(r"^\| `(\w+)` \|", data_model_section("berakning (calculation trace)"), re.M)
    assert schema_columns("berakning") == documented
    assert "berakning" not in HEADERS


def test_counties_are_the_21(t):
    """The 21 counties in data-model.md = the generator's list = both schema CHECKs; the data uses only them."""
    documented = [c.strip().rstrip(".") for c in data_model_section("Counties (21)").replace("\n", " ").split(",")]
    assert len(documented) == len(set(documented)) == 21
    assert LAN == documented
    checks = re.findall(r"^\s*lan\s+text NOT NULL CHECK \(lan IN \((.*)\)\)", SCHEMA.read_text(encoding="utf-8"), re.M)
    assert [re.findall(r"'([^']*)'", c) for c in checks] == [documented, documented]  # sokande, gard
    assert {r["lan"] for r in t["sokande"] + t["gard"]} <= set(documented)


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


def test_new_cases_are_present(t, apps):
    """N1-N11 (plan/spec/07-test-data.md 5.1), found by their attributes, not by ID."""
    def find(ha=None, inkommen=None, djur=None, **farm):
        return [a for a in apps
                if (ha is None or a["betesmark_ha"] == ha) and (inkommen is None or a["inkommen_datum"] == inkommen)
                and (djur is None or a["djur"] == sorted(djur))
                and all(a["gard"] is not None and a["gard"][k] == v for k, v in farm.items())]

    per_farm, per_applicant = defaultdict(set), defaultdict(set)
    for a in apps:
        if a["gard"]:
            per_farm[a["gardsnummer"]].add((a["inkommen_datum"], a["betesmark_ha"]))
            per_applicant[a["gard"]["sokande_id"]].add((a["inkommen_datum"], a["betesmark_ha"], tuple(a["djur"])))
    standard, big = (("NOT_OVER_6M", 25),), (("NOT_OVER_6M", 40),)

    assert find(ha="0", djur=standard)                                                              # N1, D-17
    assert {("2027-03-05", "82", big), ("2027-03-06", "0.3", standard),
            ("2027-03-07", "30", standard)} in per_applicant.values()                               # N2, D-20
    assert find(ha="20.25", inkommen="2027-04-29", djur=[("NOT_OVER_6M", 5)],
                eko_fran="2020-01-01", eko_till="")                                                 # N3, D-22
    assert find(ha="0.49", inkommen="2027-05-07", djur=[("NOT_OVER_6M", 5)])                        # N4, D-13
    assert {("2027-04-02", "20"), ("2027-05-12", "20")} in per_farm.values()                        # N5, D-18
    assert {("2027-04-02", "20"), ("", "20")} in per_farm.values()                                  # N6, D-18
    assert find(ha="150", djur=[("NOT_OVER_6M", 24)])                                               # N7, D-23
    assert find(ha="20", djur=[("NOT_OVER_6M", 10), ("NOT_OVER_6M", 15)])                           # N8, D-19
    assert find(ha="2500", djur=big)                                                                # N9
    assert any(g["eko_fran"] == "2026-06-01" and g["eko_till"] == "2025-01-01" for g in t["gard"])  # N10
    assert {s["sokande_id"] for s in t["sokande"]} - {g["sokande_id"] for g in t["gard"]}           # N11


def dq_hits(t) -> dict[str, set[str]]:
    """The BI data-quality checks (plan/spec/12-bi.md 9.2) that the answer key uses, run on the CSVs."""
    apps = t["ansokan"]
    gard = {g["gardsnummer"]: g for g in t["gard"]}
    factor = {k: Fraction(str(v)) for k, v in DE.items()}
    de, antal, kinds = defaultdict(Fraction), defaultdict(int), defaultdict(list)
    for d in t["djur"]:
        de[d["ansokan_id"]] += factor[d["djurslag"]] * int(d["antal"])
        antal[d["ansokan_id"]] += int(d["antal"])
        kinds[d["ansokan_id"]].append(d["djurslag"])
    per_farm = Counter(a["gardsnummer"] for a in apps)

    def ha(a):
        return Fraction(a["betesmark_ha"]) if a["betesmark_ha"] else None

    def where(pred):
        return {a["ansokan_id"] for a in apps if pred(a)}

    return {
        "DQ-01": where(lambda a: not a["inkommen_datum"]),
        "DQ-02": where(lambda a: ha(a) is None),
        "DQ-03": where(lambda a: ha(a) is not None and ha(a) <= 0),
        "DQ-04": where(lambda a: not re.fullmatch(r"FG-[0-9]{5}", a["gardsnummer"])),
        "DQ-06": {nr for nr, g in gard.items() if g["registrerad_datum"] > "2026-12-31"},
        "DQ-07": where(lambda a: a["inkommen_datum"] != ""
                       and not "2027-03-01" <= a["inkommen_datum"] <= "2027-05-10"),
        "DQ-08": where(lambda a: "2027-04-16" <= a["inkommen_datum"] <= "2027-05-10"),
        "DQ-09": where(lambda a: per_farm[a["gardsnummer"]] > 1),
        "DQ-10": where(lambda a: antal[a["ansokan_id"]] == 0),
        "DQ-11": where(lambda a: de[a["ansokan_id"]] < 5),
        "DQ-12": where(lambda a: ha(a) is not None and ha(a) > 0 and de[a["ansokan_id"]] / ha(a) < Fraction(1, 5)),
        "DQ-13": {nr for nr, g in gard.items() if g["eko_fran"] and g["eko_till"] and g["eko_till"] < g["eko_fran"]},
        "DQ-15": {s["sokande_id"] for s in t["sokande"]} - {g["sokande_id"] for g in t["gard"]},
        "DQ-17": where(lambda a: ha(a) is not None and ha(a) > 1000),
        "DQ-19": where(lambda a: len(kinds[a["ansokan_id"]]) > len(set(kinds[a["ansokan_id"]]))),
    }


def test_manifest_counts_match_data(t, apps):
    """Each answer-key case: its row count matches its records in the CSVs, and its check finds them all."""
    _, manifest = build()
    keys = {"sokande": {r["sokande_id"] for r in t["sokande"]}, "gard": {r["gardsnummer"] for r in t["gard"]},
            "ansokan": {r["ansokan_id"] for r in t["ansokan"]}}
    hits = dq_hits(t)
    ids = [c["id"] for c in manifest]
    assert ids == ([f"B{i:02d}" for i in range(1, 22)] + [f"P{i:02d}" for i in range(1, 11)] + ["C01"]
                   + [f"N{i}" for i in range(1, 12)])
    for case in manifest:
        nycklar = set(case["nycklar"])
        assert case["rows"] == len(nycklar) == len(case["nycklar"]) > 0, case["id"]
        assert nycklar <= keys[case["tabell"]], case["id"]
        if case["dq"] != "engine":
            assert nycklar <= hits[case["dq"]], f"{case['id']}: {case['dq']} misses {sorted(nycklar - hits[case['dq']])}"

    by_id = {c["id"]: c for c in manifest}
    problems = count_problems()
    for desc, rules, n, tag_id, _ in PROBLEM_KINDS.values():
        assert by_id[tag_id]["rows"] == n == problems[f"{desc} ({rules})"], tag_id
    farm_of = {a["ansokan_id"]: a["gard"] for a in apps}
    assert len({farm_of[aid]["sokande_id"] for aid in by_id["C01"]["nycklar"]}) == N_CAP_APPLICANTS
