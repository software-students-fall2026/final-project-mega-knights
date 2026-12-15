import mongomock
from app import create_app
import app as app_module

def make_client():
    database = mongomock.MongoClient().chorecal
    app = create_app(database)
    return app.test_client(), database

def test_home_page_loads():
    app = create_app()
    client = app.test_client()
    response = client.get("/")
    assert response.status_code == 200
    assert b"Split chores" in response.data

def test_create_household_redirects_to_its_page():
    client, database = make_client()

    response = client.post("/households", data={"name": "Apartment 4B"})

    assert response.status_code == 302
    assert response.headers["Location"].startswith("/h/apartment-4b-")
    assert database.households.count_documents({}) == 1

def test_household_page_shows_name_and_code():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.get("/h/" + slug)

    assert response.status_code == 200
    assert b"Apartment 4B" in response.data
    assert slug.encode() in response.data

def test_household_page_not_found():
    client, database = make_client()
    response = client.get("/h/nope-1234")
    assert response.status_code == 404

def test_create_household_with_no_name_goes_home():
    client, database = make_client()

    response = client.post("/households", data={"name": "   "})

    assert response.status_code == 302
    assert response.headers["Location"] == "/"
    assert database.households.count_documents({}) == 0

def test_join_with_real_code_redirects():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.get("/join?code=" + slug)

    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug

def test_join_ignores_caps_and_spaces():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.get("/join", query_string={"code": "  " + slug.upper() + " "})

    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug

def test_join_with_wrong_code_shows_not_found():
    client, database = make_client()

    response = client.get("/join?code=nope-1234")

    assert response.status_code == 404
    assert b"No household found" in response.data

def test_add_roommate_saves_and_redirects():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]
    response = client.post("/h/" + slug + "/roommates", data={"name": "Adil", "free_days": ["mon", "thu"]})
    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug
    roommate = database.roommates.find_one()
    assert roommate["name"] == "Adil"
    assert roommate["free_days"] == ["mon", "thu"]

def test_add_chore_saves_and_redirects():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.post("/h/" + slug + "/chores", data={
        "name": "Take out trash",
        "times_per_week": "2",
        "start_date": "2026-12-14",
        "end_date": "2027-05-15",
    })

    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug
    chore = database.chores.find_one()
    assert chore["name"] == "Take out trash"
    assert chore["times_per_week"] == 2
    assert chore["start_date"] == "2026-12-14"
    assert chore["end_date"] == "2027-05-15"

def test_add_chore_household_not_found():
    client, database = make_client()

    response = client.post("/h/nope-1234/chores", data={
        "name": "Trash",
        "times_per_week": "1",
        "start_date": "2026-12-14",
        "end_date": "2027-05-15",
    })

    assert response.status_code == 404

def test_add_chore_rejects_blank_fields():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.post("/h/" + slug + "/chores", data={
        "name": " ",
        "times_per_week": "2",
        "start_date": "",
        "end_date": "2027-05-15",
    })

    assert response.status_code == 400
    assert b"valid dates" in response.data
    assert database.chores.count_documents({}) == 0

def test_add_chore_rejects_invalid_frequency():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    for frequency in ["0", "8", "not-a-number"]:
        response = client.post("/h/" + slug + "/chores", data={
            "name": "Trash",
            "times_per_week": frequency,
            "start_date": "2026-12-14",
            "end_date": "2027-05-15",
        })
        assert response.status_code == 400

    assert database.chores.count_documents({}) == 0

def test_add_chore_rejects_end_date_before_start_date():
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.post("/h/" + slug + "/chores", data={
        "name": "Trash",
        "times_per_week": "2",
        "start_date": "2027-05-15",
        "end_date": "2026-12-14",
    })

    assert response.status_code == 400
    assert database.chores.count_documents({}) == 0

def test_generate_schedule_calls_services_and_saves_result(monkeypatch):
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]
    client.post(
        "/h/" + slug + "/roommates",
        data={"name": "Adil", "free_days": ["mon"]},
    )
    client.post(
        "/h/" + slug + "/chores",
        data={
            "name": "Trash",
            "times_per_week": "1",
            "start_date": "2026-12-14",
            "end_date": "2027-01-31",
        },
    )

    calls = {}

    def fake_rotation(roommates, chores):
        calls["roommates"] = roommates
        calls["chores"] = chores
        return {
            "assignments": [{
                "person": "Adil",
                "chore": "Trash",
                "day": "mon",
                "start_date": "2026-12-14",
                "end_date": "2027-01-31",
            }],
            "unassigned": [{
                "chore": "Trash",
                "day": "thu",
                "start_date": "2026-12-14",
                "end_date": "2027-01-31",
            }],
        }

    def fake_calendar(assignments, edit_url):
        calls["assignments"] = assignments
        calls["edit_url"] = edit_url
        return {
            "Adil": [{
                "chore": "Trash",
                "day": "mon",
                "url": "https://calendar.example/link",
            }]
        }

    monkeypatch.setattr(app_module, "call_rotation", fake_rotation)
    monkeypatch.setattr(app_module, "call_calendar", fake_calendar)

    response = client.post("/h/" + slug + "/generate")

    assert response.status_code == 302
    assert response.headers["Location"] == "/h/" + slug + "/schedule"
    assert calls["roommates"] == [{"name": "Adil", "free_days": ["mon"]}]
    assert calls["chores"][0]["name"] == "Trash"
    assert calls["edit_url"].endswith("/h/" + slug)

    schedule = database.schedules.find_one()
    assert schedule["assignments"][0]["person"] == "Adil"
    assert schedule["unassigned"][0]["day"] == "thu"
    assert schedule["links"]["Adil"][0]["url"] == "https://calendar.example/link"

    result = client.get(response.headers["Location"])
    assert result.status_code == 200
    assert b"Adil" in result.data
    assert b"<strong>Trash</strong>" in result.data
    assert b"Every Monday" in result.data
    assert b"2026-12-14 to 2027-01-31" in result.data
    assert b'href="https://calendar.example/link"' in result.data
    assert b"Unassigned chores" in result.data
    assert b"Trash on Thu" in result.data

def test_generate_schedule_rejects_missing_household():
    client, _ = make_client()
    response = client.post("/h/nope-1234/generate")
    assert response.status_code == 404

def test_generate_schedule_requires_roommates(monkeypatch):
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]

    response = client.post("/h/" + slug + "/generate")

    assert response.status_code == 400
    assert b"Add at least one roommate" in response.data

def test_generate_schedule_requires_chores(monkeypatch):
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]
    client.post(
        "/h/" + slug + "/roommates",
        data={"name": "Adil", "free_days": ["mon"]},
    )

    response = client.post("/h/" + slug + "/generate")

    assert response.status_code == 400
    assert b"Add at least one chore" in response.data

def test_generate_schedule_handles_service_failure(monkeypatch):
    client, database = make_client()
    client.post("/households", data={"name": "Apartment 4B"})
    slug = database.households.find_one()["slug"]
    client.post(
        "/h/" + slug + "/roommates",
        data={"name": "Adil", "free_days": ["mon"]},
    )
    client.post(
        "/h/" + slug + "/chores",
        data={
            "name": "Trash",
            "times_per_week": "1",
            "start_date": "2026-12-14",
            "end_date": "2027-01-31",
        },
    )

    def fail_rotation(roommates, chores):
        raise app_module.ServiceError("rotation unavailable")

    monkeypatch.setattr(app_module, "call_rotation", fail_rotation)

    response = client.post("/h/" + slug + "/generate")

    assert response.status_code == 502
    assert b"rotation unavailable" in response.data
