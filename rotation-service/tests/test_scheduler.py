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


@pytest.mark.parametrize("times", range(2, 8))
def test_spread_slots_gaps_differ_by_at_most_one(times):
    idx = [DAYS.index(d) for d in spread_slots(times)]
    # include the wraparound gap from the last day back to next week's first
    gaps = [b - a for a, b in zip(idx, idx[1:])] + [idx[0] + 7 - idx[-1]]
    assert max(gaps) - min(gaps) <= 1


@pytest.mark.parametrize("times", [0, -1, 8, 100])
def test_spread_slots_rejects_out_of_range(times):
    with pytest.raises(ValueError):
        spread_slots(times)


@pytest.mark.parametrize("times", ["2", 2.0, None, True])
def test_spread_slots_rejects_non_integers(times):
    with pytest.raises(TypeError):
        spread_slots(times)
