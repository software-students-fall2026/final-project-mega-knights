"""Scheduling helpers for the rotation service."""

DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def spread_slots(times_per_week):
    """Return the days a chore should happen, spaced as evenly as possible.

    Day i goes at index floor(i * 7 / n), so the gaps differ by at most one day.
    Examples: 1 -> mon, 2 -> mon, thu, 3 -> mon, wed, fri, 7 -> every day.
    """
    if isinstance(times_per_week, bool) or not isinstance(times_per_week, int):
        raise TypeError("times_per_week must be an integer")
    if not 1 <= times_per_week <= 7:
        raise ValueError("times_per_week must be between 1 and 7")

    return [DAYS[i * 7 // times_per_week] for i in range(times_per_week)]


def assign(roommates, chores):
    """Assign chores using preferred weekdays and roommate availability.

    If nobody is available on a preferred day, try the next available
    weekday. Each chore can only be assigned once per weekday.
    """
    counts = {r["name"]: 0 for r in roommates}
    assignments = []
    unassigned = []

    for chore in chores:
        used = set()

        for day in spread_slots(chore["times_per_week"]):
            slot = {
                "chore": chore["name"],
                "day": day,
                "start_date": chore["start_date"],
                "end_date": chore["end_date"],
            }

            start = DAYS.index(day)
            free = []

            for i in range(7):
                candidate = DAYS[(start + i) % 7]

                if candidate in used:
                    continue

                free = [
                    r["name"] for r in roommates
                    if candidate in r["free_days"]
                ]

                if free:
                    slot["day"] = candidate
                    break

            if not free:
                unassigned.append(slot)
                continue

            used.add(slot["day"])

            person = min(free, key=lambda name: (counts[name], name))
            counts[person] += 1
            assignments.append({**slot, "person": person})

    return {"assignments": assignments, "unassigned": unassigned}
