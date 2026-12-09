"""D-03: late working days, counted Mon-Fri from 16 April, without Swedish public holidays."""

from datetime import date

import pytest

from app.engine.workdays import HELGDAGAR_2027, forseningsdagar


@pytest.mark.parametrize(("inkommen", "dagar"), [
    (date(2027, 3, 1), 0),    # first day of the window (D-04)
    (date(2027, 4, 15), 0),   # last day of the window
    (date(2027, 4, 16), 1),   # D-03: 16 April = 1 day
    (date(2027, 4, 18), 1),   # Sunday: the weekend does not count
    (date(2027, 4, 19), 2),   # Monday
    (date(2027, 4, 20), 3),
    (date(2027, 4, 29), 10),  # TC-RND-01
    (date(2027, 5, 5), 14),
    (date(2027, 5, 6), 14),   # D-03: Ascension Day does not count
    (date(2027, 5, 7), 15),
    (date(2027, 5, 10), 16),  # D-03: the last accepted day, 16% (the maximum)
])
def test_d03_late_working_days(inkommen, dagar):
    assert forseningsdagar(inkommen) == dagar


def test_d03_undefined_after_10_may():
    with pytest.raises(ValueError):
        forseningsdagar(date(2027, 5, 11))


def test_holidays_2027():
    assert len(HELGDAGAR_2027) == 13
    assert {date(2027, 3, 26), date(2027, 3, 29), date(2027, 5, 1), date(2027, 5, 6)} <= HELGDAGAR_2027
    # 6 May is the only weekday holiday between 16 April and 10 May (D-03).
    late_window = [d for d in HELGDAGAR_2027 if date(2027, 4, 16) <= d <= date(2027, 5, 10) and d.weekday() < 5]
    assert late_window == [date(2027, 5, 6)]
