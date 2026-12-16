from app import create_app


def test_end_before_start():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [{
            "person": "Alice",
            "chore": "Laundry",
            "day": "mon",
            "start_date": "2027-01-31",
            "end_date": "2026-12-14",
        }],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "End date cannot be before start date"
    )


def test_empty_assignments():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 200
    assert response.get_json() == {"links": {}}


def test_invalid_end_date():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": [{
            "person": "Alice",
            "chore": "Laundry",
            "day": "mon",
            "start_date": "2026-12-14",
            "end_date": "2027-02-30",
        }],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400
    assert response.get_json()["error"] == "Invalid date format"

def test_non_object_assignment():
    client = create_app().test_client()

    response = client.post("/links", json={
        "assignments": ["invalid"],
        "edit_url": "https://example.com/h/abc123",
    })

    assert response.status_code == 400
    assert response.get_json()["error"] == (
        "Assignment must be an object"
    )