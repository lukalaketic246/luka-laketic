from fastapi.testclient import TestClient


def test_get_tasks_returns_empty_list(client: TestClient) -> None:
    response = client.get("/tasks")
    assert response.status_code == 200
    assert response.json() == []


def test_create_task_returns_created_task(client: TestClient) -> None:
    response = client.post(
        "/tasks", json={"title": "Uciti FastAPI", "description": "Mini projekat"}
    )
    assert response.status_code == 201
    assert response.json() == {"id": 1, "title": "Uciti FastAPI", "description": "Mini projekat"}


def test_created_task_appears_in_list(client: TestClient) -> None:
    client.post("/tasks", json={"title": "Test"})
    response = client.get("/tasks")
    assert len(response.json()) == 1
    assert response.json()[0]["title"] == "Test"


def test_create_task_without_description(client: TestClient) -> None:
    response = client.post("/tasks", json={"title": "Bez opisa"})
    assert response.status_code == 201
    assert response.json()["description"] == ""


def test_reject_empty_title(client: TestClient) -> None:
    assert client.post("/tasks", json={"title": ""}).status_code == 422


def test_reject_whitespace_title(client: TestClient) -> None:
    assert client.post("/tasks", json={"title": "   "}).status_code == 422


def test_reject_title_over_100_characters(client: TestClient) -> None:
    assert client.post("/tasks", json={"title": "a" * 101}).status_code == 422


def test_reject_description_over_500_characters(client: TestClient) -> None:
    response = client.post("/tasks", json={"title": "Validan", "description": "a" * 501})
    assert response.status_code == 422


def test_reject_duplicate_title_case_insensitively(client: TestClient) -> None:
    client.post("/tasks", json={"title": "Kupiti hljeb"})
    response = client.post("/tasks", json={"title": "kupiti hljeb"})
    assert response.status_code == 409


def test_reject_missing_title(client: TestClient) -> None:
    assert client.post("/tasks", json={"description": "Nema naziva"}).status_code == 422
