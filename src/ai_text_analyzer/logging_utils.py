import contextlib
import json
import logging
import threading
import time
import traceback
import uuid
from collections.abc import Generator
from typing import Any

_RESERVED_KEYS = frozenset({"level", "message", "logger", "timestamp", "correlation_id"})

_SENSITIVE_FIELDS = frozenset({
    "password", "secret", "api_key", "apikey", "credential",
})

_thread_correlation_id: threading.local = threading.local()


class CorrelationIdFilter(logging.Filter):
    def filter(self, record: logging.LogRecord) -> bool:
        corr_id = getattr(_thread_correlation_id, "value", None)
        record.correlation_id = corr_id or ""
        return True


def set_correlation_id(corr_id: str | None = None) -> str:
    if corr_id is None:
        corr_id = uuid.uuid4().hex[:12]
    _thread_correlation_id.value = corr_id
    return corr_id


def get_correlation_id() -> str:
    return getattr(_thread_correlation_id, "value", "")


def safe_payload(payload: dict[str, Any]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in payload.items():
        key_lower = key.lower()
        if any(sensitive in key_lower for sensitive in _SENSITIVE_FIELDS):
            result[key] = "***REDACTED***"
        elif isinstance(value, bytes):
            result[key] = f"<{len(value)} bytes>"
        else:
            result[key] = value
    return result


_log_sampling_rates: dict[str, float] = {}
_sampling_lock = threading.Lock()


def set_sampling_rate(logger_name: str, rate: float) -> None:
    with _sampling_lock:
        _log_sampling_rates[logger_name] = rate


def _should_sample(logger_name: str) -> bool:
    rate = _log_sampling_rates.get(logger_name, 1.0)
    if rate >= 1.0:
        return True
    return (hash(time.monotonic()) % 1000000) / 1000000 < rate


class JsonFormatter(logging.Formatter):
    def format(self, record: logging.LogRecord) -> str:
        if not _should_sample(record.name):
            return ""

        payload: dict[str, object] = {
            "level": record.levelname,
            "message": record.getMessage(),
            "logger": record.name,
            "timestamp": self.formatTime(record, "%Y-%m-%dT%H:%M:%S.%f%z"),
        }

        corr_id = getattr(record, "correlation_id", None) or get_correlation_id()
        if corr_id:
            payload["correlation_id"] = corr_id

        if record.exc_info and record.exc_info[0] is not None:
            payload["exception"] = "".join(
                traceback.format_exception(*record.exc_info),
            )

        extra_payload = getattr(record, "payload", None)
        if isinstance(extra_payload, dict):
            cleaned = safe_payload(extra_payload)
            for key, value in cleaned.items():
                if key not in _RESERVED_KEYS:
                    payload[key] = value

        return json.dumps(payload, ensure_ascii=False)


@contextlib.contextmanager
def timed(
    logger: logging.Logger,
    event_name: str,
    level: int = logging.INFO,
    payload: dict[str, Any] | None = None,
) -> Generator[None, None, None]:
    start = time.perf_counter()
    try:
        yield
    except Exception:
        elapsed = time.perf_counter() - start
        logger.log(
            level,
            event_name,
            extra={
                "payload": {
                    "event": event_name,
                    "elapsed_seconds": round(elapsed, 6),
                    "status": "error",
                    **(payload or {}),
                },
            },
            exc_info=True,
        )
        raise
    else:
        elapsed = time.perf_counter() - start
        logger.log(
            level,
            event_name,
            extra={
                "payload": {
                    "event": event_name,
                    "elapsed_seconds": round(elapsed, 6),
                    "status": "ok",
                    **(payload or {}),
                },
            },
        )


def configure_logging(
    level: str,
    json_logs: bool = False,
    correlation_id: bool = True,
) -> None:
    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    handler = logging.StreamHandler()
    if json_logs:
        handler.setFormatter(JsonFormatter())
    else:
        handler.setFormatter(
            logging.Formatter(
                "%(asctime)s [%(levelname)s] %(name)s: %(message)s",
            ),
        )
    root_logger.addHandler(handler)
    root_logger.setLevel(level)

    if json_logs and correlation_id:
        root_logger.addFilter(CorrelationIdFilter())
