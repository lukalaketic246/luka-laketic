import pytest
from fastapi.testclient import TestClient

import main
from main import app, tasks


@pytest.fixture(autouse=True)
def reset_tasks() -> None:
    tasks.clear()
    main.next_task_id = 1


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)
