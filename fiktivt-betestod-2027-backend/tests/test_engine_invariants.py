"""The engine on the whole seed data set in data/ (plan/spec/08-engine.md 3.6). No database needed."""

import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import pytest

from app.engine import LAN, AvslagSteg, BeslutTyp, Dataset, berakna_alla
from app.storage.csv_files import read_dataset
from scripts import generate_data
from scripts.generate_data import DATA_DIR

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


@pytest.fixture(scope="module")
def ds():
    return read_dataset(DATA_DIR)


@pytest.fixture(scope="module")
def res(ds):
    return berakna_alla(ds)


@pytest.fixture(scope="module")
def by_id(res):
    return {b.ansokan_id: b for b in res.berakningar}


def test_1_one_berakning_per_ansokan(ds, res):
    assert [b.ansokan_id for b in res.berakningar] == sorted(a.ansokan_id for a in ds.ansokningar)
    assert len(res.beslut) == len(ds.ansokningar) == 600


def test_2_avslag_iff_zero_iff_avslag_steg(res):
    for b in res.berakningar:
        assert (b.beslut is BeslutTyp.AVSLAG) == (b.belopp_kr == 0) == (b.avslag_steg is not None), b


def test_3_zero_or_at_least_500(res):
    assert all(b.belopp_kr == 0 or b.belopp_kr >= 500 for b in res.berakningar)  # R9, D-11


def test_4_cap_per_applicant(res):
    total = Counter()
    for b in res.berakningar:
        total[b.sokande_id] += b.belopp_kr
    assert max(total.values()) <= 80000  # R6
    assert max(total.values()) == 80000  # the seed data does reach the cap


def test_5_at_most_one_live_application_per_farm(ds, by_id):
    live = Counter(a.gardsnummer for a in ds.ansokningar
                   if by_id[a.ansokan_id].avslag_steg not in (AvslagSteg.DATA, AvslagSteg.R1, AvslagSteg.R7))
    assert max(live.values()) == 1  # R7, D-09, D-18


def test_6_orsak_grammar_is_the_schema_check(res):
    """The beslut_orsak_format pattern from db/schema.sql: engine and database agree (D-21)."""
    pattern = re.search(r"\(orsak \|\| ';'\) ~ '([^']+)'", SCHEMA.read_text(encoding="utf-8")).group(1)
    for b in res.berakningar:
        assert b.orsak == "" or re.fullmatch(pattern, b.orsak + ";"), b.orsak
        assert (b.orsak == "") == (b.beslut is BeslutTyp.BEVILJAD)  # D-16
        assert b.orsak == ";".join(b.koder)


def test_7_delvis_iff_not_rejected_with_codes(res):
    for b in res.berakningar:
        assert (b.beslut is BeslutTyp.DELVIS) == (b.avslag_steg is None and b.koder != ()), b  # D-15


def test_8_amount_bounds(res):
    for b in res.berakningar:
        if b.avslag_steg is None:
            assert b.belopp_kr <= b.belopp_fore_tak_kr <= 103500  # 90,000 x 1.15


def test_9_payouts(res):
    assert [u.ansokan_id for u in res.utbetalningar] == [b.ansokan_id for b in res.berakningar if b.belopp_kr >= 500]
    assert all(u.utbetald_datum.isoformat() == "2027-12-20" for u in res.utbetalningar)  # D-12
    assert [u.belopp_kr for u in res.utbetalningar] == [b.belopp_kr for b in res.berakningar if b.belopp_kr >= 500]


def test_10_shuffled_input_gives_the_same_result(ds, res):
    rng = random.Random(10)
    shuffled = Dataset(*(tuple(rng.sample(t, len(t))) for t in (ds.sokande, ds.gardar, ds.ansokningar, ds.djur)))
    assert berakna_alla(shuffled) == res


def test_lan_is_the_21_counties():
    assert LAN == tuple(generate_data.LAN)  # test_data.py ties these to data-model.md and the schema


def test_every_decision_type_occurs(res):
    assert {b.beslut for b in res.berakningar} == set(BeslutTyp)
    assert {b.avslag_steg for b in res.berakningar} == set(AvslagSteg) | {None}


# --- The answer key's fixed cases (plan/spec/07-test-data.md 5.1 and 5.4) --------------------

EXPECTED = {  # one (beslut, belopp_kr, orsak) per application, ordered by inkommen_datum (no date last)
    "B01": [("BEVILJAD", 36000, "")],
    "B02": [("BEVILJAD", 60000, "")],
    "B03": [("BEVILJAD", 60060, "")],
    "B04": [("BEVILJAD", 75000, "")],
    "B05": [("DELVIS", 80000, "R6")],
    "B06": [("DELVIS", 80000, "R6")],
    "B07": [("BEVILJAD", 27600, "")],
    "B08": [("BEVILJAD", 24000, "")],
    "B09": [("BEVILJAD", 27600, "")],
    "B10": [("BEVILJAD", 24000, "")],
    "B11": [("BEVILJAD", 24000, "")],
    "B12": [("AVSLAG", 0, "R1")],
    "B13": [("AVSLAG", 0, "R2")],
    "B14": [("BEVILJAD", 24000, "")],
    "B15": [("BEVILJAD", 24000, "")],
    "B16": [("BEVILJAD", 24000, "")],
    "B17": [("BEVILJAD", 30000, "")],
    "B18": [("AVSLAG", 0, "R9")],
    "B19": [("BEVILJAD", 504, "")],
    "B20": [("BEVILJAD", 600, "")],
    "B21": [("BEVILJAD", 30000, "")],
    "N1": [("AVSLAG", 0, "DATA:betesmark_ha")],
    "N2": [("BEVILJAD", 79200, ""), ("AVSLAG", 0, "R9"), ("DELVIS", 800, "R6")],
    "N3": [("DELVIS", 25151, "R2:-10%")],
    "N4": [("DELVIS", 500, "R2:-15%")],
    "N5": [("AVSLAG", 0, "R7"), ("AVSLAG", 0, "R2")],
    "N6": [("BEVILJAD", 24000, ""), ("AVSLAG", 0, "DATA:inkommen_datum")],
    "N7": [("DELVIS", 80000, "R6")],
    "N8": [("BEVILJAD", 24000, "")],
    "N9": [("DELVIS", 80000, "R6")],
    "N10": [("BEVILJAD", 24000, "")],
}


def test_answer_key_cases_get_their_expected_decisions(ds, by_id):
    """Each fixed case in data/README.md, found through build()'s manifest, decides as spec 07 says."""
    _, manifest = generate_data.build()
    apps_of = defaultdict(list)
    for a in ds.ansokningar:
        apps_of[a.gardsnummer].append(a)
    got = {}
    for case in manifest:
        if case["id"] not in EXPECTED:
            continue
        if case["tabell"] == "gard":
            apps = [a for nr in case["nycklar"] for a in apps_of[nr]]
        else:
            apps = [a for a in ds.ansokningar if a.ansokan_id in set(case["nycklar"])]
        apps.sort(key=lambda a: (a.inkommen_datum is None, a.inkommen_datum, a.ansokan_id))
        got[case["id"]] = [(by_id[a.ansokan_id].beslut.value, by_id[a.ansokan_id].belopp_kr, by_id[a.ansokan_id].orsak)
                           for a in apps]
    assert got == EXPECTED
