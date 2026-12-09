"""Domain records for the engine (plan/spec/08-engine.md 2). Everything is fictional.

Field names are the Swedish names from docs/data-model.md. Records check their own
values; Dataset checks the structure (2.3). Bad application data (a missing date, a
malformed farm number, ...) is not an error here: the engine rejects it (D-14).
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from enum import StrEnum


class Djurslag(StrEnum):  # R3, D-05
    NOT_OVER_6M = "NOT_OVER_6M"
    NOT_UNDER_6M = "NOT_UNDER_6M"
    FAR_GET = "FAR_GET"


class BeslutTyp(StrEnum):  # D-15
    BEVILJAD = "BEVILJAD"
    DELVIS = "DELVIS"
    AVSLAG = "AVSLAG"


class AvslagSteg(StrEnum):
    """The check that rejected an application (data-model.md, berakning.avslag_steg)."""
    DATA = "DATA"
    R1 = "R1"
    R7 = "R7"
    R2 = "R2"
    R3 = "R3"
    R9 = "R9"


# The 21 counties, exactly as in docs/data-model.md and in its order.
LAN = (
    "Stockholm", "Uppsala", "Södermanland", "Östergötland", "Jönköping", "Kronoberg", "Kalmar",
    "Gotland", "Blekinge", "Skåne", "Halland", "Västra Götaland", "Värmland", "Örebro",
    "Västmanland", "Dalarna", "Gävleborg", "Västernorrland", "Jämtland", "Västerbotten", "Norrbotten",
)


# --- Input ------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Sokande:
    sokande_id: str
    namn: str
    lan: str


@dataclass(frozen=True, slots=True)
class Gard:
    gardsnummer: str
    sokande_id: str
    lan: str
    registrerad_datum: date
    eko_fran: date | None
    eko_till: date | None

    def __post_init__(self) -> None:
        if not self.sokande_id:
            raise ValueError(f"gard {self.gardsnummer}: sokande_id is empty")


@dataclass(frozen=True, slots=True)
class Ansokan:
    ansokan_id: str
    gardsnummer: str
    inkommen_datum: date | None  # None = invalid data (D-14)
    betesmark_ha: Decimal | None  # None, negative or 0 = invalid data (D-14, D-17)

    def __post_init__(self) -> None:
        ha = self.betesmark_ha
        if ha is not None and not (isinstance(ha, Decimal) and ha.is_finite()):
            raise ValueError(f"ansokan {self.ansokan_id}: betesmark_ha must be a finite Decimal (D-22), not {ha!r}")


@dataclass(frozen=True, slots=True)
class Djur:
    ansokan_id: str
    djurslag: Djurslag
    antal: int

    def __post_init__(self) -> None:
        # D-19: an unknown djurslag or a negative or non-integer antal never reaches the calculation.
        if not isinstance(self.djurslag, Djurslag):
            object.__setattr__(self, "djurslag", Djurslag(self.djurslag))  # ValueError if unknown
        if not isinstance(self.antal, int) or isinstance(self.antal, bool) or self.antal < 0:
            raise ValueError(f"djur {self.ansokan_id}: antal must be an integer >= 0 (D-19), not {self.antal!r}")


@dataclass(frozen=True, slots=True)
class Dataset:
    """All input for one run. Raises ValueError for structural problems only (spec 2.3)."""
    sokande: tuple[Sokande, ...]
    gardar: tuple[Gard, ...]
    ansokningar: tuple[Ansokan, ...]
    djur: tuple[Djur, ...]

    def __post_init__(self) -> None:
        if dup := _duplicates(a.ansokan_id for a in self.ansokningar):
            raise ValueError(f"duplicate ansokan_id: {', '.join(dup)}")
        if dup := _duplicates(g.gardsnummer for g in self.gardar):
            raise ValueError(f"duplicate gardsnummer: {', '.join(dup)}")
        ids = {a.ansokan_id for a in self.ansokningar}
        if orphans := sorted({d.ansokan_id for d in self.djur} - ids):
            raise ValueError(f"djur for unknown ansokan_id: {', '.join(orphans)}")


def _duplicates(values) -> list[str]:
    seen, dup = set(), set()
    for v in values:
        (dup if v in seen else seen).add(v)
    return sorted(dup)


# --- Output -----------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class Berakning:
    """The full trace of one application (spec 2.4).

    The fields from sokande_id on are the berakning table (data-model.md); a field is
    None when the application was rejected before the step that sets it. beslut,
    belopp_kr, koder and orsak are the decision, which is stored in the beslut table.
    """
    ansokan_id: str
    beslut: BeslutTyp
    belopp_kr: int
    koder: tuple[str, ...]  # reason codes in order (D-21); empty for a full BEVILJAD
    orsak: str  # ";".join(koder) (D-16)
    avslag_steg: AvslagSteg | None
    sokande_id: str | None
    forseningsdagar: int | None
    de_totalt: Decimal | None
    stodberattigad_areal_ha: Decimal | None
    belopp_utan_r5: Decimal | None
    grundbelopp: Decimal | None
    eko: bool | None
    belopp_fore_tak_kr: int | None


@dataclass(frozen=True, slots=True)
class Beslut:
    ansokan_id: str
    beslut: BeslutTyp
    belopp_kr: int
    orsak: str


@dataclass(frozen=True, slots=True)
class Utbetalning:
    ansokan_id: str
    utbetald_datum: date
    belopp_kr: int


@dataclass(frozen=True, slots=True)
class Resultat:
    """The engine's output. Each tuple is sorted by ansokan_id."""
    berakningar: tuple[Berakning, ...]
    beslut: tuple[Beslut, ...]
    utbetalningar: tuple[Utbetalning, ...]
