import os

import requests


DEFAULT_ROTATION_URL = "http://localhost:5001"
DEFAULT_CALENDAR_URL = "http://localhost:5002"
REQUEST_TIMEOUT_SECONDS = 5


class ServiceError(RuntimeError):
    """Raised when another ChoreCal service cannot return a valid response."""


def _base_url(variable, default):
    return os.environ.get(variable, default).rstrip("/")


def _post_json(url, payload, service_name):
    try:
        response = requests.post(url, json=payload, timeout=REQUEST_TIMEOUT_SECONDS)
    except requests.RequestException as exc:
        raise ServiceError(f"{service_name} service is unavailable: {exc}") from exc

    if not 200 <= response.status_code < 300:
        raise ServiceError(
            f"{service_name} service returned HTTP {response.status_code}"
        )

    try:
        data = response.json()
    except (requests.exceptions.JSONDecodeError, ValueError) as exc:
        raise ServiceError(f"{service_name} service returned invalid JSON") from exc

    if not isinstance(data, dict):
        raise ServiceError(f"{service_name} service returned an invalid response")

    return data


def call_rotation(roommates, chores):
    base_url = _base_url("ROTATION_URL", DEFAULT_ROTATION_URL)
    data = _post_json(
        f"{base_url}/assign",
        {"roommates": roommates, "chores": chores},
        "Rotation",
    )
    if "assignments" not in data or "unassigned" not in data:
        raise ServiceError("Rotation service returned an invalid schedule")
    return data


def call_calendar(assignments, edit_url):
    base_url = _base_url("CALENDAR_URL", DEFAULT_CALENDAR_URL)
    data = _post_json(
        f"{base_url}/links",
        {"assignments": assignments, "edit_url": edit_url},
        "Calendar",
    )
    if "links" not in data or not isinstance(data["links"], dict):
        raise ServiceError("Calendar service returned invalid calendar links")
    return data["links"]
