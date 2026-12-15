from threading import Event
from unittest.mock import Mock

from fastapi.testclient import TestClient

from ps5_connect.api import create_app
from ps5_connect.service import Service
from ps5_connect.cloud import CloudClient


def test_cache():
    transport = Mock()
    transport.get.return_value.status_code = 200
    transport.get.return_value.json.return_value = {"clients": [{"duid": "x"}]}
    client = CloudClient(transport, cache_ttl=300)
    assert client.consoles() == client.consoles()
    assert transport.get.call_count == 1
    client.consoles(True)
    assert transport.get.call_count == 2


def test_async_api():
    entered, release = Event(), Event()
    client = Mock()
    def launch(duid, game, timeout, on_submitted):
        on_submitted("sony-id")
        entered.set()
        assert release.wait(5)
        return {"status": "completed", "command_id": "sony-id"}
    client.launch.side_effect = launch
    service = Service(client, max_pending=1)
    headers = {"Authorization": "Bearer " + "a"*32}
    with TestClient(create_app(service, "a"*32)) as http:
        try:
            assert http.get("/health").status_code == 401
            assert http.get("/health", headers=headers).status_code == 200
            response = http.post("/launch", headers=headers, json={"duid":"x","title_id":"PPSA12345"})
            assert response.status_code == 202
            key = response.json()["operation_id"]
            assert entered.wait(2)
            assert http.get("/operations/"+key, headers=headers).json()["status"] == "submitted"
            assert http.post("/launch", headers=headers, json={"duid":"x","title_id":"PPSA12345"}).status_code == 429
        finally:
            release.set()
    assert service.status(key)["status"] == "completed"


def test_unknown_on_failure():
    client = Mock()
    client.launch.side_effect = RuntimeError("private")
    service = Service(client)
    key = service.launch("x", "PPSA12345")["operation_id"]
    service.close()
    assert service.status(key)["status"] == "unknown"
    assert service.status(key)["error"] == "RuntimeError"
