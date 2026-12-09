"""The engine's input and output as CSV files (plan/spec/08-engine.md 4.1).

Phase 1 conventions: UTF-8, comma-separated, a header row, "\\n" line endings, ISO dates,
an empty field = None. Areas are read with Decimal(text), never through float (D-22).
Anything that does not parse raises ValueError: a broken file is a structural problem,
not bad application data.
"""

from __future__ import annotations

import csv
import re
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from app.engine import Ansokan, Dataset, Djur, Djurslag, Gard, Resultat, Sokande
from app.storage import (
    BERAKNING_KOLUMNER, BESLUT_KOLUMNER, UTBETALNING_KOLUMNER, berakning_rad, beslut_rad, utbetalning_rad,
)

ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def read_dataset(data_dir: Path) -> Dataset:
    """Read sokande, gard, ansokan and djur from data_dir (beslut/utbetalning are output)."""
    return Dataset(
        sokande=tuple(Sokande(r["sokande_id"], r["namn"], r["lan"]) for r in _read(data_dir, "sokande")),
        gardar=tuple(Gard(r["gardsnummer"], r["sokande_id"], r["lan"], _date(r["registrerad_datum"]),
                          _optional(_date, r["eko_fran"]), _optional(_date, r["eko_till"]))
                     for r in _read(data_dir, "gard")),
        ansokningar=tuple(Ansokan(r["ansokan_id"], r["gardsnummer"], _optional(_date, r["inkommen_datum"]),
                                  _optional(_decimal, r["betesmark_ha"]))
                          for r in _read(data_dir, "ansokan")),
        djur=tuple(Djur(r["ansokan_id"], Djurslag(r["djurslag"]), int(r["antal"])) for r in _read(data_dir, "djur")),
    )


def write_resultat(resultat: Resultat, out_dir: Path) -> None:
    """Write beslut.csv, utbetalning.csv and berakning.csv to out_dir, sorted by ansokan_id."""
    out_dir.mkdir(parents=True, exist_ok=True)
    _write(out_dir / "beslut.csv", BESLUT_KOLUMNER, map(beslut_rad, resultat.beslut))
    _write(out_dir / "utbetalning.csv", UTBETALNING_KOLUMNER, map(utbetalning_rad, resultat.utbetalningar))
    _write(out_dir / "berakning.csv", BERAKNING_KOLUMNER, map(berakning_rad, resultat.berakningar))


def _read(data_dir: Path, table: str) -> list[dict[str, str]]:
    with open(data_dir / f"{table}.csv", encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def _write(path: Path, header: tuple[str, ...], rows) -> None:
    with open(path, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows([_text(v) for v in row] for row in rows)


def _optional(parse, text: str):
    return None if text == "" else parse(text)


def _date(text: str) -> date:
    if not ISO_DATE.fullmatch(text):
        raise ValueError(f"not an ISO date (YYYY-MM-DD): {text!r}")
    return date.fromisoformat(text)


def _decimal(text: str) -> Decimal:
    try:
        return Decimal(text)
    except InvalidOperation:
        raise ValueError(f"not a number: {text!r}") from None


def _text(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, Decimal):
        return format(value.normalize(), "f")  # 36000, 21.5, 30: no exponent, no trailing zeros
    if isinstance(value, date):
        return value.isoformat()
    return str(value)
