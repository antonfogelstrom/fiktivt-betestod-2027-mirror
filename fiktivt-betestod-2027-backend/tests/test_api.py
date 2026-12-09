"""The API (plan/spec/09-api.md 6.8), on the fixed test data set of 6.7 unless a test says otherwise."""

import copy
import shutil
from decimal import Decimal
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.api_models import BerakningRequest
from app.engine import BeslutTyp
from app.main import app
from app.storage.csv_files import read_dataset
from app.store import Store
from scripts.generate_data import DATA_DIR

MINIMAL = Path(__file__).parent / "fixtures" / "minimal"

WORKED = {  # the worked example in docs/rules.md, as the calculator sends it (no ansokan_id)
    "ansokan": {"gardsnummer": "FG-10001", "inkommen_datum": "2027-04-02", "betesmark_ha": 30},
    "gard": {"registrerad_datum": "2012-05-14", "eko_fran": None, "eko_till": None},
    "djur": [{"djurslag": "NOT_OVER_6M", "antal": 20}, {"djurslag": "FAR_GET", "antal": 10}],
}


def request(ansokan=None, gard="unchanged", djur=None) -> dict:
    body = copy.deepcopy(WORKED)
    body["ansokan"].update(ansokan or {})
    if gard != "unchanged":
        body["gard"] = gard if gard is None else {**body["gard"], **gard}
    if djur is not None:
        body["djur"] = djur
    return body


# --- POST /berakna ---------------------------------------------------------------------------


def test_berakna_worked_example_with_the_default_id(client):
    r = client.post("/berakna", json=request())
    assert r.status_code == 200
    body = r.json()
    assert (body["ansokan_id"], body["beslut"], body["belopp_kr"], body["orsak"]) == ("A-0000", "BEVILJAD", 36000, "")
    assert body["utbetalning"] == {"utbetald_datum": "2027-12-20", "belopp_kr": 36000}


@pytest.mark.parametrize(("body", "orsak", "steg"), [
    (request({"betesmark_ha": -5}), "DATA:betesmark_ha", "DATA"),
    (request({"betesmark_ha": 0}), "DATA:betesmark_ha", "DATA"),  # D-17
    (request({"betesmark_ha": None}), "DATA:betesmark_ha", "DATA"),
    (request({"inkommen_datum": None}), "DATA:inkommen_datum", "DATA"),
    (request({"inkommen_datum": None, "betesmark_ha": None}), "DATA:inkommen_datum;DATA:betesmark_ha", "DATA"),
    (request(gard=None), "R1", "R1"),
    (request({"gardsnummer": "FG-1234"}), "R1", "R1"),
    (request(djur=[]), "R3", "R3"),  # no animals: 0 DE (D-14)
])
def test_berakna_decides_business_invalid_input(client, body, orsak, steg):
    r = client.post("/berakna", json=body)
    assert r.status_code == 200
    out = r.json()
    assert (out["beslut"], out["belopp_kr"], out["orsak"], out["utbetalning"]) == ("AVSLAG", 0, orsak, None)
    assert out["koder"] == orsak.split(";") and out["berakning"]["avslag_steg"] == steg


@pytest.mark.parametrize(("body", "loc"), [
    (request(djur=[{"djurslag": "HAST", "antal": 3}]), ["body", "djur", 0, "djurslag"]),  # D-19
    (request(djur=[{"djurslag": "FAR_GET", "antal": -1}]), ["body", "djur", 0, "antal"]),
    (request(djur=[{"djurslag": "FAR_GET", "antal": 1.5}]), ["body", "djur", 0, "antal"]),
    (request(djur=[{"djurslag": "FAR_GET", "antal": True}]), ["body", "djur", 0, "antal"]),
    (request(djur=[{"djurslag": "FAR_GET", "antal": "3"}]), ["body", "djur", 0, "antal"]),
    (request(djur=[{"djurslag": "FAR_GET", "antal": 1}] * 11), ["body", "djur"]),
    (request({"inkommen_datum": "2027-02-30"}), ["body", "ansokan", "inkommen_datum"]),
    (request({"inkommen_datum": "20270402"}), ["body", "ansokan", "inkommen_datum"]),
    (request({"inkommen_datum": 1806278400}), ["body", "ansokan", "inkommen_datum"]),  # not a Unix timestamp
    (request(gard={"registrerad_datum": "2012-13-01"}), ["body", "gard", "registrerad_datum"]),
    (request({"betesmark_ha": "30"}), ["body", "ansokan", "betesmark_ha"]),
    (request({"betesmark_ha": 2e6}), ["body", "ansokan", "betesmark_ha"]),
    (request({"gardsnummer": "F" * 51}), ["body", "ansokan", "gardsnummer"]),
    (request({"ansokan_id": "A" * 21}), ["body", "ansokan", "ansokan_id"]),
])
def test_berakna_refuses_structurally_invalid_input(client, body, loc):
    r = client.post("/berakna", json=body)
    assert r.status_code == 422
    assert loc in [d["loc"][:len(loc)] for d in r.json()["detail"]]


def test_berakna_requires_every_field(client):
    for key in ("ansokan", "gard", "djur"):
        body = request()
        del body[key]
        assert client.post("/berakna", json=body).status_code == 422, key
    body = request()
    del body["ansokan"]["inkommen_datum"]
    assert client.post("/berakna", json=body).status_code == 422


def test_berakna_rounding_trap_end_to_end(client):
    """TC-RND-01 / D-22: 20.25 ha, organic, received 04-29 (10 days): 25,150.5 rounds up to 25,151."""
    r = client.post("/berakna", json=request({"inkommen_datum": "2027-04-29", "betesmark_ha": 20.25},
                                             gard={"eko_fran": "2020-01-01"}, djur=[{"djurslag": "NOT_OVER_6M", "antal": 5}]))
    out = r.json()
    assert (out["beslut"], out["belopp_kr"], out["orsak"]) == ("DELVIS", 25151, "R2:-10%")
    assert out["berakning"]["eko"] is True and out["berakning"]["grundbelopp"] == 24300


@pytest.mark.parametrize(("ha", "text"), [(20.25, "20.25"), (83.33, "83.33"), (30, "30.0"), (0.1, "0.1")])
def test_area_goes_through_its_shortest_text(ha, text):
    """6.5: Decimal(str(x)), so 83.33 is exactly 83.33, not 83.3299999999999982946974341757595539093017578125."""
    ansokan, _, _ = BerakningRequest.model_validate(request({"betesmark_ha": ha})).till_motorn()
    assert ansokan.betesmark_ha == Decimal(text) and str(ansokan.betesmark_ha) == text


def test_berakna_farm_takes_the_application_number(client):
    """The engine's Gard gets the application's farm number, so a registered farm is found (6.4)."""
    out = client.post("/berakna", json=request({"gardsnummer": "FG-55555"})).json()
    assert (out["beslut"], out["belopp_kr"]) == ("BEVILJAD", 36000)


# --- GET /beslut ------------------------------------------------------------------------------


@pytest.mark.parametrize(("params", "ids", "total"), [
    ({}, ["A-0001", "A-0002", "A-0003"], 3),
    ({"orsak": "R2"}, ["A-0002"], 1),
    ({"orsak": "R2:-3%"}, ["A-0002"], 1),
    ({"orsak": "R"}, [], 0),  # a prefix must end at ":"
    ({"orsak": "DATA"}, [], 0),
    ({"orsak": "R1"}, ["A-0003"], 1),
    ({"orsak": ""}, ["A-0001", "A-0002", "A-0003"], 3),  # empty = no filter, as in the frontend's mock
    ({"beslut": "AVSLAG"}, ["A-0003"], 1),
    ({"lan": "Kalmar"}, ["A-0001"], 1),
    ({"lan": "Gotland"}, [], 0),  # S-0003 lives there but has no farm
    ({"limit": 1, "offset": 1}, ["A-0002"], 3),
    ({"offset": 5}, [], 3),
    ({"beslut": "DELVIS", "lan": "Skåne", "orsak": "R2"}, ["A-0002"], 1),
])
def test_beslut_filters(client, params, ids, total):
    r = client.get("/beslut", params=params)
    assert r.status_code == 200
    body = r.json()
    assert [i["ansokan_id"] for i in body["items"]] == ids
    assert body["total"] == total
    assert (body["limit"], body["offset"]) == (params.get("limit", 50), params.get("offset", 0))


@pytest.mark.parametrize("params", [{"lan": "Narnia"}, {"beslut": "JA"}, {"limit": 0}, {"limit": 201},
                                    {"offset": -1}])
def test_beslut_refuses_invalid_parameters(client, params):
    assert client.get("/beslut", params=params).status_code == 422


# --- GET /ansokan/{ansokan_id} ----------------------------------------------------------------


def test_ansokan_not_found(client):
    r = client.get("/ansokan/A-9999")
    assert r.status_code == 404 and r.json() == {"detail": "ansokan not found"}


def test_ansokan_without_a_farm(client):
    body = client.get("/ansokan/A-0003").json()
    assert body["gard"] is None and body["sokande"] is None and body["utbetalning"] is None
    assert body["beslut"] == {"beslut": "AVSLAG", "belopp_kr": 0, "orsak": "R1", "koder": ["R1"]}
    assert body["berakning"]["avslag_steg"] == "R1" and body["berakning"]["de_totalt"] is None
    assert body["djur"] == [{"djurslag": "NOT_OVER_6M", "antal": 20}, {"djurslag": "FAR_GET", "antal": 10}]


# --- GET /statistik on the full seed data -----------------------------------------------------


@pytest.fixture(scope="module")
def seed_store() -> Store:
    return Store.berakna(read_dataset(DATA_DIR))


def test_statistik_on_the_seed_data(seed_store):
    s, res = seed_store.statistik, seed_store.resultat
    assert s["antal_ansokningar"] == 600
    assert [r["beslut"] for r in s["per_beslut"]] == [BeslutTyp.BEVILJAD, BeslutTyp.DELVIS, BeslutTyp.AVSLAG]
    assert sum(r["antal"] for r in s["per_beslut"]) == sum(r["antal"] for r in s["per_lan"]) == 600
    assert s["totalt_utbetalt_kr"] == sum(u.belopp_kr for u in res.utbetalningar) == sum(
        r["belopp_kr"] for r in s["per_lan"])
    assert s["antal_utbetalningar"] == len(res.utbetalningar)

    keys = [(-r["belopp_kr"], r["lan"] is None, r["lan"] or "") for r in s["per_lan"]]
    assert keys == sorted(keys) and s["per_lan"][-1]["lan"] is None  # null last (only rejections, 0 kr)
    assert len(s["per_lan"]) == 22  # 21 counties + farm numbers that match no farm

    kods = [r["kod"] for r in s["per_orsak"]]
    assert "R2:-%" in kods and not [k for k in kods if k.startswith("R2:-") and k != "R2:-%"]
    order = [(-r["antal"], r["kod"]) for r in s["per_orsak"]]
    assert order == sorted(order)
    assert sum(r["antal"] for r in s["per_orsak"]) == sum(len(b.koder) for b in res.berakningar)


def test_statistik_ties_sort_by_county_with_null_last(tmp_path):
    """per_lan ties on belopp_kr sort by county, and the null row comes after every county (6.4)."""
    shutil.copytree(MINIMAL, tmp_path, dirs_exist_ok=True)
    with open(tmp_path / "sokande.csv", "a", encoding="utf-8") as f:
        f.write("S-0004,Ines Lindqvist,Blekinge\n")
    with open(tmp_path / "gard.csv", "a", encoding="utf-8") as f:
        f.write("FG-10003,S-0003,Gotland,2016-01-01,,\nFG-10004,S-0004,Blekinge,2016-01-01,,\n")
    with open(tmp_path / "ansokan.csv", "a", encoding="utf-8") as f:  # both DATA:betesmark_ha, 0 kr
        f.write("A-0004,FG-10003,2027-04-02,-5\nA-0005,FG-10004,2027-04-02,0\n")

    per_lan = Store.berakna(read_dataset(tmp_path)).statistik["per_lan"]

    assert [(r["lan"], r["belopp_kr"]) for r in per_lan] == [
        ("Kalmar", 36000), ("Skåne", 34920), ("Blekinge", 0), ("Gotland", 0), (None, 0)]


# --- Startup (lifespan) -----------------------------------------------------------------------


def test_lifespan_loads_the_csvs_from_data_dir(monkeypatch):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DATA_DIR", str(MINIMAL))
    with TestClient(app) as c:  # `with` runs the lifespan: no override needed
        assert c.get("/statistik").json()["totalt_utbetalt_kr"] == 70920


def test_lifespan_fails_without_data(monkeypatch, tmp_path):
    """A startup failure stops the app, so Render shows a failed deploy (6.2)."""
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.setenv("DATA_DIR", str(tmp_path / "missing"))
    with pytest.raises(FileNotFoundError), TestClient(app):
        pass
