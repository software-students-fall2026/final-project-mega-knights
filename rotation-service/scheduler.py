DAYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


def spread_slots(times_per_week):
    return [DAYS[i * 7 // times_per_week] for i in range(times_per_week)]
