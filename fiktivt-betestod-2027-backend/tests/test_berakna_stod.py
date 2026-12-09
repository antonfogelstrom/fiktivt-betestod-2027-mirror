"""The engine, step by step (plan/spec/08-engine.md 3), with the cases of plan/plan.md 9.3.

Base case for every row unless it says otherwise: applicant S-0001, farm FG-10001
registered 2020-01-01, not organic, application A-0001 received 2027-04-02, 30 ha,
20 NOT_OVER_6M + 10 FAR_GET = 21.5 DE.
"""

import random
from dataclasses import replace
from datetime import date
from decimal import Decimal, getcontext

import pytest

from app.engine import (
    Ansokan, AvslagSteg, Berakning, BeslutTyp, Dataset, Djur, Djurslag, Gard, Utbetalning, ar_eko, berakna_alla,
    berakna_stod, tier,
)

BASE_DJUR = (("NOT_OVER_6M", 20), ("FAR_GET", 10))  # 21.5 DE
DE_40 = (("NOT_OVER_6M", 40),)
DE_5 = (("NOT_OVER_6M", 5),)
ORGANIC = {"eko_fran": date(2020, 1, 1)}  # organic, no end date (D-10)


def gard(nr="FG-10001", sokande="S-0001", registrerad=date(2020, 1, 1), eko_fran=None, eko_till=None) -> Gard:
    return Gard(nr, sokande, "Skåne", registrerad, eko_fran, eko_till)


def ansokan(aid="A-0001", nr="FG-10001", inkommen=date(2027, 4, 2), ha="30", djur=BASE_DJUR):
    a = Ansokan(aid, nr, inkommen, None if ha is None else Decimal(ha))
    return a, [Djur(aid, Djurslag(kind), n) for kind, n in djur]


def single(nr="FG-10001", gard_finns=True, registrerad=date(2020, 1, 1), eko_fran=None, eko_till=None,
           inkommen=date(2027, 4, 2), ha="30", djur=BASE_DJUR) -> Berakning:
    a, d = ansokan("A-0001", nr, inkommen, ha, djur)
    return berakna_stod(a, gard(nr, "S-0001", registrerad, eko_fran, eko_till) if gard_finns else None, d)


def run(gardar, *apps) -> dict[str, Berakning]:
    """berakna_alla on several applications; apps are (Ansokan, [Djur]) pairs."""
    res = berakna_alla(Dataset((), tuple(gardar), tuple(a for a, _ in apps), tuple(x for _, d in apps for x in d)))
    return {b.ansokan_id: b for b in res.berakningar}


def outcome(b: Berakning) -> tuple[str, int, str]:
    return b.beslut.value, b.belopp_kr, b.orsak


# --- Step 0: the worked example (rules.md, spec 3.3) is the first test -----------------------


def test_worked_example_r4_36000():
    b = single()
    assert b.ansokan_id == "A-0001"
    assert b.sokande_id == "S-0001"
    assert b.avslag_steg is None                           # steps 1-5 pass
    assert b.forseningsdagar == 0                          # step 4: inside the window
    assert b.de_totalt == Decimal("21.5")                  # step 5: 20 x 1 + 10 x 0.15
    assert b.stodberattigad_areal_ha == Decimal("30")      # step 6: min(30, 107.5)
    assert b.belopp_utan_r5 == b.grundbelopp == Decimal("36000")  # R5 does not count
    assert b.eko is False
    assert b.belopp_fore_tak_kr == 36000
    assert b.belopp_kr == 36000                            # step 7: room 80,000, R6 does not count
    assert b.beslut is BeslutTyp.BEVILJAD                  # step 8
    assert b.koder == () and b.orsak == ""
    res = berakna_alla(Dataset((), (gard(),), (ansokan()[0],), tuple(ansokan()[1])))
    assert res.utbetalningar == (Utbetalning("A-0001", date(2027, 12, 20), 36000),)  # step 9 (D-12)


# --- Single applications: every row of plan.md 9.3 that needs one application ----------------

CASES = [
    # (fall_id, change from the base case, beslut, belopp_kr, orsak)
    ("TC-00", {}, "BEVILJAD", 36000, ""),
    ("TC-R1-01", {"nr": "FG-1234"}, "AVSLAG", 0, "R1"),
    ("TC-R1-02", {"nr": "fg-12345"}, "AVSLAG", 0, "R1"),
    ("TC-R1-03", {"nr": "FG-99999", "gard_finns": False}, "AVSLAG", 0, "R1"),
    ("TC-R1-03b", {"nr": "FG-１２３４５"}, "AVSLAG", 0, "R1"),  # D-01: non-ASCII digits are not [0-9]
    ("TC-R1-04", {"registrerad": date(2026, 12, 31)}, "BEVILJAD", 36000, ""),
    ("TC-R1-05", {"registrerad": date(2027, 1, 1)}, "AVSLAG", 0, "R1"),
    ("TC-R2-01", {"inkommen": date(2027, 2, 28)}, "AVSLAG", 0, "R2"),
    ("TC-R2-02", {"inkommen": date(2027, 3, 1)}, "BEVILJAD", 36000, ""),
    ("TC-R2-03", {"inkommen": date(2027, 4, 15)}, "BEVILJAD", 36000, ""),
    ("TC-R2-04", {"inkommen": date(2027, 4, 16)}, "DELVIS", 35640, "R2:-1%"),
    ("TC-R2-05", {"inkommen": date(2027, 4, 19)}, "DELVIS", 35280, "R2:-2%"),
    ("TC-R2-06", {"inkommen": date(2027, 5, 6)}, "DELVIS", 30960, "R2:-14%"),
    ("TC-R2-07", {"inkommen": date(2027, 5, 7)}, "DELVIS", 30600, "R2:-15%"),
    ("TC-R2-08", {"inkommen": date(2027, 5, 10)}, "DELVIS", 30240, "R2:-16%"),
    ("TC-R2-09", {"inkommen": date(2027, 5, 11)}, "AVSLAG", 0, "R2"),
    ("TC-R3-01", {"ha": "20", "djur": DE_5}, "BEVILJAD", 24000, ""),
    ("TC-R3-02", {"djur": (("FAR_GET", 33),)}, "AVSLAG", 0, "R3"),
    ("TC-R3-03", {"djur": (("NOT_UNDER_6M", 12),)}, "AVSLAG", 0, "R3"),
    ("TC-R3-04", {"ha": "20", "djur": (("NOT_UNDER_6M", 13),)}, "BEVILJAD", 24000, ""),
    ("TC-R3-05", {"djur": ()}, "AVSLAG", 0, "R3"),
    ("TC-R3-06", {"djur": (("NOT_OVER_6M", 0),)}, "AVSLAG", 0, "R3"),  # D-14: 0 animals is R3
    ("TC-R4-01", {"ha": "50", "djur": DE_40}, "BEVILJAD", 60000, ""),
    ("TC-R4-02", {"ha": "50.5", "djur": DE_40}, "BEVILJAD", 60300, ""),
    ("TC-R4-03", {"ha": "80", "djur": DE_40}, "BEVILJAD", 78000, ""),
    ("TC-R4-04", {"ha": "150", "djur": DE_40}, "DELVIS", 80000, "R6"),
    ("TC-R5-01", {"ha": "40", "djur": (("NOT_OVER_6M", 6),)}, "DELVIS", 36000, "R5"),
    ("TC-R5-02", {"ha": "30", "djur": (("NOT_OVER_6M", 6),)}, "BEVILJAD", 36000, ""),
    ("TC-R5-03", {"ha": "150", "djur": (("NOT_OVER_6M", 24),)}, "DELVIS", 80000, "R6"),
    ("TC-R5-04", {"ha": "120", "djur": (("NOT_OVER_6M", 18),)}, "DELVIS", 80000, "R5;R6"),
    ("TC-R8-01", {"eko_fran": date(2027, 3, 1)}, "BEVILJAD", 41400, ""),
    ("TC-R8-02", {"eko_fran": date(2027, 3, 2)}, "BEVILJAD", 36000, ""),
    ("TC-R8-03", {**ORGANIC, "eko_till": date(2027, 4, 15)}, "BEVILJAD", 41400, ""),
    ("TC-R8-04", {**ORGANIC, "eko_till": date(2027, 4, 14)}, "BEVILJAD", 36000, ""),
    ("TC-R8-05", {**ORGANIC, "inkommen": date(2027, 4, 20)}, "DELVIS", 40158, "R2:-3%"),
    ("TC-R8-06", {**ORGANIC, "ha": "70", "djur": DE_40}, "DELVIS", 80000, "R6"),
    ("TC-RND-01", {**ORGANIC, "ha": "20.25", "djur": DE_5, "inkommen": date(2027, 4, 29)}, "DELVIS", 25151, "R2:-10%"),
    ("TC-R9-01", {"ha": "0.40", "djur": DE_5}, "AVSLAG", 0, "R9"),
    ("TC-R9-02", {"ha": "0.42", "djur": DE_5}, "BEVILJAD", 504, ""),
    ("TC-R9-03", {"ha": "0.45", "djur": DE_5, "inkommen": date(2027, 5, 10)}, "AVSLAG", 0, "R2:-16%;R9"),
    ("TC-R9-04", {"ha": "0.49", "djur": DE_5, "inkommen": date(2027, 5, 7)}, "DELVIS", 500, "R2:-15%"),
    ("TC-D14-01", {"ha": None}, "AVSLAG", 0, "DATA:betesmark_ha"),
    ("TC-D14-02", {"ha": "-5"}, "AVSLAG", 0, "DATA:betesmark_ha"),
    ("TC-D14-03", {"ha": "0"}, "AVSLAG", 0, "DATA:betesmark_ha"),
    ("TC-D14-04", {"ha": None, "inkommen": None}, "AVSLAG", 0, "DATA:inkommen_datum;DATA:betesmark_ha"),
    ("TC-D14-05", {"nr": "FG-1234", "ha": None}, "AVSLAG", 0, "DATA:betesmark_ha"),
    ("TC-ORD-01", {"inkommen": date(2027, 5, 12), "djur": (("NOT_OVER_6M", 2),)}, "AVSLAG", 0, "R2"),
    ("TC-D16-01", {"ha": "150", "djur": (("NOT_OVER_6M", 18),), "inkommen": date(2027, 4, 20)},
     "DELVIS", 80000, "R5;R2:-3%;R6"),
]


@pytest.mark.parametrize(("fall_id", "change", "beslut", "belopp_kr", "orsak"), CASES, ids=[c[0] for c in CASES])
def test_single_application(fall_id, change, beslut, belopp_kr, orsak):
    b = single(**change)
    assert outcome(b) == (beslut, belopp_kr, orsak)
    assert b.koder == (tuple(orsak.split(";")) if orsak else ())


def test_tc_rnd_01_exact_decimals_and_one_half_up_rounding():
    """D-22: 24,300 x 1.15 x 0.90 = 25,150.5 exactly, rounded half up. Floats or round() give 25,150."""
    b = single(**ORGANIC, ha="20.25", djur=DE_5, inkommen=date(2027, 4, 29))
    assert b.grundbelopp == Decimal("24300") and b.eko is True and b.forseningsdagar == 10
    assert b.belopp_fore_tak_kr == b.belopp_kr == 25151
    assert round(24300 * 1.15 * 0.90) == 25150  # the two bugs this case catches


# --- The trace: which fields are set when (data-model.md, berakning) -------------------------


def test_data_rejection_keeps_the_applicant_but_no_steps():
    """data-model.md: sokande_id is filled whenever the farm exists, whatever the decision."""
    b = single(ha=None)
    assert (b.avslag_steg, b.sokande_id) == (AvslagSteg.DATA, "S-0001")
    assert b.forseningsdagar is b.de_totalt is b.stodberattigad_areal_ha is b.belopp_fore_tak_kr is None


def test_r1_rejection_sokande_only_when_the_farm_exists():
    late = single(registrerad=date(2027, 1, 1))
    missing = single(nr="FG-99999", gard_finns=False)
    assert (late.avslag_steg, late.sokande_id) == (AvslagSteg.R1, "S-0001")
    assert (missing.avslag_steg, missing.sokande_id) == (AvslagSteg.R1, None)


def test_berakna_stod_ignores_a_farm_with_another_number():
    a, d = ansokan(nr="FG-10002")
    b = berakna_stod(a, gard("FG-10001"), d)
    assert (b.avslag_steg, b.sokande_id) == (AvslagSteg.R1, None)


def test_r2_rejection_sets_no_late_days():
    b = single(inkommen=date(2027, 5, 11))
    assert b.avslag_steg is AvslagSteg.R2
    assert b.forseningsdagar is None and b.de_totalt is None


def test_r3_rejection_keeps_late_days_and_de():
    b = single(djur=(("FAR_GET", 33),), inkommen=date(2027, 4, 16))
    assert b.avslag_steg is AvslagSteg.R3
    assert (b.forseningsdagar, b.de_totalt) == (1, Decimal("4.95"))
    assert b.stodberattigad_areal_ha is b.grundbelopp is b.eko is b.belopp_fore_tak_kr is None


def test_r9_rejection_has_every_field():
    b = single(ha="0.40", djur=DE_5)
    assert b.avslag_steg is AvslagSteg.R9
    assert b.stodberattigad_areal_ha == Decimal("0.40") and b.grundbelopp == Decimal("480")
    assert (b.belopp_fore_tak_kr, b.belopp_kr) == (480, 0)


def test_r5_area_is_not_rounded():
    b = single(ha="40", djur=(("NOT_UNDER_6M", 13), ("FAR_GET", 1)))  # 5.35 DE -> 26.75 ha
    assert b.stodberattigad_areal_ha == Decimal("26.75")
    assert b.belopp_utan_r5 == Decimal("48000") and b.grundbelopp == Decimal("32100")
    assert outcome(b) == ("DELVIS", 32100, "R5")


def test_animal_rows_of_one_kind_are_added():
    """D-19: two NOT_OVER_6M rows of 3 and 2 make 5.0 DE, so R3 passes."""
    b = single(ha="20", djur=(("NOT_OVER_6M", 3), ("NOT_OVER_6M", 2)))
    assert b.de_totalt == Decimal("5") and outcome(b) == ("BEVILJAD", 24000, "")


# --- R7 and the cap need several applications (berakna_alla) ---------------------------------


def test_tc_r7_01_latest_date_counts():
    r = run([gard()], ansokan("A-0001", inkommen=date(2027, 4, 1)), ansokan("A-0002", inkommen=date(2027, 4, 5)))
    assert outcome(r["A-0001"]) == ("AVSLAG", 0, "R7") and outcome(r["A-0002"]) == ("BEVILJAD", 36000, "")


def test_tc_r7_02_same_date_highest_id_counts():
    r = run([gard()], ansokan("A-0002"), ansokan("A-0001"))
    assert outcome(r["A-0001"]) == ("AVSLAG", 0, "R7") and outcome(r["A-0002"]) == ("BEVILJAD", 36000, "")


def test_tc_r7_03_the_latest_counts_even_when_too_late():
    """D-18: the 05-12 application wins R7, then fails R2. Neither is paid."""
    r = run([gard()], ansokan("A-0001"), ansokan("A-0002", inkommen=date(2027, 5, 12)))
    assert outcome(r["A-0001"]) == ("AVSLAG", 0, "R7") and outcome(r["A-0002"]) == ("AVSLAG", 0, "R2")


def test_tc_r7_04_an_undated_application_does_not_compete():
    r = run([gard()], ansokan("A-0001"), ansokan("A-0002", inkommen=None))
    assert outcome(r["A-0001"]) == ("BEVILJAD", 36000, "")
    assert outcome(r["A-0002"]) == ("AVSLAG", 0, "DATA:inkommen_datum")


def test_tc_r7_05_r7_comes_before_r2():
    r = run([gard()], ansokan("A-0001", inkommen=date(2027, 2, 20)), ansokan("A-0002"))
    assert outcome(r["A-0001"]) == ("AVSLAG", 0, "R7") and outcome(r["A-0002"]) == ("BEVILJAD", 36000, "")


def test_r7_a_later_application_with_invalid_data_does_not_compete():
    """D-18: only applications that passed the data check compete, whatever their date."""
    r = run([gard()], ansokan("A-0001"), ansokan("A-0002", inkommen=date(2027, 4, 5), ha="-5"))
    assert outcome(r["A-0001"]) == ("BEVILJAD", 36000, "")
    assert outcome(r["A-0002"]) == ("AVSLAG", 0, "DATA:betesmark_ha")


def two_farms():
    return [gard("FG-10001"), gard("FG-10002")]


def test_tc_r6_01_cap_fills_in_date_order():
    r = run(two_farms(), ansokan("A-0001", ha="80", djur=DE_40, inkommen=date(2027, 4, 1)),
            ansokan("A-0002", nr="FG-10002"))
    assert outcome(r["A-0001"]) == ("BEVILJAD", 78000, "") and outcome(r["A-0002"]) == ("DELVIS", 2000, "R6")


def test_tc_r6_02_cap_leaves_under_500():
    """D-20: 2 kr of room left is under 500 kr: AVSLAG, R6;R9."""
    r = run(two_farms(), ansokan("A-0001", ha="83.33", djur=DE_40, inkommen=date(2027, 4, 1)),
            ansokan("A-0002", nr="FG-10002"))
    assert outcome(r["A-0001"]) == ("BEVILJAD", 79998, "") and outcome(r["A-0002"]) == ("AVSLAG", 0, "R6;R9")
    assert r["A-0002"].avslag_steg is AvslagSteg.R9 and r["A-0002"].belopp_fore_tak_kr == 36000


def test_tc_r6_03_earlier_application_first():
    r = run(two_farms(), ansokan("A-0001", ha="80", djur=DE_40, inkommen=date(2027, 4, 1)),
            ansokan("A-0002", nr="FG-10002", inkommen=date(2027, 3, 15)))
    assert outcome(r["A-0001"]) == ("DELVIS", 44000, "R6") and outcome(r["A-0002"]) == ("BEVILJAD", 36000, "")


def test_tc_r6_04_same_date_lower_id_first():
    r = run(two_farms(), ansokan("A-0002", nr="FG-10002", inkommen=date(2027, 4, 1)),
            ansokan("A-0001", ha="80", djur=DE_40, inkommen=date(2027, 4, 1)))
    assert outcome(r["A-0001"]) == ("BEVILJAD", 78000, "") and outcome(r["A-0002"]) == ("DELVIS", 2000, "R6")


def test_tc_r6_05_an_application_under_500_uses_no_room():
    """D-20: B (360 kr) is rejected under R9 and uses no room, so C gets the 800 kr left."""
    r = run([gard("FG-10001"), gard("FG-10002"), gard("FG-10003")],
            ansokan("A-0001", ha="82", djur=DE_40, inkommen=date(2027, 4, 1)),
            ansokan("A-0002", nr="FG-10002", ha="0.30", djur=DE_5, inkommen=date(2027, 4, 2)),
            ansokan("A-0003", nr="FG-10003", inkommen=date(2027, 4, 3)))
    assert outcome(r["A-0001"]) == ("BEVILJAD", 79200, "")
    assert outcome(r["A-0002"]) == ("AVSLAG", 0, "R9")
    assert outcome(r["A-0003"]) == ("DELVIS", 800, "R6")


def test_cap_is_per_applicant():
    r = run([gard("FG-10001", "S-0001"), gard("FG-10002", "S-0002")],
            ansokan("A-0001", ha="80", djur=DE_40), ansokan("A-0002", nr="FG-10002", ha="80", djur=DE_40))
    assert outcome(r["A-0001"]) == outcome(r["A-0002"]) == ("BEVILJAD", 78000, "")


# --- Result shape, payouts and determinism (spec 2.4, 3.5) -----------------------------------


def scenario() -> Dataset:
    gardar = (gard("FG-10001"), gard("FG-10002"), gard("FG-10003", "S-0002"))
    apps = [ansokan("A-0001", ha="80", djur=DE_40, inkommen=date(2027, 4, 1)), ansokan("A-0002", nr="FG-10002"),
            ansokan("A-0003", nr="FG-10003", ha="0.4", djur=DE_5), ansokan("A-0004", nr="FG-10003"),
            ansokan("A-0005", nr="FG-1234")]
    return Dataset((), gardar, tuple(a for a, _ in apps), tuple(x for _, d in apps for x in d))


def test_payouts_exactly_for_500_kr_or_more():
    res = berakna_alla(scenario())
    assert [b.ansokan_id for b in res.berakningar] == ["A-0001", "A-0002", "A-0003", "A-0004", "A-0005"]
    assert [(u.ansokan_id, u.belopp_kr) for u in res.utbetalningar] == [("A-0001", 78000), ("A-0002", 2000),
                                                                        ("A-0004", 36000)]
    assert {u.utbetald_datum for u in res.utbetalningar} == {date(2027, 12, 20)}
    assert [(x.ansokan_id, x.beslut, x.belopp_kr, x.orsak) for x in res.beslut] == [
        (b.ansokan_id, b.beslut, b.belopp_kr, b.orsak) for b in res.berakningar]


def test_input_order_does_not_matter():
    ds = scenario()
    rng = random.Random(8)
    for _ in range(5):
        shuffled = Dataset(ds.sokande, tuple(rng.sample(ds.gardar, len(ds.gardar))),
                           tuple(rng.sample(ds.ansokningar, len(ds.ansokningar))), tuple(rng.sample(ds.djur, len(ds.djur))))
        assert berakna_alla(shuffled) == berakna_alla(ds)


def test_global_decimal_context_is_untouched():
    before = getcontext().copy()
    berakna_alla(scenario())
    after = getcontext()
    assert (after.prec, after.rounding, after.traps) == (before.prec, before.rounding, before.traps)


# --- Helpers: tier (R4, D-06) and ar_eko (D-10) ----------------------------------------------


@pytest.mark.parametrize(("ha", "kr"), [("0", "0"), ("0.4", "480"), ("50", "60000"), ("50.1", "60060"),
                                        ("50.5", "60300"), ("100", "90000"), ("150", "90000"), ("2500", "90000")])
def test_tier(ha, kr):
    assert tier(Decimal(ha)) == Decimal(kr)


@pytest.mark.parametrize(("fran", "till", "eko"), [
    (None, None, False), (date(2027, 3, 1), None, True), (date(2027, 3, 2), None, False),
    (date(2020, 1, 1), date(2027, 4, 15), True), (date(2020, 1, 1), date(2027, 4, 14), False),
    (date(2026, 6, 1), date(2025, 1, 1), False),  # end before start: never organic (D-10)
])
def test_ar_eko(fran, till, eko):
    assert ar_eko(gard(eko_fran=fran, eko_till=till)) is eko


# --- Constructor checks (spec 2.2, 2.3) ------------------------------------------------------


@pytest.mark.parametrize("make", [
    lambda: Gard("FG-10001", "", "Skåne", date(2020, 1, 1), None, None),
    lambda: Ansokan("A-0001", "FG-10001", date(2027, 4, 2), 30.0),
    lambda: Ansokan("A-0001", "FG-10001", date(2027, 4, 2), Decimal("NaN")),
    lambda: Djur("A-0001", Djurslag.NOT_OVER_6M, -1),
    lambda: Djur("A-0001", Djurslag.NOT_OVER_6M, True),
    lambda: Djur("A-0001", Djurslag.NOT_OVER_6M, 1.5),
    lambda: Djur("A-0001", "HAST", 1),
])
def test_invalid_records_are_refused(make):
    with pytest.raises(ValueError):
        make()


def test_dataset_refuses_structural_problems():
    a, d = ansokan()
    with pytest.raises(ValueError, match="ansokan_id"):
        Dataset((), (gard(),), (a, a), ())
    with pytest.raises(ValueError, match="gardsnummer"):
        Dataset((), (gard(), gard()), (a,), ())
    with pytest.raises(ValueError, match="djur"):
        Dataset((), (gard(),), (a,), (replace(d[0], ansokan_id="A-9999"),))
