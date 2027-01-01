from fastapi.testclient import TestClient
import main

client = TestClient(main.app)


def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "API Monitor is running"}


def test_check_invalid_url():
    response = client.post("/check", json={"url": "not-a-valid-url"})
    assert response.status_code == 422


def test_get_history(tmp_path, monkeypatch):
    # Use a temporary SQLite database so tests don't touch your real checks.db
    test_db = tmp_path / "test_checks.db"
    monkeypatch.setattr(main, "DB_FILE", str(test_db))
    main.init_db()

    # Insert one fake record directly
    main.save_check("https://example.com", 200, True, 123.45)

    response = client.get("/history?limit=5")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["url"] == "https://example.com"
    assert data[0]["status_code"] == 200
    assert data[0]["is_up"] == 1
    assert data[0]["latency_ms"] == 123.45