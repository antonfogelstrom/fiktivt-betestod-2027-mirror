"""Run the engine on every application (plan/spec/08-engine.md 4.5). Everything is fictional.

--source db   reads DATABASE_URL, writes beslut, utbetalning and berakning back (one transaction)
--source csv  reads data/, writes data/resultat/{beslut,utbetalning,berakning}.csv (git-ignored)

Prints one line per decision type (count and kr), then the total paid. Exit code 0 on
success, 1 on any error (message on stderr).

Usage (from fiktivt-betestod-2027-backend/):
    uv run python scripts/run_engine.py --source db
    uv run python scripts/run_engine.py --source csv [--data-dir PATH] [--out PATH]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BACKEND_DIR.parent / "data"
sys.path.insert(0, str(BACKEND_DIR))  # run as a file, the script needs app/ on the path

from app.engine import BeslutTyp, Resultat, berakna_alla  # noqa: E402
from app.storage import csv_files, database  # noqa: E402


def summary(resultat: Resultat) -> list[str]:
    def kr(n: int) -> str:
        return f"{n:,}".replace(",", " ")

    lines = []
    for typ in BeslutTyp:
        beslut = [b for b in resultat.beslut if b.beslut is typ]
        lines.append(f"{typ.value:<8} {len(beslut):>4}  {kr(sum(b.belopp_kr for b in beslut)):>11} kr")
    paid = resultat.utbetalningar
    lines.append(f"Paid     {len(paid):>4}  {kr(sum(u.belopp_kr for u in paid)):>11} kr on 2027-12-20")
    return lines


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", choices=["db", "csv"], required=True, help="where to read the applications")
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR, help="csv: input folder (default: data/)")
    parser.add_argument("--out", type=Path, default=DATA_DIR / "resultat",
                        help="csv: output folder (default: data/resultat/)")
    args = parser.parse_args(argv)
    try:
        if args.source == "db":
            with database.connect() as conn:  # commits on success
                resultat = berakna_alla(database.read_dataset(conn))
                database.write_resultat(conn, resultat)
        else:
            resultat = berakna_alla(csv_files.read_dataset(args.data_dir))
            csv_files.write_resultat(resultat, args.out)
    except Exception as e:  # noqa: BLE001 - any failure: message and exit code 1
        print(f"run_engine: {type(e).__name__}: {e}", file=sys.stderr)
        return 1
    print("\n".join(summary(resultat)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
