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
