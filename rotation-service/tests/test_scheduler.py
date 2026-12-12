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
