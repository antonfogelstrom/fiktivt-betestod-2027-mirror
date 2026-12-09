"""The API's in-memory store (plan/spec/09-api.md 6.2). Everything is fictional.

At startup the API reads the input data (the database if DATABASE_URL is set, otherwise
the CSVs in DATA_DIR) and always recomputes every decision with the engine. It never
reads the beslut table, so the API and the database can only differ if the input differs.
"""

from __future__ import annotations

import os
import re
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

from fastapi import Request

from app.engine import (
    Ansokan, Berakning, BeslutTyp, Dataset, Djur, Gard, Resultat, Sokande, Utbetalning, berakna_alla,
)
from app.storage import csv_files, database

DEFAULT_DATA_DIR = Path(__file__).resolve().parents[2] / "data"
R2_AVDRAG = re.compile(r"R2:-[0-9]+%")


@dataclass(frozen=True, slots=True)
class AnsokanVy:
    """One application with everything the API shows about it."""
    ansokan: Ansokan
    gard: Gard | None  # None when no farm has the application's gardsnummer
    sokande: Sokande | None
    djur: tuple[Djur, ...]
    berakning: Berakning
    utbetalning: Utbetalning | None


class Store:
    def __init__(self, dataset: Dataset, resultat: Resultat) -> None:
        self.dataset, self.resultat = dataset, resultat
        gardar = {g.gardsnummer: g for g in dataset.gardar}
        sokande = {s.sokande_id: s for s in dataset.sokande}
        djur: dict[str, list[Djur]] = defaultdict(list)
        for d in dataset.djur:
            djur[d.ansokan_id].append(d)
        berakningar = {b.ansokan_id: b for b in resultat.berakningar}
        utbetalningar = {u.ansokan_id: u for u in resultat.utbetalningar}

        self.per_id: dict[str, AnsokanVy] = {}  # in ansokan_id order
        for a in sorted(dataset.ansokningar, key=lambda a: a.ansokan_id):
            gard = gardar.get(a.gardsnummer)
            self.per_id[a.ansokan_id] = AnsokanVy(
                a, gard, sokande.get(gard.sokande_id) if gard else None, tuple(djur[a.ansokan_id]),
                berakningar[a.ansokan_id], utbetalningar.get(a.ansokan_id))
        self.statistik = _statistik(list(self.per_id.values()))

    @classmethod
    def berakna(cls, dataset: Dataset) -> Store:
        return cls(dataset, berakna_alla(dataset))

    def lista(self, beslut: BeslutTyp | None = None, lan: str | None = None, orsak: str | None = None,
              limit: int = 50, offset: int = 0) -> tuple[int, list[AnsokanVy]]:
        """The matches in ansokan_id order: their total count, and the page asked for (spec 6.3)."""
        def matches(v: AnsokanVy) -> bool:
            if beslut is not None and v.berakning.beslut != beslut:
                return False
            if lan is not None and (v.gard is None or v.gard.lan != lan):  # the farm's county
                return False
            # orsak=p matches a code c == p or one that starts with p + ":" (R2 -> R2:-3%, DATA -> both).
            return not orsak or any(c == orsak or c.startswith(orsak + ":") for c in v.berakning.koder)

        rows = [v for v in self.per_id.values() if matches(v)]
        return len(rows), rows[offset:offset + limit]


def _statistik(vyer: list[AnsokanVy]) -> dict:
    """GET /statistik (spec 6.4), computed once."""
    per_beslut = {typ: [0, 0] for typ in BeslutTyp}  # BEVILJAD, DELVIS, AVSLAG
    per_lan: dict[str | None, list[int]] = defaultdict(lambda: [0, 0, 0])  # antal, beviljade, belopp_kr
    per_orsak: Counter[str] = Counter()
    for v in vyer:
        b = v.berakning
        per_beslut[b.beslut][0] += 1
        per_beslut[b.beslut][1] += b.belopp_kr
        lan = per_lan[v.gard.lan if v.gard else None]
        lan[0] += 1
        lan[1] += b.beslut is not BeslutTyp.AVSLAG  # beviljade = BEVILJAD + DELVIS
        lan[2] += b.belopp_kr
        per_orsak.update("R2:-%" if R2_AVDRAG.fullmatch(c) else c for c in b.koder)
    paid = [v.utbetalning for v in vyer if v.utbetalning is not None]
    return {
        "antal_ansokningar": len(vyer),
        "per_beslut": [{"beslut": typ, "antal": n, "belopp_kr": kr} for typ, (n, kr) in per_beslut.items()],
        "antal_utbetalningar": len(paid),
        "totalt_utbetalt_kr": sum(u.belopp_kr for u in paid),
        # By money descending, then county name (code point order), null last.
        "per_lan": [{"lan": lan, "antal": n, "beviljade": ok, "belopp_kr": kr}
                    for lan, (n, ok, kr) in sorted(per_lan.items(), key=lambda i: (-i[1][2], i[0] is None, i[0] or ""))],
        "per_orsak": [{"kod": kod, "antal": n} for kod, n in sorted(per_orsak.items(), key=lambda i: (-i[1], i[0]))],
    }


def build_store() -> Store:
    """The startup data: the database if DATABASE_URL is set, otherwise the CSVs in DATA_DIR."""
    if os.environ.get("DATABASE_URL"):
        with database.connect() as conn:
            dataset = database.read_dataset(conn)
    else:
        dataset = csv_files.read_dataset(Path(os.environ.get("DATA_DIR") or DEFAULT_DATA_DIR))
    return Store.berakna(dataset)


def get_store(request: Request) -> Store:
    """Route dependency. Tests override it, because TestClient without `with` skips the lifespan."""
    return request.app.state.store
