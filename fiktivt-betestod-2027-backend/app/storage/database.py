"""The engine's input and output in PostgreSQL (plan/spec/08-engine.md 4.4).

The tables are created by db/schema.sql (scripts/load_data.py). psycopg returns numeric as
Decimal and date as date, so only djurslag needs converting.
"""

from __future__ import annotations

import os

import psycopg

from app.engine import Ansokan, Dataset, Djur, Djurslag, Gard, Resultat, Sokande
from app.storage import (
    BERAKNING_KOLUMNER, BESLUT_KOLUMNER, UTBETALNING_KOLUMNER, berakning_rad, beslut_rad, utbetalning_rad,
)


def connect(url: str | None = None) -> psycopg.Connection:
    url = url or os.environ.get("DATABASE_URL")
    if not url:
        raise ValueError("DATABASE_URL is not set")
    return psycopg.connect(url)


def read_dataset(conn: psycopg.Connection) -> Dataset:
    def rows(sql: str) -> list[tuple]:
        return conn.execute(sql).fetchall()

    return Dataset(
        sokande=tuple(Sokande(*r) for r in rows("SELECT sokande_id, namn, lan FROM sokande ORDER BY sokande_id")),
        gardar=tuple(Gard(*r) for r in rows(
            "SELECT gardsnummer, sokande_id, lan, registrerad_datum, eko_fran, eko_till FROM gard ORDER BY gardsnummer")),
        ansokningar=tuple(Ansokan(*r) for r in rows(
            "SELECT ansokan_id, gardsnummer, inkommen_datum, betesmark_ha FROM ansokan ORDER BY ansokan_id")),
        djur=tuple(Djur(a, Djurslag(k), n) for a, k, n in rows(
            "SELECT ansokan_id, djurslag, antal FROM djur ORDER BY ansokan_id, djurslag")),
    )


def write_resultat(conn: psycopg.Connection, resultat: Resultat) -> None:
    """Replace beslut, utbetalning and berakning with resultat, in one transaction.

    COPY with write_row keeps "" as an empty string (not NULL), so an empty orsak is safe.
    """
    with conn.transaction(), conn.cursor() as cur:
        for table in ("utbetalning", "berakning", "beslut"):  # children before beslut
            cur.execute(f"DELETE FROM {table}")
        for table, columns, rows in [
            ("beslut", BESLUT_KOLUMNER, map(beslut_rad, resultat.beslut)),
            ("utbetalning", UTBETALNING_KOLUMNER, map(utbetalning_rad, resultat.utbetalningar)),
            ("berakning", BERAKNING_KOLUMNER, map(berakning_rad, resultat.berakningar)),
        ]:
            with cur.copy(f"COPY {table} ({', '.join(columns)}) FROM STDIN") as copy:
                for row in rows:
                    copy.write_row(row)
