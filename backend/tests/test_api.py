from tests.conftest import HEADERS


def chat(client, message, conversation_id=None):
    body = {"message": message}
    if conversation_id:
        body["conversation_id"] = conversation_id
    return client.post("/api/chat", json=body, headers=HEADERS)


def test_health_is_public(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["provider"] == "offline"


def test_auth_required_on_every_api_route(client):
    for method, path in [
        ("post", "/api/chat"), ("post", "/api/confirm"), ("get", "/api/tools"), ("get", "/api/notifications"),
        ("get", "/api/memories"), ("delete", "/api/memories/1"), ("get", "/api/audit"),
    ]:
        assert getattr(client, method)(path).status_code == 401, path
        assert getattr(client, method)(path, headers={"X-Zimba-Token": "wrong"}).status_code == 401, path


def test_untrusted_host_rejected(client):
    assert client.get("/api/health", headers={"host": "evil.example"}).status_code == 400


def test_docs_and_openapi_disabled(client):
    assert client.get("/docs").status_code == 404 and client.get("/openapi.json").status_code == 404


def test_index_injects_token_and_sets_csp(client, settings):
    r = client.get("/")
    assert r.status_code == 200 and settings.api_token in r.text and "__ZIMBA_TOKEN__" not in r.text
    assert "default-src" in r.headers["content-security-policy"] and r.headers["cache-control"] == "no-store"
    assert client.get("/static/app.js").status_code == 200 and client.get("/static/styles.css").status_code == 200


def test_chat_validation(client):
    assert client.post("/api/chat", json={"message": "   "}, headers=HEADERS).status_code == 422
    assert client.post("/api/chat", json={"message": "x" * 4001}, headers=HEADERS).status_code == 422
    assert client.post("/api/chat", json={"message": "hi", "conversation_id": 0}, headers=HEADERS).status_code == 422
    assert client.post("/api/chat", json={}, headers=HEADERS).status_code == 422
    assert chat(client, "hi", 99999).status_code == 404


def test_chat_and_tool_event(client):
    r = chat(client, "What time is it?")
    body = r.json()
    assert r.status_code == 200 and body["tool_events"][0]["tool"] == "get_time" and body["conversation_id"] >= 1


def test_delete_confirmation_flow_over_http(client, safe):
    target = safe / "notes.txt"
    target.write_text("x")
    body = chat(client, "delete notes.txt").json()
    token = body["confirmation"]["token"]
    assert target.exists()
    r = client.post("/api/confirm", json={"token": token, "approve": True, "conversation_id": body["conversation_id"]}, headers=HEADERS)
    assert r.status_code == 200 and r.json()["status"] == "ok" and not target.exists()
    again = client.post("/api/confirm", json={"token": token, "approve": True}, headers=HEADERS)
    assert again.status_code == 410


def test_cancel_over_http(client, safe):
    target = safe / "keep.txt"
    target.write_text("x")
    token = chat(client, "delete keep.txt").json()["confirmation"]["token"]
    r = client.post("/api/confirm", json={"token": token, "approve": False}, headers=HEADERS)
    assert r.json()["status"] == "cancelled" and target.exists()


def test_outside_path_denied_over_http(client, tmp_path):
    (tmp_path / "secret.txt").write_text("s")
    body = chat(client, "read ../secret.txt").json()
    assert body["tool_events"][0]["status"] == "denied" and "s" != body["reply"]


def test_open_app_uses_launcher(client, launched):
    body = chat(client, "open notepad").json()
    assert body["tool_events"][0]["status"] == "ok" and len(launched) == 1


def test_reminders_delivered_once(client, app):
    chat(client, "remind me in 5 minutes to stretch")
    assert client.get("/api/notifications", headers=HEADERS).json() == {"reminders": []}
    app.state.store.add_reminder("due now", 1.0)
    first = client.get("/api/notifications", headers=HEADERS).json()["reminders"]
    assert [r["message"] for r in first] == ["due now"]
    assert client.get("/api/notifications", headers=HEADERS).json()["reminders"] == []


def test_memories_endpoints(client):
    chat(client, "remember that I like green tea")
    items = client.get("/api/memories", headers=HEADERS).json()["memories"]
    assert items[0]["text"] == "I like green tea"
    assert client.delete('/api/memories/' + str(items[0]['id']), headers=HEADERS).status_code == 200
    assert client.delete("/api/memories/999", headers=HEADERS).status_code == 404


def test_tools_and_audit_endpoints(client):
    chat(client, "what time is it")
    names = {t["name"] for t in client.get("/api/tools", headers=HEADERS).json()}
    assert {"open_application", "delete_file"} <= names
    entries = client.get("/api/audit?limit=5", headers=HEADERS).json()["entries"]
    assert entries and entries[0]["tool"] == "get_time"


def test_rate_limit(env, settings):
    import dataclasses
    from fastapi.testclient import TestClient
    from app.main import create_app

    app = create_app(dataclasses.replace(settings, rate_limit_per_minute=3))
    with TestClient(app, base_url="http://127.0.0.1:8000") as c:
        codes = [chat(c, "what time is it").status_code for _ in range(5)]
    assert codes == [200, 200, 200, 429, 429]
