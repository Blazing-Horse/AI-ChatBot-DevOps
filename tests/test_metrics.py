"""Tests for the Prometheus metrics at GET /metrics. They use fakes, so no Azure is needed."""

from fastapi.testclient import TestClient
from prometheus_client import REGISTRY

from app.config import load_settings
from app.main import create_app
from app.memory import InMemoryMemoryStore
from app.model_client import FakeModelClient, ModelReply, ModelUnavailableError

SESSION = "3f2b8c1e-2222-4a2b-9c3d-123456789abc"


class TokenModel:
    def reply(self, history, message):
        return ModelReply("ok", 42)


class FailingModel:
    def reply(self, history, message):
        raise ModelUnavailableError()


def make_client(model=None) -> TestClient:
    app = create_app(
        settings=load_settings(),
        memory=InMemoryMemoryStore(),
        model=model or FakeModelClient(),
    )
    return TestClient(app)


def value(name: str, labels: dict | None = None) -> float:
    return REGISTRY.get_sample_value(name, labels or {}) or 0.0


def test_metrics_page_is_prometheus_text():
    response = make_client().get("/metrics")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert "chat_request_seconds" in response.text


def test_ok_chat_is_counted():
    ok_before = value("chat_requests_total", {"status": "ok"})
    timed_before = value("chat_request_seconds_count")
    response = make_client().post("/chat", json={"sessionId": SESSION, "message": "hi"})
    assert response.status_code == 200
    assert value("chat_requests_total", {"status": "ok"}) == ok_before + 1
    assert value("chat_request_seconds_count") == timed_before + 1


def test_model_error_is_counted():
    errors_before = value("chat_requests_total", {"status": "error"})
    model_errors_before = value("chat_model_errors_total")
    response = make_client(FailingModel()).post(
        "/chat", json={"sessionId": SESSION, "message": "hi"}
    )
    assert response.status_code == 503
    assert value("chat_requests_total", {"status": "error"}) == errors_before + 1
    assert value("chat_model_errors_total") == model_errors_before + 1


def test_tokens_are_recorded():
    sum_before = value("chat_tokens_per_request_sum")
    count_before = value("chat_tokens_per_request_count")
    make_client(TokenModel()).post("/chat", json={"sessionId": SESSION, "message": "hi"})
    assert value("chat_tokens_per_request_sum") == sum_before + 42
    assert value("chat_tokens_per_request_count") == count_before + 1
