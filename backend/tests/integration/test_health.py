from fastapi.testclient import TestClient

from app.core.config import Settings


def test_health(client: TestClient) -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.headers["content-type"] == "application/json"
    # La comparación exacta también excluye secretos y estados de otros servicios.
    assert response.json() == {
        "status": "ok",
        "service": "btcusdt-ai-trading-agent",
        "version": "0.1.0",
    }


def test_method_not_allowed(client: TestClient) -> None:
    assert client.post("/api/v1/health").status_code == 405


def test_missing_route(client: TestClient) -> None:
    assert client.get("/missing").status_code == 404


def test_openapi(client: TestClient) -> None:
    response = client.get("/openapi.json")
    assert response.status_code == 200
    schema = response.json()
    operation = schema["paths"]["/api/v1/health"]["get"]
    assert operation["responses"]["200"]["content"]["application/json"]["schema"] == {
        "$ref": "#/components/schemas/HealthResponse"
    }
    assert set(schema["components"]["schemas"]["HealthResponse"]["properties"]) == {
        "status",
        "service",
        "version",
    }


def test_documentation_routes(client: TestClient) -> None:
    for path in ("/docs", "/redoc"):
        response = client.get(path)
        assert response.status_code == 200
        assert "text/html" in response.headers["content-type"]


def test_app_instances_are_isolated() -> None:
    from app.main import create_app

    first = create_app(Settings(service_name="first", api_prefix="/custom"))
    second = create_app(Settings())
    with TestClient(first) as first_client, TestClient(second) as second_client:
        assert first_client.get("/custom/health").json()["service"] == "first"
        assert second_client.get("/custom/health").status_code == 404
        assert second_client.get("/api/v1/health").json()["version"] == "0.1.0"
