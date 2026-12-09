"""CSV conversion (plan/spec/08-engine.md 4.1) and scripts/run_engine.py --source csv (4.5)."""

import csv
import re
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest

from app.engine import AvslagSteg, BeslutTyp, Djurslag, berakna_alla
from app.storage import BERAKNING_KOLUMNER
from app.storage.csv_files import read_dataset, write_resultat
from scripts import run_engine
from scripts.generate_data import DATA_DIR, HEADERS

SCHEMA = Path(__file__).resolve().parents[1] / "db" / "schema.sql"


def write_csvs(d: Path, ansokan_rows: list[str], djur_rows: list[str] = (), gard_rows: list[str] = None) -> Path:
    gard_rows = gard_rows if gard_rows is not None else ["FG-10001,S-0001,Skåne,2020-01-01,,"]
    files = {
        "sokande": ["S-0001,Agnes Backlund,Skåne"],
        "gard": gard_rows,
        "ansokan": ansokan_rows,
        "djur": list(djur_rows),
    }
    d.mkdir(parents=True, exist_ok=True)
    for name, rows in files.items():
        (d / f"{name}.csv").write_text("\n".join([",".join(HEADERS[name]), *rows]) + "\n", encoding="utf-8")
    return d


def read_csv(path: Path) -> list[dict]:
    with open(path, encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


# --- Reading ---------------------------------------------------------------------------------


def test_reads_the_seed_data():
    ds = read_dataset(DATA_DIR)
    assert (len(ds.sokande), len(ds.gardar), len(ds.ansokningar)) == (400, 550, 600)
    assert all(a.betesmark_ha is None or isinstance(a.betesmark_ha, Decimal) for a in ds.ansokningar)
    assert any(a.inkommen_datum is None for a in ds.ansokningar)
    assert all(isinstance(d.djurslag, Djurslag) for d in ds.djur)


def test_conversions(tmp_path):
    ds = read_dataset(write_csvs(tmp_path, [
        "A-0001,FG-10001,2027-04-02,20.25",
        "A-0002,FG-10001,,",
        "A-0003,FG-1234,2027-04-02,-5",
        "A-0004,FG-10001,2027-04-02,0",
    ], ["A-0001,NOT_OVER_6M,25", "A-0001,FAR_GET,0"],
        ["FG-10001,S-0001,Skåne,2020-01-01,2020-01-01,"]))
    a1, a2, a3, a4 = ds.ansokningar
    assert a1.inkommen_datum == date(2027, 4, 2)
    assert a1.betesmark_ha == Decimal("20.25") and str(a1.betesmark_ha) == "20.25"  # never through float
    assert a2.inkommen_datum is None and a2.betesmark_ha is None  # "" -> None
    assert a3.betesmark_ha == Decimal("-5") and a4.betesmark_ha == Decimal("0")
    assert ds.gardar[0].eko_fran == date(2020, 1, 1) and ds.gardar[0].eko_till is None
    assert [(d.djurslag, d.antal) for d in ds.djur] == [(Djurslag.NOT_OVER_6M, 25), (Djurslag.FAR_GET, 0)]


@pytest.mark.parametrize(("ansokan", "djur"), [
    ("A-0001,FG-10001,2027-02-30,20", []),          # no such date
    ("A-0001,FG-10001,20270402,20", []),            # not YYYY-MM-DD
    ("A-0001,FG-10001,2027-04-02,tjugo", []),       # not a number
    ("A-0001,FG-10001,2027-04-02,NaN", []),         # not finite
    ("A-0001,FG-10001,2027-04-02,20", ["A-0001,HAST,3"]),          # unknown djurslag (D-19)
    ("A-0001,FG-10001,2027-04-02,20", ["A-0001,NOT_OVER_6M,-1"]),  # negative antal (D-19)
    ("A-0001,FG-10001,2027-04-02,20", ["A-0001,NOT_OVER_6M,1.5"]),  # non-integer antal (D-19)
    ("A-0001,FG-10001,2027-04-02,20", ["A-0002,NOT_OVER_6M,3"]),   # djur for an unknown application
])
def test_structural_problems_raise(tmp_path, ansokan, djur):
    with pytest.raises(ValueError):
        read_dataset(write_csvs(tmp_path, [ansokan], djur))


# --- Writing ---------------------------------------------------------------------------------


@pytest.fixture(scope="module")
def written(tmp_path_factory):
    res = berakna_alla(read_dataset(DATA_DIR))
    out = tmp_path_factory.mktemp("resultat")
    write_resultat(res, out)
    return res, out


def test_headers(written):
    _, out = written
    berakning_schema = re.search(r"CREATE TABLE berakning \((.*?)\n\);", SCHEMA.read_text(encoding="utf-8"), re.S)
    schema_columns = [line.split()[0] for line in berakning_schema.group(1).strip().splitlines()]
    assert (out / "beslut.csv").read_text(encoding="utf-8").split("\n")[0].split(",") == HEADERS["beslut"]
    assert (out / "utbetalning.csv").read_text(encoding="utf-8").split("\n")[0].split(",") == HEADERS["utbetalning"]
    assert list(BERAKNING_KOLUMNER) == schema_columns
    assert (out / "berakning.csv").read_text(encoding="utf-8").split("\n")[0].split(",") == schema_columns


def test_round_trip(written):
    """write_resultat, then read back with csv: the same values, sorted by ansokan_id."""
    res, out = written

    def dec(text):
        return None if text == "" else Decimal(text)

    def num(text):
        return None if text == "" else int(text)

    assert [(r["ansokan_id"], BeslutTyp(r["beslut"]), int(r["belopp_kr"]), r["orsak"])
            for r in read_csv(out / "beslut.csv")] == [(b.ansokan_id, b.beslut, b.belopp_kr, b.orsak) for b in res.beslut]
    assert [(r["ansokan_id"], date.fromisoformat(r["utbetald_datum"]), int(r["belopp_kr"]))
            for r in read_csv(out / "utbetalning.csv")] == [
        (u.ansokan_id, u.utbetald_datum, u.belopp_kr) for u in res.utbetalningar]
    assert [(r["ansokan_id"], r["sokande_id"] or None, AvslagSteg(r["avslag_steg"]) if r["avslag_steg"] else None,
             num(r["forseningsdagar"]), dec(r["de_totalt"]), dec(r["stodberattigad_areal_ha"]),
             dec(r["belopp_utan_r5"]), dec(r["grundbelopp"]), {"true": True, "false": False, "": None}[r["eko"]],
             num(r["belopp_fore_tak_kr"])) for r in read_csv(out / "berakning.csv")] == [
        (b.ansokan_id, b.sokande_id, b.avslag_steg, b.forseningsdagar, b.de_totalt, b.stodberattigad_areal_ha,
         b.belopp_utan_r5, b.grundbelopp, b.eko, b.belopp_fore_tak_kr) for b in res.berakningar]


def test_number_format(tmp_path):
    """Decimals without exponent or trailing zeros; booleans as true/false; UTF-8 and \\n."""
    ds = read_dataset(write_csvs(tmp_path / "in", ["A-0001,FG-10001,2027-04-02,30"],
                                 ["A-0001,NOT_OVER_6M,20", "A-0001,FAR_GET,10"]))
    write_resultat(berakna_alla(ds), tmp_path / "out")
    raw = (tmp_path / "out" / "berakning.csv").read_bytes()
    assert b"\r" not in raw
    assert raw.decode("utf-8").split("\n")[1] == "A-0001,S-0001,,0,21.5,30,36000,36000,false,36000"
    assert (tmp_path / "out" / "beslut.csv").read_text(encoding="utf-8").split("\n")[1] == "A-0001,BEVILJAD,36000,"


# --- scripts/run_engine.py -------------------------------------------------------------------


def test_run_engine_csv(tmp_path, capsys):
    assert run_engine.main(["--source", "csv", "--out", str(tmp_path)]) == 0
    assert {p.name for p in tmp_path.iterdir()} == {"beslut.csv", "utbetalning.csv", "berakning.csv"}
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in lines] == ["BEVILJAD", "DELVIS", "AVSLAG", "Paid"]
    assert re.fullmatch(r"AVSLAG +\d+ +0 kr", lines[2])


def test_run_engine_fails_with_exit_1(tmp_path, capsys):
    assert run_engine.main(["--source", "csv", "--data-dir", str(tmp_path / "missing"), "--out", str(tmp_path)]) == 1
    assert "run_engine:" in capsys.readouterr().err


def test_run_engine_needs_a_source():
    with pytest.raises(SystemExit):
        run_engine.main([])
