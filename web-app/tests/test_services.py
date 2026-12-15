import requests

import services


class FakeResponse:
    def __init__(self, status_code=200, data=None, json_error=None):
        self.status_code = status_code
        self._data = data
        self._json_error = json_error

    def json(self):
        if self._json_error is not None:
            raise self._json_error
        return self._data


def test_call_rotation_uses_configured_url_and_payload(monkeypatch):
    monkeypatch.setenv("ROTATION_URL", "http://rotation:5001/")
    calls = {}
    schedule = {
        "assignments": [{"person": "Adil", "chore": "Trash", "day": "mon"}],
        "unassigned": [],
    }

    def fake_post(url, json, timeout):
        calls["url"] = url
        calls["json"] = json
        calls["timeout"] = timeout
        return FakeResponse(data=schedule)

    monkeypatch.setattr(requests, "post", fake_post)
    roommates = [{"name": "Adil", "free_days": ["mon"]}]
    chores = [{
        "name": "Trash",
        "times_per_week": 1,
        "start_date": "2026-12-14",
        "end_date": "2027-01-31",
    }]

    assert services.call_rotation(roommates, chores) == schedule
    assert calls["url"] == "http://rotation:5001/assign"
    assert calls["json"] == {"roommates": roommates, "chores": chores}
    assert calls["timeout"] == 5


def test_call_calendar_uses_configured_url_and_passes_edit_url(monkeypatch):
    monkeypatch.setenv("CALENDAR_URL", "http://calendar:5002/")
    calls = {}
    assignments = [{"person": "Adil", "chore": "Trash", "day": "mon"}]

    def fake_post(url, json, timeout):
        calls["url"] = url
        calls["json"] = json
        return FakeResponse(data={
            "links": {
                "Adil": [{"chore": "Trash", "url": "https://example.com"}]
            }
        })

    monkeypatch.setattr(requests, "post", fake_post)
    result = services.call_calendar(
        assignments,
        "https://chorecal.example/h/apartment",
    )

    assert calls["url"] == "http://calendar:5002/links"
    assert calls["json"] == {
        "assignments": assignments,
        "edit_url": "https://chorecal.example/h/apartment",
    }
    assert result["Adil"][0]["chore"] == "Trash"


def test_calls_use_localhost_defaults(monkeypatch):
    monkeypatch.delenv("ROTATION_URL", raising=False)
    monkeypatch.delenv("CALENDAR_URL", raising=False)
    urls = []

    def fake_post(url, json, timeout):
        urls.append(url)
        if url.endswith("/assign"):
            return FakeResponse(data={"assignments": [], "unassigned": []})
        return FakeResponse(data={"links": {}})

    monkeypatch.setattr(requests, "post", fake_post)

    services.call_rotation([], [])
    services.call_calendar([], "https://example.com/h/test")

    assert urls == [
        "http://localhost:5001/assign",
        "http://localhost:5002/links",
    ]


def test_call_rotation_raises_service_error_for_connection_failure(monkeypatch):
    def fake_post(url, json, timeout):
        raise requests.ConnectionError("network down")

    monkeypatch.setattr(requests, "post", fake_post)

    with __import__("pytest").raises(
        services.ServiceError,
        match="Rotation service is unavailable",
    ):
        services.call_rotation([], [])


def test_call_rotation_raises_service_error_for_http_error(monkeypatch):
    monkeypatch.setattr(
        requests,
        "post",
        lambda url, json, timeout: FakeResponse(
            status_code=400,
            data={"error": "bad"},
        ),
    )

    with __import__("pytest").raises(
        services.ServiceError,
        match="HTTP 400",
    ):
        services.call_rotation([], [])


def test_call_calendar_raises_service_error_for_invalid_json(monkeypatch):
    monkeypatch.setattr(
        requests,
        "post",
        lambda url, json, timeout: FakeResponse(
            json_error=ValueError("bad json")
        ),
    )

    with __import__("pytest").raises(
        services.ServiceError,
        match="invalid JSON",
    ):
        services.call_calendar([], "https://example.com/h/test")


def test_services_reject_invalid_response_shapes(monkeypatch):
    responses = iter([
        FakeResponse(data={"assignments": []}),
        FakeResponse(data={"links": []}),
    ])
    monkeypatch.setattr(
        requests,
        "post",
        lambda url, json, timeout: next(responses),
    )

    with __import__("pytest").raises(
        services.ServiceError,
        match="invalid schedule",
    ):
        services.call_rotation([], [])

    with __import__("pytest").raises(
        services.ServiceError,
        match="invalid calendar links",
    ):
        services.call_calendar([], "https://example.com/h/test")
