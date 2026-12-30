import json

from fastapi.testclient import TestClient

from mitra.actions.executor import ActionExecutor
from mitra.ai.gemini import GeminiAssistant
from mitra.backend.app import create_app


class FakeAssistant:
    configured = True

    def generate(self, text, language):
        return f"{language}: {text}"


def make_client(tmp_path, assistant=None, actions=None):
    app = create_app(
        database_path=str(tmp_path / "test.db"),
        assistant=assistant,
        actions=actions,
    )
    return TestClient(app)


def test_health_chat_validation_and_chat_history(tmp_path):
    with make_client(tmp_path, FakeAssistant()) as client:
        assert client.get("/health").json() == {
            "status": "ok",
            "assistant_configured": True,
        }
        assert client.post("/chat", json={"text": "hello", "language": "kn-IN"}).json() == {
            "response": "kn-IN: hello"
        }
        assert client.post("/chat", json={"text": ""}).status_code == 422
        assert client.post("/chat", json={"text": "   "}).status_code == 422
        history = client.get("/history").json()["items"]
        assert history[0]["command"] == "hello"
        assert history[0]["status"] == "success"


def test_missing_gemini_key_is_a_controlled_error_and_recorded(tmp_path):
    with make_client(tmp_path, GeminiAssistant(api_key=None)) as client:
        response = client.post("/chat", json={"text": "hello"})
        assert response.status_code == 503
        assert response.json()["detail"]["code"] == "missing_api_key"
        assert client.get("/history").json()["items"][0]["status"] == "error"


def test_action_system_and_memory_routes(tmp_path):
    executor = ActionExecutor(
        open_browser=lambda _url: True,
        system_info=lambda: {"cpu_percent": 0.0, "memory": {}, "disk": {}, "processes": []},
    )
    with make_client(tmp_path, FakeAssistant(), executor) as client:
        opened = client.post(
            "/actions",
            json={"action": "open_url", "parameters": {"url": "https://example.com"}},
        )
        assert opened.status_code == 200
        assert client.post(
            "/actions", json={"action": "open_url", "parameters": {"url": "file:///x"}}
        ).status_code == 422
        assert client.get("/system").json()["cpu_percent"] == 0.0
        memory = client.post("/memory", json={"content": "local note"}).json()["item"]
        assert client.get("/memory").json()["items"][0]["id"] == memory["id"]
        assert client.delete(f'/memory/{memory["id"]}').json() == {"deleted": True}
        assert client.delete(f'/memory/{memory["id"]}').status_code == 404
        assert client.post("/memory", json={"content": "   "}).status_code == 422


def test_websocket_stays_open_across_invalid_and_valid_messages(tmp_path):
    with make_client(tmp_path, FakeAssistant()) as client:
        with client.websocket_connect("/ws") as websocket:
            websocket.send_text("{not-json")
            invalid = websocket.receive_json()
            assert invalid["error"]["code"] == "invalid_request"
            websocket.send_text(json.dumps({"text": "hello"}))
            assert websocket.receive_json() == {
                "type": "response",
                "response": "en-US: hello",
            }
