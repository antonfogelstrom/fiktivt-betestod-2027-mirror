"""The engine: decides every application under R1-R9 (plan/spec/08-engine.md 3.2).

Pure: no I/O, no clock, no randomness, no global state. Bad application data becomes
AVSLAG; only a structurally broken Dataset raises (in its constructor). All amounts are
exact Decimals with one rounding, in step 6 (D-22). The global decimal context is not
changed: the rounding mode is given to quantize.

Steps (docs/rules.md, "Order of calculation"; D-13):
  1 DATA  2 R1  3 R7  4 R2 window  5 R3  6 amount (R5, R4, R8, R2, rounding)
  7 R6 + R9 per applicant  8 decision and reason codes  9 payout
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from app.engine.domain import (
    Ansokan, AvslagSteg, Berakning, Beslut, BeslutTyp, Dataset, Djur, Gard, Resultat, Utbetalning,
)
from app.engine.rules import (
    AVDRAG_PER_DAG, DE_FAKTOR, EKO_FAKTOR, FONSTER_FORSTA, GARDSNUMMER_RE, HA_PER_DE, MIN_DE, MINSTA_BELOPP,
    REGISTRERAD_SENAST, SEN_SISTA, TAK_PER_SOKANDE, UTBETALNINGSDAG, ar_eko, tier,
)
from app.engine.workdays import forseningsdagar

ETT = Decimal(1)


@dataclass
class _Spar:
    """The working trace of one application while it moves through the steps."""
    ansokan: Ansokan
    gard: Gard | None
    sokande_id: str | None = None
    avslag_steg: AvslagSteg | None = None
    avslag_koder: tuple[str, ...] = ()  # the codes of a step 1-5 rejection
    forseningsdagar: int | None = None
    de_totalt: Decimal | None = None
    areal: Decimal | None = None
    utan_r5: Decimal | None = None
    grund: Decimal | None = None
    eko: bool | None = None
    egen: int | None = None
    belopp_kr: int = 0
    r5: bool = False
    r6: bool = False
    djur: list[Djur] = field(default_factory=list)

    @property
    def aktiv(self) -> bool:
        return self.avslag_steg is None

    def avsla(self, steg: AvslagSteg, *koder: str) -> None:
        self.avslag_steg, self.avslag_koder = steg, koder

    @property
    def ordning(self) -> tuple:
        """(inkommen_datum, ansokan_id): the R7 winner is the max (D-09), the cap order the min first (D-08)."""
        return self.ansokan.inkommen_datum, self.ansokan.ansokan_id


def berakna_alla(dataset: Dataset) -> Resultat:
    """Decide every application in the data set. The output is sorted by ansokan_id (3.5)."""
    gardar = {g.gardsnummer: g for g in dataset.gardar}
    spar = {a.ansokan_id: _Spar(a, gardar.get(a.gardsnummer))
            for a in sorted(dataset.ansokningar, key=lambda a: a.ansokan_id)}
    for d in dataset.djur:
        spar[d.ansokan_id].djur.append(d)
    alla = list(spar.values())

    def aktiva() -> list[_Spar]:
        return [s for s in alla if s.aktiv]

    # Step 1: invalid data (D-14, D-17, D-19). Every DATA code, in field order.
    for s in alla:
        # data-model.md: the applicant of the farm with this gardsnummer, whatever the decision.
        s.sokande_id = s.gard.sokande_id if s.gard else None
        a = s.ansokan
        data = []
        if a.inkommen_datum is None:
            data.append("DATA:inkommen_datum")
        if a.betesmark_ha is None or a.betesmark_ha <= 0:
            data.append("DATA:betesmark_ha")
        if data:
            s.avsla(AvslagSteg.DATA, *data)

    # Step 2: R1. A valid farm number (D-01) of a farm registered before 2027 (D-02).
    for s in aktiva():
        if not (GARDSNUMMER_RE.fullmatch(s.ansokan.gardsnummer) and s.gard is not None
                and s.gard.registrerad_datum <= REGISTRERAD_SENAST):
            s.avsla(AvslagSteg.R1, "R1")

    # Step 3: R7. Only applications that passed DATA and R1 compete; the latest counts,
    # even if R2 or R3 rejects it later (D-09, D-18).
    per_gard: dict[str, list[_Spar]] = defaultdict(list)
    for s in aktiva():
        per_gard[s.ansokan.gardsnummer].append(s)
    for grupp in per_gard.values():
        vinnare = max(grupp, key=lambda s: s.ordning)
        for s in grupp:
            if s is not vinnare:
                s.avsla(AvslagSteg.R7, "R7")

    # Step 4: R2 window (D-04, D-03). Late working days for the ones inside it.
    for s in aktiva():
        inkommen = s.ansokan.inkommen_datum
        if inkommen < FONSTER_FORSTA or inkommen > SEN_SISTA:
            s.avsla(AvslagSteg.R2, "R2")
        else:
            s.forseningsdagar = forseningsdagar(inkommen)

    # Step 5: R3. Rows of one kind are added together (D-19); no rows = 0 DE (D-14).
    for s in aktiva():
        s.de_totalt = sum((DE_FAKTOR[d.djurslag] * d.antal for d in s.djur), Decimal(0))
        if s.de_totalt < MIN_DE:
            s.avsla(AvslagSteg.R3, "R3")

    # Step 6: the application's own amount.
    for s in aktiva():
        ha = s.ansokan.betesmark_ha
        s.areal = min(ha, HA_PER_DE * s.de_totalt)  # R5, D-07, D-22: not rounded
        s.utan_r5 = tier(ha)  # R4 if R5 did not exist
        s.grund = tier(s.areal)  # R4, D-06
        s.r5 = s.grund < s.utan_r5  # D-23: R5 counts only when it lowers the amount
        s.eko = ar_eko(s.gard)  # R8, D-10
        belopp = s.grund * (EKO_FAKTOR if s.eko else ETT) * (ETT - AVDRAG_PER_DAG * s.forseningsdagar)  # R8, R2
        s.egen = int(belopp.quantize(ETT, rounding=ROUND_HALF_UP))  # D-22: the only rounding, halves up

    # Step 7: R6 + R9, per applicant in the D-08 order. Under 500 kr uses no room (D-20).
    per_sokande: dict[str, list[_Spar]] = defaultdict(list)
    for s in aktiva():
        per_sokande[s.sokande_id].append(s)
    for grupp in per_sokande.values():
        rum = TAK_PER_SOKANDE
        for s in sorted(grupp, key=lambda s: s.ordning):
            tilldelat = min(s.egen, rum)
            s.r6 = tilldelat < s.egen
            if tilldelat < MINSTA_BELOPP:  # R9, D-11
                s.avslag_steg = AvslagSteg.R9
            else:
                s.belopp_kr = tilldelat
                rum -= tilldelat

    # Steps 8 and 9: decision, reason codes (D-15, D-16, D-21) and payout (D-12).
    berakningar = tuple(_berakning(s) for s in alla)
    return Resultat(
        berakningar=berakningar,
        beslut=tuple(Beslut(b.ansokan_id, b.beslut, b.belopp_kr, b.orsak) for b in berakningar),
        utbetalningar=tuple(u for b in berakningar if (u := utbetalning(b)) is not None),
    )


def utbetalning(b: Berakning) -> Utbetalning | None:
    """Step 9: the payout of a decision, if it has one (R9, D-11, D-12)."""
    return Utbetalning(b.ansokan_id, UTBETALNINGSDAG, b.belopp_kr) if b.belopp_kr >= MINSTA_BELOPP else None


def _berakning(s: _Spar) -> Berakning:
    if s.avslag_steg is not None and s.avslag_steg is not AvslagSteg.R9:
        koder = s.avslag_koder  # D-21: a step 1 rejection gives only its own code(s)
    else:
        koder = tuple(kod for kod, raknas in [
            ("R5", s.r5),
            (f"R2:-{s.forseningsdagar}%", s.forseningsdagar > 0),
            ("R6", s.r6),
            ("R9", s.avslag_steg is AvslagSteg.R9),
        ] if raknas)
    if s.avslag_steg is not None:
        beslut = BeslutTyp.AVSLAG
    else:
        beslut = BeslutTyp.DELVIS if koder else BeslutTyp.BEVILJAD  # D-15
    return Berakning(
        ansokan_id=s.ansokan.ansokan_id,
        beslut=beslut,
        belopp_kr=s.belopp_kr,
        koder=koder,
        orsak=";".join(koder),
        avslag_steg=s.avslag_steg,
        sokande_id=s.sokande_id,
        forseningsdagar=s.forseningsdagar,
        de_totalt=s.de_totalt,
        stodberattigad_areal_ha=s.areal,
        belopp_utan_r5=s.utan_r5,
        grundbelopp=s.grund,
        eko=s.eko,
        belopp_fore_tak_kr=s.egen,
    )


def berakna_stod(ansokan: Ansokan, gard: Gard | None, djur: Iterable[Djur]) -> Berakning:
    """Decide one application on its own: berakna_alla on a one-application data set (3.1).

    The farm counts only if its number is the application's. R7 never fires, and the
    R6 cap applies to this application alone.
    """
    gardar = (gard,) if gard is not None and gard.gardsnummer == ansokan.gardsnummer else ()
    return berakna_alla(Dataset((), gardar, (ansokan,), tuple(djur))).berakningar[0]
