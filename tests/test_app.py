import pytest
from fastapi.testclient import TestClient

from src import app as app_module


@pytest.fixture
def activities(monkeypatch):
    test_activities = {
        "Chess Club": {
            "description": "Learn strategies",
            "schedule": "Fridays",
            "max_participants": 2,
            "participants": ["student@example.com"],
        }
    }
    monkeypatch.setattr(app_module, "activities", test_activities)
    return test_activities


@pytest.fixture
def client(activities):
    return TestClient(app_module.app)


def test_root_redirects_to_index(client):
    response = client.get("/", follow_redirects=False)

    assert response.status_code == 307
    assert response.headers["location"] == "/static/index.html"


def test_get_activities_returns_current_activities(client, activities):
    response = client.get("/activities")

    assert response.status_code == 200
    assert response.json() == activities


def test_signup_adds_participant(client, activities):
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "new-student@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Signed up new-student@example.com for Chess Club"
    }
    assert "new-student@example.com" in activities["Chess Club"]["participants"]


def test_signup_rejects_unknown_activity(client):
    response = client.post(
        "/activities/Unknown/signup",
        params={"email": "student@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_signup_rejects_duplicate_participant(client):
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "student@example.com"},
    )

    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"


def test_signup_allows_last_available_spot(client, activities):
    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "last-spot@example.com"},
    )

    assert response.status_code == 200
    assert len(activities["Chess Club"]["participants"]) == 2


def test_signup_rejects_full_activity(client, activities):
    activities["Chess Club"]["participants"].append("another-student@example.com")

    response = client.post(
        "/activities/Chess Club/signup",
        params={"email": "waiting-student@example.com"},
    )

    assert response.status_code == 409
    assert response.json()["detail"] == "Activity is full"
    assert "waiting-student@example.com" not in activities["Chess Club"]["participants"]


def test_unregister_removes_participant(client, activities):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "student@example.com"},
    )

    assert response.status_code == 200
    assert response.json() == {
        "message": "Unregistered student@example.com from Chess Club"
    }
    assert activities["Chess Club"]["participants"] == []


def test_unregister_rejects_unknown_activity(client):
    response = client.delete(
        "/activities/Unknown/signup",
        params={"email": "student@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Activity not found"


def test_unregister_rejects_unregistered_participant(client):
    response = client.delete(
        "/activities/Chess Club/signup",
        params={"email": "missing@example.com"},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Student is not signed up for this activity"