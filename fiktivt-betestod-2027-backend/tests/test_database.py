"""The engine against PostgreSQL (plan/spec/08-engine.md 4.4).

Skipped unless TEST_DATABASE_URL is set. That database is reset: every table is dropped,
recreated from db/schema.sql and loaded from data/ (scripts/load_data.py).
"""

import os
from collections import Counter

import pytest

from app.engine import berakna_alla
from app.storage import BERAKNING_KOLUMNER, berakning_rad, beslut_rad, utbetalning_rad
from app.storage import csv_files, database
from scripts.generate_data import DATA_DIR
from scripts.load_data import load

URL = os.environ.get("TEST_DATABASE_URL")
pytestmark = pytest.mark.skipif(not URL, reason="TEST_DATABASE_URL is not set")


@pytest.fixture(scope="module")
def conn():
    load(URL)
    with database.connect(URL) as c:
        yield c


def test_read_dataset_equals_the_csv_dataset(conn):
    db, files = database.read_dataset(conn), csv_files.read_dataset(DATA_DIR)
    for table in ("sokande", "gardar", "ansokningar", "djur"):
        assert Counter(getattr(db, table)) == Counter(getattr(files, table)), table


def test_write_resultat_passes_every_check_and_reads_back(conn):
    res = berakna_alla(database.read_dataset(conn))
    for _ in range(2):  # a second run replaces the first
        database.write_resultat(conn, res)
    conn.commit()

    def rows(sql):
        return Counter(tuple(r) for r in conn.execute(sql).fetchall())

    assert rows("SELECT ansokan_id, beslut, belopp_kr, orsak FROM beslut") == Counter(map(beslut_rad, res.beslut))
    assert rows("SELECT ansokan_id, utbetald_datum, belopp_kr FROM utbetalning") == Counter(
        map(utbetalning_rad, res.utbetalningar))
    assert rows(f"SELECT {', '.join(BERAKNING_KOLUMNER)} FROM berakning") == Counter(
        map(berakning_rad, res.berakningar))
    # An empty orsak stays an empty string: NOT NULL holds and BEVILJAD rows are not NULL.
    assert conn.execute("SELECT count(*) FROM beslut WHERE orsak = ''").fetchone()[0] == sum(
        1 for b in res.beslut if b.orsak == "") > 0
