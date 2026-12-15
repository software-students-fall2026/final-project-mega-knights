import pytest

from app import create_app

DATES = {"start_date": "2026-12-14", "end_date": "2027-05-15"}
EVERY_DAY = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]


@pytest.fixture
def client():
    app = create_app()
    app.config["TESTING"] = True
    return app.test_client()


def post(client, roommates, chores):
    return client.post("/assign", json={"roommates": roommates, "chores": chores})


def chore(name, times):
    return {"name": name, "times_per_week": times, **DATES}


def test_no_roommates_returns_every_slot_unassigned(client):
    response = post(client, [], [chore("trash", 2), chore("dishes", 1)])
    assert response.status_code == 200
    data = response.get_json()
    assert data["assignments"] == []
    assert [(s["chore"], s["day"]) for s in data["unassigned"]] == [
        ("trash", "mon"),
        ("trash", "thu"),
        ("dishes", "mon"),
    ]


def test_no_chores_returns_empty_schedule(client):
    roommates = [{"name": "adil", "free_days": EVERY_DAY}]
    response = post(client, roommates, [])
    assert response.status_code == 200
    assert response.get_json() == {"assignments": [], "unassigned": []}


def test_no_roommates_and_no_chores(client):
    response = post(client, [], [])
    assert response.status_code == 200
    assert response.get_json() == {"assignments": [], "unassigned": []}


@pytest.mark.parametrize("times", [0, -1, 8, 14])
def test_times_per_week_out_of_range_is_rejected(client, times):
    roommates = [{"name": "adil", "free_days": EVERY_DAY}]
    response = post(client, roommates, [chore("trash", times)])
    assert response.status_code == 400
    assert "times_per_week" in response.get_json()["error"]


def test_bad_chore_names_its_position(client):
    roommates = [{"name": "adil", "free_days": EVERY_DAY}]
    response = post(client, roommates, [chore("trash", 2), chore("dishes", 8)])
    assert response.status_code == 400
    assert response.get_json()["error"].startswith("chores[1]")


@pytest.mark.parametrize("times", [1, 7])
def test_times_per_week_bounds_are_accepted(client, times):
    roommates = [{"name": "adil", "free_days": EVERY_DAY}]
    response = post(client, roommates, [chore("trash", times)])
    assert response.status_code == 200
    assert len(response.get_json()["assignments"]) == times


def test_nobody_free_any_day_leaves_everything_unassigned(client):
    roommates = [
        {"name": "adil", "free_days": []},
        {"name": "pope", "free_days": []},
    ]
    response = post(client, roommates, [chore("trash", 3)])
    assert response.status_code == 200
    data = response.get_json()
    assert data["assignments"] == []
    assert [s["day"] for s in data["unassigned"]] == ["mon", "wed", "fri"]


def test_only_days_with_someone_free_get_assigned(client):
    roommates = [{"name": "adil", "free_days": ["mon", "tue", "wed"]}]
    response = post(client, roommates, [chore("dishes", 7)])
    data = response.get_json()
    assert [a["day"] for a in data["assignments"]] == ["mon", "tue", "wed"]
    assert [s["day"] for s in data["unassigned"]] == ["thu", "fri", "sat", "sun"]


def test_roommate_with_no_free_days_gets_nothing(client):
    roommates = [
        {"name": "adil", "free_days": []},
        {"name": "pope", "free_days": EVERY_DAY},
    ]
    response = post(client, roommates, [chore("trash", 2), chore("dishes", 2)])
    data = response.get_json()
    assert {a["person"] for a in data["assignments"]} == {"pope"}
    assert data["unassigned"] == []


def test_unassigned_slots_keep_chore_dates(client):
    response = post(client, [], [chore("trash", 1)])
    assert response.get_json()["unassigned"] == [{"chore": "trash", "day": "mon", **DATES}]
