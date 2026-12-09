"""Request and response models of the API (plan/spec/09-api.md 6.4, 6.5). Everything is fictional.

The contract is fiktivt-betestod-2027-openapi/openapi.yaml (spec first).

The boundary is strict about structure (D-19): an unknown djurslag, an antal that is not
an integer >= 0, or a date that is not a real YYYY-MM-DD string gives 422. Pydantic's lax
defaults would accept antal true or "3", and read a number as a Unix timestamp.
Business-invalid values (a missing date, an area that is missing, negative or 0, no farm)
are accepted here and decided by the engine (D-14, D-17, R1).
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal
from typing import TYPE_CHECKING, Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, Field

from app.engine import LAN, Ansokan, AvslagSteg, Berakning, BeslutTyp, Djur, Djurslag, Gard, Utbetalning

if TYPE_CHECKING:
    from app.store import AnsokanVy

Lan = Literal[LAN]  # the 21 counties
ISO_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _iso_date_text(value: Any) -> Any:
    if not isinstance(value, (str, date)) or (isinstance(value, str) and not ISO_DATE.fullmatch(value)):
        raise ValueError("expected a date as YYYY-MM-DD")
    return value


IsoDate = Annotated[date, BeforeValidator(_iso_date_text)]


# --- POST /berakna --------------------------------------------------------------------------


class AnsokanIn(BaseModel):
    ansokan_id: str = Field("A-0000", max_length=20)
    gardsnummer: str = Field(max_length=50)  # may be malformed: R1 (D-01)
    inkommen_datum: IsoDate | None  # null: DATA:inkommen_datum (D-14)
    betesmark_ha: Annotated[float, Field(ge=-1e6, le=1e6, allow_inf_nan=False, strict=True)] | None


class GardIn(BaseModel):
    registrerad_datum: IsoDate
    eko_fran: IsoDate | None
    eko_till: IsoDate | None


class DjurRad(BaseModel):
    djurslag: Djurslag
    antal: Annotated[int, Field(ge=0, strict=True)]  # D-19: no bool, string or float


class BerakningRequest(BaseModel):
    ansokan: AnsokanIn
    gard: GardIn | None  # null: the farm is not registered (R1)
    djur: list[DjurRad] = Field(max_length=10)

    def till_motorn(self) -> tuple[Ansokan, Gard | None, list[Djur]]:
        """The engine's records. The area goes through its shortest text, never float arithmetic (6.5)."""
        a = self.ansokan
        ha = None if a.betesmark_ha is None else Decimal(str(a.betesmark_ha))
        ansokan = Ansokan(a.ansokan_id, a.gardsnummer, a.inkommen_datum, ha)
        gard = None if self.gard is None else Gard(
            a.gardsnummer, "S-0000", "", self.gard.registrerad_datum, self.gard.eko_fran, self.gard.eko_till)
        return ansokan, gard, [Djur(a.ansokan_id, d.djurslag, d.antal) for d in self.djur]


# --- Responses -------------------------------------------------------------------------------


def _float(d: Decimal | None) -> float | None:
    return None if d is None else float(d)  # display only, never read back into the calculation (6.5)


class Trace(BaseModel):
    avslag_steg: AvslagSteg | None
    forseningsdagar: int | None
    de_totalt: float | None
    stodberattigad_areal_ha: float | None
    belopp_utan_r5: float | None
    grundbelopp: float | None
    eko: bool | None
    belopp_fore_tak_kr: int | None

    @classmethod
    def fran(cls, b: Berakning) -> Trace:
        return cls(avslag_steg=b.avslag_steg, forseningsdagar=b.forseningsdagar, de_totalt=_float(b.de_totalt),
                   stodberattigad_areal_ha=_float(b.stodberattigad_areal_ha),
                   belopp_utan_r5=_float(b.belopp_utan_r5), grundbelopp=_float(b.grundbelopp), eko=b.eko,
                   belopp_fore_tak_kr=b.belopp_fore_tak_kr)


class UtbetalningOut(BaseModel):
    utbetald_datum: date
    belopp_kr: int

    @classmethod
    def fran(cls, u: Utbetalning | None) -> UtbetalningOut | None:
        return None if u is None else cls(utbetald_datum=u.utbetald_datum, belopp_kr=u.belopp_kr)


class BerakningResponse(BaseModel):
    ansokan_id: str
    beslut: BeslutTyp
    belopp_kr: int
    orsak: str
    koder: list[str]
    utbetalning: UtbetalningOut | None
    berakning: Trace

    @classmethod
    def fran(cls, b: Berakning, u: Utbetalning | None) -> BerakningResponse:
        return cls(ansokan_id=b.ansokan_id, beslut=b.beslut, belopp_kr=b.belopp_kr, orsak=b.orsak,
                   koder=list(b.koder), utbetalning=UtbetalningOut.fran(u), berakning=Trace.fran(b))


class BeslutRad(BaseModel):
    ansokan_id: str
    gardsnummer: str
    sokande_id: str | None
    namn: str | None
    lan: Lan | None  # the farm's county
    beslut: BeslutTyp
    belopp_kr: int
    orsak: str

    @classmethod
    def fran(cls, v: AnsokanVy) -> BeslutRad:
        return cls(ansokan_id=v.ansokan.ansokan_id, gardsnummer=v.ansokan.gardsnummer,
                   sokande_id=v.sokande.sokande_id if v.sokande else None,
                   namn=v.sokande.namn if v.sokande else None, lan=v.gard.lan if v.gard else None,
                   beslut=v.berakning.beslut, belopp_kr=v.berakning.belopp_kr, orsak=v.berakning.orsak)


class BeslutLista(BaseModel):
    total: int
    limit: int
    offset: int
    items: list[BeslutRad]


class AnsokanOut(BaseModel):
    ansokan_id: str
    gardsnummer: str
    inkommen_datum: date | None
    betesmark_ha: float | None


class GardOut(BaseModel):
    gardsnummer: str
    sokande_id: str
    lan: Lan
    registrerad_datum: date
    eko_fran: date | None
    eko_till: date | None


class SokandeOut(BaseModel):
    sokande_id: str
    namn: str
    lan: Lan


class BeslutOut(BaseModel):
    beslut: BeslutTyp
    belopp_kr: int
    orsak: str
    koder: list[str]


class AnsokanDetalj(BaseModel):
    ansokan: AnsokanOut
    gard: GardOut | None
    sokande: SokandeOut | None
    djur: list[DjurRad]
    beslut: BeslutOut
    utbetalning: UtbetalningOut | None
    berakning: Trace

    @classmethod
    def fran(cls, v: AnsokanVy) -> AnsokanDetalj:
        a, g, s, b = v.ansokan, v.gard, v.sokande, v.berakning
        return cls(
            ansokan=AnsokanOut(ansokan_id=a.ansokan_id, gardsnummer=a.gardsnummer, inkommen_datum=a.inkommen_datum,
                               betesmark_ha=_float(a.betesmark_ha)),
            gard=None if g is None else GardOut(gardsnummer=g.gardsnummer, sokande_id=g.sokande_id, lan=g.lan,
                                                registrerad_datum=g.registrerad_datum, eko_fran=g.eko_fran,
                                                eko_till=g.eko_till),
            sokande=None if s is None else SokandeOut(sokande_id=s.sokande_id, namn=s.namn, lan=s.lan),
            djur=[DjurRad(djurslag=d.djurslag, antal=d.antal) for d in v.djur],
            beslut=BeslutOut(beslut=b.beslut, belopp_kr=b.belopp_kr, orsak=b.orsak, koder=list(b.koder)),
            utbetalning=UtbetalningOut.fran(v.utbetalning),
            berakning=Trace.fran(b),
        )


class BeslutSumma(BaseModel):
    beslut: BeslutTyp
    antal: int
    belopp_kr: int


class LanSumma(BaseModel):
    lan: Lan | None
    antal: int
    beviljade: int  # BEVILJAD + DELVIS
    belopp_kr: int


class OrsakSumma(BaseModel):
    kod: str  # R2:-N% grouped as R2:-%
    antal: int


class Statistik(BaseModel):
    antal_ansokningar: int
    per_beslut: list[BeslutSumma]
    antal_utbetalningar: int
    totalt_utbetalt_kr: int
    per_lan: list[LanSumma]
    per_orsak: list[OrsakSumma]


class ErrorDetail(BaseModel):
    detail: str
