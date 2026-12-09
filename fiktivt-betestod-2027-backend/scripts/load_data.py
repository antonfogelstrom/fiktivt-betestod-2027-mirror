"""Load data/*.csv into Postgres (Phase 1).

Drops and recreates the seven tables (db/schema.sql), then COPYs the six CSVs
in, by explicit name (so data/README.md is ignored). berakning has no CSV: it
stays empty until the engine runs (issue #8). Running it again gives the same
result. Reads the connection string from DATABASE_URL (set by render.yaml on
Render).

data/beslut.csv must stay header-only: COPY reads an unquoted empty field as
NULL, and beslut.orsak is NOT NULL (an empty orsak would break the load).

Note: on Render this runs at every API start, so the tables are reset to the
CSVs each time (the free tier restarts after idling). Revisit in Phase 3 once
the engine writes beslut/utbetalning into the database.

Usage (from fiktivt-betestod-2027-backend/):
    DATABASE_URL=postgresql://... uv run python scripts/load_data.py
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BACKEND_DIR.parent / "data"
SCHEMA = BACKEND_DIR / "db" / "schema.sql"

# Parents before children, for the foreign keys.
TABLES = ["sokande", "gard", "ansokan", "djur", "beslut", "utbetalning"]


def load(database_url: str) -> dict[str, int]:
    counts = {}
    with psycopg.connect(database_url) as conn:  # one transaction: all or nothing
        conn.execute(SCHEMA.read_text(encoding="utf-8"))
        with conn.cursor() as cur:
            for table in TABLES:
                # Empty unquoted fields become NULL (CSV format default).
                with cur.copy(f"COPY {table} FROM STDIN (FORMAT csv, HEADER true, ENCODING 'UTF8')") as copy:
                    copy.write((DATA_DIR / f"{table}.csv").read_bytes())
                counts[table] = cur.execute(f"SELECT count(*) FROM {table}").fetchone()[0]
    return counts


if __name__ == "__main__":
    url = os.environ.get("DATABASE_URL")
    if not url:
        sys.exit("DATABASE_URL is not set")
    for table, n in load(url).items():
        print(f"loaded {n} rows into {table}")
