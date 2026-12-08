"""Prometheus metrics for the chat API. Prometheus reads them from GET /metrics."""

from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

CHAT_REQUESTS = Counter("chat_requests", "Chat requests, by result", ["status"])
CHAT_SECONDS = Histogram(
    "chat_request_seconds",
    "Seconds to answer one chat",
    buckets=(0.5, 1, 2, 5, 10, 20, 30, 60),
)
CHAT_TOKENS = Histogram(
    "chat_tokens_per_request",
    "Tokens used by one chat",
    buckets=(50, 100, 250, 500, 1000, 2000, 4000, 8000),
)
MODEL_ERRORS = Counter("chat_model_errors", "Model calls that failed")


def record_chat(status: str, seconds: float) -> None:
    CHAT_REQUESTS.labels(status=status).inc()
    CHAT_SECONDS.observe(seconds)


def record_chat_tokens(total_tokens: int) -> None:
    if total_tokens > 0:
        CHAT_TOKENS.observe(total_tokens)


def record_model_error() -> None:
    MODEL_ERRORS.inc()


def render() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
