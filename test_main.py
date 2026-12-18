from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

def test_health():
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}

def test_register_and_login():
    client.post("/register", json={"username": "testuser", "password": "123", "role": "user"})
    res = client.post("/login", data={"username": "testuser", "password": "123"})
    assert res.status_code == 200
    assert "access_token" in res.json()

def test_create_and_get_post():
    login = client.post("/login", data={"username": "testuser", "password": "123"})
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    res = client.post("/posts", json={"title": "Test", "content": "Hello"}, headers=headers)
    assert res.status_code == 200

    posts = client.get("/posts")
    assert posts.status_code == 200