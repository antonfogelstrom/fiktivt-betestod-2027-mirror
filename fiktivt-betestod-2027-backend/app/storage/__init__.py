"""Storage for the engine's input and output: CSV files (csv_files) and PostgreSQL (database).

The output columns are the tables in docs/data-model.md. The row builders here are shared,
so the CSV files and the database always hold the same values.
"""

from __future__ import annotations

from app.engine import Berakning, Beslut, Utbetalning

BESLUT_KOLUMNER = ("ansokan_id", "beslut", "belopp_kr", "orsak")
UTBETALNING_KOLUMNER = ("ansokan_id", "utbetald_datum", "belopp_kr")
BERAKNING_KOLUMNER = (  # data-model.md, in its column order; the decision itself is only in beslut
    "ansokan_id", "sokande_id", "avslag_steg", "forseningsdagar", "de_totalt", "stodberattigad_areal_ha",
    "belopp_utan_r5", "grundbelopp", "eko", "belopp_fore_tak_kr",
)


def beslut_rad(b: Beslut) -> tuple:
    return b.ansokan_id, b.beslut.value, b.belopp_kr, b.orsak


def utbetalning_rad(u: Utbetalning) -> tuple:
    return u.ansokan_id, u.utbetald_datum, u.belopp_kr


def berakning_rad(b: Berakning) -> tuple:
    return (b.ansokan_id, b.sokande_id, b.avslag_steg.value if b.avslag_steg else None, b.forseningsdagar,
            b.de_totalt, b.stodberattigad_areal_ha, b.belopp_utan_r5, b.grundbelopp, b.eko, b.belopp_fore_tak_kr)
