"""Constants of the rules (plan/spec/08-engine.md 2.5), and the R4 tiers and the R8 test.

Money and factors are Decimal, built from strings (D-22). Every constant cites its rule.
"""

from __future__ import annotations

import re
from datetime import date
from decimal import Decimal

from app.engine.domain import Djurslag, Gard

GARDSNUMMER_RE = re.compile(r"FG-[0-9]{5}")  # R1, D-01; use fullmatch. [0-9], not \d (non-ASCII digits)
REGISTRERAD_SENAST = date(2026, 12, 31)  # R1, D-02: registered before 1 January 2027

FONSTER_FORSTA = date(2027, 3, 1)  # R2, D-04: the window opens
FONSTER_SISTA = date(2027, 4, 15)  # R2: the last day without a reduction
SEN_FORSTA = date(2027, 4, 16)  # D-03: the first late day
SEN_SISTA = date(2027, 5, 10)  # R2, D-03: the last accepted day
AVDRAG_PER_DAG = Decimal("0.01")  # R2: 1% per late working day

DE_FAKTOR = {  # R3, D-05: livestock units per animal
    Djurslag.NOT_OVER_6M: Decimal("1"),
    Djurslag.NOT_UNDER_6M: Decimal("0.4"),
    Djurslag.FAR_GET: Decimal("0.15"),
}
MIN_DE = Decimal("5")  # R3
HA_PER_DE = Decimal("5")  # R5, D-22: 1 / 0.2 DE/ha

NIVA_1_HA, NIVA_1_KR = Decimal("50"), Decimal("1200")  # R4, D-06: 0-50 ha
NIVA_2_HA, NIVA_2_KR = Decimal("100"), Decimal("600")  # R4, D-06: >50-100 ha; nothing above

EKO_FAKTOR = Decimal("1.15")  # R8: +15%
EKO_FRAN_SENAST = date(2027, 3, 1)  # D-10: organic from the start of the period
EKO_TILL_TIDIGAST = date(2027, 4, 15)  # D-10: and to its end

TAK_PER_SOKANDE = 80000  # R6: kr per applicant
MINSTA_BELOPP = 500  # R9, D-11: smaller amounts are not paid
UTBETALNINGSDAG = date(2027, 12, 20)  # R9, D-12


def tier(ha: Decimal) -> Decimal:
    """R4 base amount for an area: 1,200 kr/ha up to 50 ha, 600 kr/ha for 50-100 ha, 0 above (D-06)."""
    zero = Decimal(0)
    return (NIVA_1_KR * min(ha, NIVA_1_HA)
            + NIVA_2_KR * min(max(ha - NIVA_1_HA, zero), NIVA_2_HA - NIVA_1_HA))


def ar_eko(gard: Gard) -> bool:
    """R8: organic for the whole application period (D-10)."""
    return (gard.eko_fran is not None and gard.eko_fran <= EKO_FRAN_SENAST
            and (gard.eko_till is None or gard.eko_till >= EKO_TILL_TIDIGAST))
