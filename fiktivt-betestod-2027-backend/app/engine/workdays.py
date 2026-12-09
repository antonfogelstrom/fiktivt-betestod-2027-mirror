"""Late working days for R2 (D-03). Everything is fictional; the holidays are the real 2027 ones."""

from __future__ import annotations

from datetime import date, timedelta

from app.engine.rules import FONSTER_SISTA, SEN_FORSTA, SEN_SISTA

# All Swedish public holidays in 2027: the source of truth for D-03.
HELGDAGAR_2027 = frozenset({
    date(2027, 1, 1),    # Fri, Nyårsdagen
    date(2027, 1, 6),    # Wed, Trettondedag jul
    date(2027, 3, 26),   # Fri, Långfredagen
    date(2027, 3, 28),   # Sun, Påskdagen
    date(2027, 3, 29),   # Mon, Annandag påsk
    date(2027, 5, 1),    # Sat, Första maj
    date(2027, 5, 6),    # Thu, Kristi himmelsfärdsdag (the only weekday holiday in 16 April-10 May)
    date(2027, 5, 16),   # Sun, Pingstdagen
    date(2027, 6, 6),    # Sun, Sveriges nationaldag
    date(2027, 6, 26),   # Sat, Midsommardagen
    date(2027, 11, 6),   # Sat, Alla helgons dag
    date(2027, 12, 25),  # Sat, Juldagen
    date(2027, 12, 26),  # Sun, Annandag jul
})


def forseningsdagar(inkommen: date) -> int:
    """D-03: Mon-Fri without public holidays, from 16 April up to and including inkommen.

    0 inside the window (up to 15 April). Only defined up to 10 May: later applications
    are rejected under R2 before this is asked.
    """
    if inkommen > SEN_SISTA:
        raise ValueError(f"{inkommen} is after {SEN_SISTA}: rejected under R2, no late days (D-03)")
    if inkommen <= FONSTER_SISTA:
        return 0
    days = (inkommen - SEN_FORSTA).days + 1
    return sum(1 for i in range(days)
               if (d := SEN_FORSTA + timedelta(days=i)).weekday() < 5 and d not in HELGDAGAR_2027)
