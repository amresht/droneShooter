import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from backend import app, Base, get_db

# Use an in-memory SQLite database for testing
SQLALCHEMY_DATABASE_URL = "sqlite:///./test_scores.db"

engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base.metadata.create_all(bind=engine)

def override_get_db():
    try:
        db = TestingSessionLocal()
        yield db
    finally:
        db.close()

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

@pytest.fixture(autouse=True)
def setup_and_teardown_db():
    # Run before test
    Base.metadata.create_all(bind=engine)
    yield
    # Run after test
    Base.metadata.drop_all(bind=engine)

def test_create_score():
    response = client.post(
        "/api/scores",
        json={"player_id": "player1", "score": 100}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Score updated successfully"
    assert data["data"]["player_id"] == "player1"
    assert data["data"]["score"] == 100

def test_update_score():
    # First create
    client.post(
        "/api/scores",
        json={"player_id": "player2", "score": 50}
    )
    # Then update
    response = client.post(
        "/api/scores",
        json={"player_id": "player2", "score": 150}
    )
    assert response.status_code == 200
    data = response.json()
    assert data["data"]["score"] == 150

def test_update_lower_score():
    # First create
    client.post(
        "/api/scores",
        json={"player_id": "player3", "score": 200}
    )
    # Then try to update with lower score
    response = client.post(
        "/api/scores",
        json={"player_id": "player3", "score": 100}
    )
    assert response.status_code == 200
    data = response.json()
    # Score should remain 200
    assert data["data"]["score"] == 200

def test_get_score():
    client.post(
        "/api/scores",
        json={"player_id": "player4", "score": 300}
    )
    response = client.get("/api/scores/player4")
    assert response.status_code == 200
    data = response.json()
    assert data["player_id"] == "player4"
    assert data["score"] == 300

def test_get_nonexistent_score():
    response = client.get("/api/scores/nonexistent")
    assert response.status_code == 404
