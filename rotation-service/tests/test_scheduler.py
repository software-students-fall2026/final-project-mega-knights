import pytest

from scheduler import DAYS, spread_slots


@pytest.mark.parametrize(
    "times, expected",
    [
        (1, ["mon"]),
        (2, ["mon", "thu"]),
        (3, ["mon", "wed", "fri"]),
        (4, ["mon", "tue", "thu", "sat"]),
        (5, ["mon", "tue", "wed", "fri", "sat"]),
        (6, ["mon", "tue", "wed", "thu", "fri", "sat"]),
        (7, DAYS),
    ],
)
def test_spread_slots_known_values(times, expected):
    assert spread_slots(times) == expected


@pytest.mark.parametrize("times", range(1, 8))
def test_spread_slots_returns_unique_days_in_order(times):
    days = spread_slots(times)
    assert len(days) == times
    assert len(set(days)) == times
    assert days == sorted(days, key=DAYS.index)
